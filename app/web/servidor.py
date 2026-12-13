"""Servidor de la demo: reproduce la noche (o recibe la cámara), detecta corrillos y lo manda a la web.

    .venv/bin/python app/web/servidor.py            # noche simulada, la hora en unos 72 s
    .venv/bin/python app/web/servidor.py --vel 1    # en tiempo real
    .venv/bin/python app/web/servidor.py --camara   # sin reproducción: espera posiciones en /ws/fuente
    .venv/bin/python app/web/servidor.py --avisos   # con el aviso en directo encendido (o la tecla S en la sala)

La fuente: cualquier programa puede mandar por WebSocket a /ws/fuente mensajes con el formato de
posiciones o de anclajes de docs/arquitectura.md (uno por mensaje). En cuanto llega uno, la reproducción
se para y manda la cámara. La web no cambia.
"""
import argparse
import asyncio
import bisect
import hashlib
import json
import logging
import math
import os
import pickle
import random
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, ValidationError

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "app" / "simulador"))
sys.path.insert(0, str(RAIZ))
from detector import SEG_MIN, VEZ_MIN, Detector, leer_jsonl  # noqa: E402
from registro import AlRegistro, log  # noqa: E402
from app.motor.reglas import MINIMO_AGREGADO, TIEMPO_CON_CONOCIDOS, agregado  # noqa: E402

SIM = RAIZ / "app" / "simulador" / "salida"
MOTOR = RAIZ / "app" / "motor" / "salida"
SALIDA = Path(__file__).resolve().parent / "salida"      # lo que genera la demo (no va al repo)
ENC_CAMARA = SALIDA / "encuentros_camara.json"
WEB = Path(__file__).resolve().parent / "estatico"
FPS = 12                     # fotogramas por segundo hacia la web
MADRID = ZoneInfo("Europe/Madrid")


# Los fallos van a este logger (y a sus hijos, como vision_network.aviso): el servidor lo engancha al
# registro de la demo, así que salen en la pestaña de logs.
avisos_py = logging.getLogger("vision_network.servidor")

# Lo que guarda la demo en salida/ se lee, se cambia y se reescribe desde handlers async (el bucle de
# eventos) y def (los hilos de Starlette) a la vez: cada leer-cambiar-escribir va con este cerrojo, y
# también cada lectura, para no leer a medias un archivo que se está cambiando de nombre (Windows).
CERROJO = threading.RLock()


def leer(ruta: Path, defecto=None):
    """Un JSON. Si no está, defecto. Si está roto, defecto y la excepción al registro: no se traga."""
    try:
        with CERROJO:
            texto = ruta.read_text(encoding="utf-8")
    except FileNotFoundError:
        return defecto
    try:
        return json.loads(texto)
    except ValueError:
        avisos_py.exception("JSON roto en %s: se sigue como si estuviera vacío", ruta)
        return defecto


def guardar(nombre: str, datos):
    """Escribe en salida/ de una vez (un temporal y os.replace), con el cerrojo, para no dejarlo a medias."""
    with CERROJO:
        SALIDA.mkdir(exist_ok=True)
        destino = SALIDA / nombre
        tmp = destino.with_name(f"{nombre}.{os.getpid()}.tmp")
        try:
            tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            os.replace(tmp, destino)
        finally:
            tmp.unlink(missing_ok=True)


def hhmm(t: float | None) -> str:
    return datetime.fromtimestamp(t, MADRID).strftime("%H:%M") if t else "--:--"


# --- Lo que llega por el túnel ---------------------------------------------------------------
# El servidor escucha en 0.0.0.0 (plan B por wifi) y además sale a internet por un túnel de
# Cloudflare (demo.vision-network.space). Lo que llega por el túnel trae la cabecera cf-connecting-ip,
# que pone Cloudflare. Esas peticiones son de solo lectura, salvo lo que hace un asistente desde su
# móvil (pedir una presentación y valorar la noche), que se valida y tiene un límite por IP. Desde el
# propio portátil y la wifi todo sigue igual.
MAX_CUERPO = 4096            # bytes de una petición del móvil o de los mandos
MAX_CUERPO_CHAT = 100_000    # el chat lleva la conversación (20 turnos de 4000 caracteres como mucho)
MAX_MENSAJE_WS = 200_000     # un mensaje de la fuente (posiciones de una foto)


def por_tunel(cabeceras) -> bool:
    return "cf-connecting-ip" in cabeceras


def ip_de(cabeceras, cliente) -> str:
    return cabeceras.get("cf-connecting-ip") or (cliente.host if cliente else "?")


class Limite:
    """Como mucho n peticiones por clave (la IP) en una ventana de unos segundos."""

    def __init__(self, n: int, segundos: float):
        self.n, self.segundos = n, segundos
        self.veces: dict[str, deque] = defaultdict(deque)
        self.cerrojo = threading.Lock()

    def deja(self, clave: str) -> bool:
        ahora = time.monotonic()
        with self.cerrojo:
            q = self.veces[clave]
            while q and q[0] <= ahora - self.segundos:
                q.popleft()
            if len(q) >= self.n:
                return False
            q.append(ahora)
            return True


LIMITE_MOVIL = Limite(10, 60)            # presentaciones y valoraciones por el túnel, por IP


def solo_local(request: Request) -> JSONResponse | None:
    """Lo del organizador y del anfitrión: por el túnel, no."""
    if por_tunel(request.headers):
        log("aviso", "tunel", f"Rechazado por el túnel: {request.method} {request.url.path}",
            ip=ip_de(request.headers, request.client))
        return JSONResponse({"error": "esto solo se puede hacer desde la sala"}, 403)
    return None


def limite_movil(request: Request) -> JSONResponse | None:
    """Lo del asistente desde el móvil: por el túnel, como mucho 10 por minuto y por IP."""
    if por_tunel(request.headers) and not LIMITE_MOVIL.deja(ip_de(request.headers, request.client)):
        log("aviso", "tunel", f"Demasiadas peticiones: {request.url.path}", ip=ip_de(request.headers, request.client))
        return JSONResponse({"error": "demasiadas peticiones; prueba en un minuto"}, 429)
    return None


async def leer_cuerpo(request: Request, maximo: int = MAX_CUERPO) -> dict | JSONResponse:
    """El cuerpo JSON de una petición: un objeto y no más grande que maximo. Si no, una respuesta de error."""
    cuerpo = await request.body()
    if len(cuerpo) > maximo:
        return JSONResponse({"error": "petición demasiado grande"}, 413)
    try:
        c = json.loads(cuerpo or b"{}")
    except ValueError:
        return JSONResponse({"error": "JSON no válido"}, 400)
    if not isinstance(c, dict):
        return JSONResponse({"error": "se esperaba un objeto JSON"}, 400)
    return c


# Lo que manda una fuente por /ws/fuente (docs/arquitectura.md): posiciones de una foto o un anclaje.
class PuntoFuente(BaseModel):
    model_config = ConfigDict(extra="allow")
    pista: int
    x: FiniteFloat
    y: FiniteFloat


class PosicionesFuente(BaseModel):
    model_config = ConfigDict(extra="allow")
    t: FiniteFloat
    puntos: list[PuntoFuente] = Field(max_length=500)


class AnclajeFuente(BaseModel):
    model_config = ConfigDict(extra="allow")
    t: FiniteFloat
    persona: str = Field(min_length=1, max_length=40)
    pista: int


def validar_fuente(texto: str) -> dict:
    """De texto a un mensaje de posiciones o de anclaje ya validado (con los tipos convertidos)."""
    m = json.loads(texto)
    if not isinstance(m, dict):
        raise TypeError("se esperaba un objeto JSON")
    modelo = AnclajeFuente if "persona" in m else PosicionesFuente
    return modelo.model_validate(m).model_dump()


# La huella de los encuentros con los que el motor grabó a Claude en la máquina de la demo (Windows).
# Se calcula como app/motor/__main__.py: sha1 del archivo, 12 primeros caracteres. En Windows el archivo
# tiene saltos de línea CRLF, así que también vale la del mismo archivo con LF.
HUELLA_DEMO = "2767177f19db"


def comprobar_huella(ruta: Path | None = None) -> bool:
    """Avisa si esta máquina ha generado otra noche: el caso de Ignacio y Andrés puede no cuadrar."""
    ruta = ruta or SIM / "encuentros.json"
    try:
        b = ruta.read_bytes().replace(b"\r\n", b"\n")
    except FileNotFoundError:
        b = b""
    huellas = {hashlib.sha1(b).hexdigest()[:12], hashlib.sha1(b.replace(b"\n", b"\r\n")).hexdigest()[:12]}
    if HUELLA_DEMO in huellas:
        return True
    texto = (f"Esta máquina ha generado otra noche (huella de los encuentros {min(huellas)}, la de la demo es "
             f"{HUELLA_DEMO}): el caso de Ignacio y Andrés puede no cuadrar.")
    print(f"\n  AVISO: {texto}\n")
    log("aviso", "sistema", texto)
    return False


# La huella de arriba es la del encuentros.json del repo. Pero si en esta máquina quedó un posiciones.jsonl
# generado aquí (con otras versiones, el simulador saca otra noche), el servidor lo lee antes que el .gz y
# reproduce otra noche aunque encuentros.json siga siendo el de la demo. Así que también se mira la noche que
# se reproduce: el detector sobre sus posiciones y anclajes, como app/simulador/ejecutar.py al escribir
# encuentros.json. En otro proceso, para no quitarle el GIL al bucle de la sala, y cuando la noche ya está preparada.
CODIGO_HUELLA = """
import json, sys
sys.path.insert(0, sys.argv[1])
from detector import detectar, leer_jsonl
enc = detectar(leer_jsonl(sys.argv[2]), list(leer_jsonl(sys.argv[3])), modo="seguido")
sys.stdout.buffer.write(json.dumps(enc, ensure_ascii=False, indent=1).encode("utf-8"))
"""


def huella_noche(posiciones: Path, anclajes: Path) -> set[str]:
    """Las huellas (LF y CRLF) de los encuentros que saca el detector de esa noche."""
    r = subprocess.run([sys.executable, "-c", CODIGO_HUELLA, str(RAIZ / "app" / "simulador"), str(posiciones), str(anclajes)],
                       capture_output=True, check=True, timeout=900)
    b = r.stdout.replace(b"\r\n", b"\n")
    return {hashlib.sha1(b).hexdigest()[:12], hashlib.sha1(b.replace(b"\n", b"\r\n")).hexdigest()[:12]}


def comprobar_noche_reproducida(n) -> threading.Thread:
    """Avisa (consola y logs) si la noche que se reproduce no es la de la demo. En un hilo; devuelve el hilo."""
    def mirar():
        while not n.preparada:
            time.sleep(1)
        try:
            huellas = huella_noche(n.ruta_posiciones, SIM / "anclajes.jsonl")
        except Exception:
            avisos_py.exception("No se pudo comprobar la huella de la noche que se reproduce")
            return
        if HUELLA_DEMO in huellas:
            log("info", "sistema", f"La noche que se reproduce es la de la demo (huella {HUELLA_DEMO})")
            return
        texto = (f"Esta máquina ha generado otra noche: {n.ruta_posiciones.name} da la huella {min(huellas)} y la de la demo es "
                 f"{HUELLA_DEMO}. El caso de Ignacio y Andrés puede no cuadrar. Borra {n.ruta_posiciones.name} si está "
                 "también el .gz (la noche de la demo) y vuelve a arrancar.")
        print(f"\n  AVISO: {texto}\n", flush=True)
        log("aviso", "sistema", texto)
    hilo = threading.Thread(target=mirar, daemon=True, name="huella-noche")
    hilo.start()
    return hilo


# El plano de la Nova House, en metros (NOTAS.md explica el origen y los ejes). La cámara manda
# posiciones sobre ese plano. La noche simulada vive en su zona de 10 × 6 m y se coloca dentro.
RUTA_CASA = Path(__file__).resolve().parent / "casa.json"
HOLGURA = 0.2                # lo que ocupa una persona alrededor de su punto, al dibujarla
CASA: dict = {}
PILARES: list[tuple[float, float, float]] = []
PAREDES: list[tuple[list[float], list[float]]] = []


def cargar_casa():
    """Lee el plano. Se llama también cada vez que la web lo pide, así que para probar una medida
    basta con cambiarla en casa.json y recargar la página."""
    global CASA, PILARES, PAREDES
    try:
        casa = json.loads(RUTA_CASA.read_text(encoding="utf-8"))
    except ValueError as e:
        if not CASA:
            raise
        avisos_py.warning("casa.json no se puede leer (%s); sigo con el plano anterior", e)
        return
    CASA = casa
    PILARES = [(p["x"], p["y"], math.hypot(p.get("w", 0.45), p.get("d", 0.45)) / 2 + HOLGURA)
               for p in casa["pilares"] if not p.get("bajo")]
    PAREDES = [(m["de"], m["a"]) for m in casa["muros"] if m.get("fondo")]


cargar_casa()


def a_casa(x: float, y: float) -> tuple[float, float]:
    """De la zona del simulador al plano de la casa: un giro y un traslado, así que las distancias
    no cambian. Después, solo para el dibujo, aparta a quien caería dentro de un pilar o al otro
    lado de una pared. El detector trabaja siempre con las posiciones originales."""
    ev = CASA["evento"]
    hx = ev["esquina"][0] + x * ev["eje_x"][0] + y * ev["eje_y"][0]
    hy = ev["esquina"][1] + x * ev["eje_x"][1] + y * ev["eje_y"][1]
    for px, py, r0 in PILARES:                      # el disco de radio R se encoge al anillo r0..R
        R = r0 + 0.35
        dx, dy = hx - px, hy - py
        d = math.hypot(dx, dy)
        if d < R:
            if d < 1e-6:
                dx, dy, d = 1.0, 0.0, 1.0
                nd = r0
            else:
                nd = r0 + d * (R - r0) / R
            hx, hy = px + dx / d * nd, py + dy / d * nd
    for (x0, y0), (x1, y1) in PAREDES:              # nadie a menos de un palmo de la pared, ni detrás
        largo = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / largo, (y1 - y0) / largo
        s = (hx - x0) * ux + (hy - y0) * uy
        dentro = (hy - y0) * ux - (hx - x0) * uy    # distancia a la pared, positiva hacia el interior
        if -0.3 < s < largo + 0.3 and -2.0 < dentro < 0.3:
            hx, hy = hx - uy * (0.3 - dentro), hy + ux * (0.3 - dentro)
    return round(hx, 3), round(hy, 3)


def a_casa_simple(x: float, y: float) -> tuple[float, float]:
    """El mismo giro y traslado que a_casa, sin apartar a nadie de pilares y paredes (para contar, no para dibujar)."""
    ev = CASA["evento"]
    return (ev["esquina"][0] + x * ev["eje_x"][0] + y * ev["eje_y"][0],
            ev["esquina"][1] + x * ev["eje_x"][1] + y * ev["eje_y"][1])


class Calor:
    """El mapa de calor de la sala: por cada celda de medio metro del plano, los segundos que alguien
    estuvo ahí y, de esos, los que estuvo en un corrillo. Sin pistas ni nombres: solo sumas por celda."""
    PASO = 0.5

    def __init__(self):
        self.celdas: dict[tuple[int, int], list[float]] = {}

    def sumar(self, puntos: list[tuple], en_corrillo: set, dt: float):
        if not 0 < dt <= 2:
            return
        for pista, x, y in puntos:
            c = self.celdas.setdefault((int(x // self.PASO), int(y // self.PASO)), [0.0, 0.0])
            c[0] += dt
            if pista in en_corrillo:
                c[1] += dt

    def json(self) -> dict:
        return {"paso": self.PASO, "celdas": [[ix, iy, round(p, 1), round(c, 1)] for (ix, iy), (p, c) in self.celdas.items()]}


class Vigia:
    """Mira cada foto de la sala y apunta en el registro lo que cambia: quién entra y sale, quién enseña
    su tarjeta, los corrillos que duran, la pareja que se sigue y a quién lleva rato solo (aviso para el
    anfitrión)."""
    SOLO_MIN = 3             # minutos sin corrillo para avisar al anfitrión (--solo-min; en la noche simulada nadie pasa de 4)
    CORRILLO_SEG = 30        # un corrillo se apunta cuando dura esto (los de paso no)

    def __init__(self):
        self.corrillos: dict[frozenset, float] = {}
        self.apuntados: set[frozenset] = set()
        self.vivas: set = set()
        self.nombradas: set = set()
        self.solo_desde: dict = {}
        self.avisados: set = set()
        self.juntos = False
        self.avisos: list[dict] = []
        self.record = 0

    def mirar(self, f: dict, seguir: tuple, nombres: dict):
        t = f["t"]
        if t is None:
            return
        puntos = {p["pista"]: p for p in f["puntos"]}
        nombre = lambda k: puntos.get(k, {}).get("nombre") or f"la pista {k}"
        mayus = lambda txt: txt[:1].upper() + txt[1:]
        vivas = set(puntos)
        for k in sorted(vivas - self.vivas):
            log("debug", "pistas", f"Pista {k} entra en la sala", pista=k)
        for k in sorted(self.vivas - vivas):
            log("debug", "pistas", f"Pista {k} sale de la sala", pista=k)
            self.solo_desde.pop(k, None)
            self.avisados.discard(k)
        self.vivas = vivas
        for k, p in puntos.items():
            if p.get("persona") and k not in self.nombradas:
                self.nombradas.add(k)
                log("info", "identificacion", f"La pista {k} enseña su tarjeta: {p['nombre']} ({p['persona']})", pista=k, persona=p["persona"])

        actuales = {frozenset(c) for c in f["corrillos"]}
        for c in actuales:
            self.corrillos.setdefault(c, t)
        for c, desde in list(self.corrillos.items()):
            if c not in actuales:
                if c in self.apuntados:
                    log("debug", "corrillos", f"Se deshace un corrillo de {len(c)} tras {round((t - desde) / 60, 1)} min", pistas=sorted(c))
                    self.apuntados.discard(c)
                del self.corrillos[c]
            elif c not in self.apuntados and t - desde >= self.CORRILLO_SEG:
                self.apuntados.add(c)
                personas = [puntos[k]["persona"] for k in c if puntos.get(k, {}).get("persona")]
                log("info", "corrillos", f"Corrillo de {len(c)}" + (f" con {', '.join(nombre(k) for k in sorted(c) if puntos.get(k, {}).get('persona'))}" if personas else ""),
                    pistas=sorted(c), personas=personas)
        if len(actuales) > self.record:
            self.record = len(actuales)
            if self.record >= 4:
                log("debug", "corrillos", f"Récord de la noche: {self.record} corrillos a la vez")

        en_corrillo = set().union(*actuales) if actuales else set()
        avisos = []
        for k in vivas:
            if k in en_corrillo:
                if k in self.avisados:
                    log("info", "anfitrion", f"{mayus(nombre(k))} ya está en un corrillo", pista=k)
                    self.avisados.discard(k)
                self.solo_desde.pop(k, None)
                continue
            minutos = (t - self.solo_desde.setdefault(k, t)) / 60
            if minutos >= self.SOLO_MIN:
                p = puntos[k]
                avisos.append({"pista": k, "min": round(minutos), "persona": p.get("persona"), "nombre": p.get("nombre"), "x": p["x"], "y": p["y"]})
                if k not in self.avisados:
                    self.avisados.add(k)
                    log("aviso", "anfitrion", f"{mayus(nombre(k))} lleva {self.SOLO_MIN:g} min sin corrillo", pista=k, persona=p.get("persona"))
        self.avisos = sorted(avisos, key=lambda a: -a["min"])

        a, b = seguir
        pa = next((k for k, p in puntos.items() if p.get("persona") == a), None)
        pb = next((k for k, p in puntos.items() if p.get("persona") == b), None)
        juntos = pa is not None and pb is not None and any(pa in c and pb in c for c in actuales)
        if juntos != self.juntos:
            na, nb = nombres.get(a, a), nombres.get(b, b)
            log("info", "pareja", f"{na} y {nb} " + ("coinciden en un corrillo" if juntos else "se separan"), personas=[a, b])
            self.juntos = juntos


def crear_avisos(camara: bool):
    """El aviso en directo (app/aviso). Si no se puede cargar, la sala sigue sin él."""
    try:
        from app.aviso.en_sala import Avisos
        avisos = Avisos(camara)
    except Exception as e:
        avisos_py.exception("No se pudo cargar el aviso en directo")
        log("error", "aviso", f"Sin aviso en directo: {e!r}")
        return None
    # El SDK de Anthropic tarda unos 10 s en cargar: se carga aparte, para que la tecla L no espere.
    import threading
    threading.Thread(target=lambda: __import__("app.motor.llm"), daemon=True).start()
    return avisos


class Noche:
    """Estado de la sala: el detector, quién es quién y lo que se reproduce."""

    def __init__(self, vel: float, camara: bool):
        self.vel, self.pausa = vel, False
        self.camara = camara
        self.avisos = None           # el aviso en directo: apagado (None) salvo con --avisos o la tecla S
        self.seguir = ("R066", "R051")
        self.mensajes: list[dict] = []
        if not camara:
            # La noche de la demo va en git comprimida (.gz): con ella, la misma sala en Windows, Linux
            # y Mac. Solo si no están ni el .jsonl ni el .gz se rehace con el simulador.
            ruta = SIM / "posiciones.jsonl"
            if not ruta.exists() and (SIM / "posiciones.jsonl.gz").exists():
                ruta = SIM / "posiciones.jsonl.gz"
            if not ruta.exists():
                avisos_py.warning("No está posiciones.jsonl: genero la noche simulada (menos de un minuto)…")
                subprocess.run([sys.executable, str(RAIZ / "app" / "simulador" / "simulador.py")], cwd=RAIZ, check=True)
            self.ruta_posiciones = ruta
            self.mensajes = list(leer_jsonl(ruta))
            anclajes = list(leer_jsonl(SIM / "anclajes.jsonl"))
            self.mensajes = sorted(self.mensajes + anclajes, key=lambda m: m["t"])
        perfiles = leer(MOTOR / "perfiles.json", [])
        self.nombres = {p["id"]: p["nombre"] for p in perfiles}
        self.roles = {p["id"]: p.get("rol", "") for p in perfiles}
        # Para saltar a cualquier minuto: el estado del detector al empezar cada minuto de la noche, y el
        # mapa de calor. Se prepara aquí, antes de que arranque el servidor y sin hilo: en un hilo aparte
        # se repartía el GIL con el bucle de la sala, que iba a menos de 2 fotos por segundo hasta que
        # terminaba (más de un minuto en Windows). La noche no avanza hasta que está lista.
        self.puntos_control: list[tuple[float, int, bytes]] = []
        self.calor_noche: Calor | None = None
        self.preparada = False
        self.lista = not self.mensajes       # puede avanzar (con la cámara no hay nada que preparar)
        self.reiniciar(apuntar=False)
        if self.mensajes:
            self.preparar()
        log("info", "sistema", "Noche en marcha: " + ("esperando a la cámara" if camara else f"{len(self.mensajes)} mensajes del simulador a ×{vel:g}"))

    def reiniciar(self, apuntar: bool = True):
        self.det = Detector()
        self.i = 0
        self.ultimo: dict | None = None
        self.t0 = self.mensajes[0]["t"] if self.mensajes else None
        self.t_sim = self.t0
        self.calor_vivo = Calor()
        self.vigia = Vigia()
        self.fin_apuntado = False
        if apuntar:
            log("info", "noche", "La noche vuelve a empezar")
        if self.avisos:
            self.avisos.reiniciar()

    def preparar(self):
        empezo = time.perf_counter()
        log("info", "noche", "Preparando los saltos en el tiempo y el mapa de calor…")
        try:
            det, calor, puntos, prox, antes = Detector(), Calor(), [], self.t0, None
            for i, m in enumerate(self.mensajes):
                if m["t"] >= prox:
                    puntos.append((m["t"], i, pickle.dumps(det)))
                    prox += 60
                if "persona" in m:
                    det.anclar(m)
                    continue
                det.paso(m)
                if antes is not None:
                    en = {k for c in det.corrillos_ahora() if len(c) >= 2 for k in c}
                    calor.sumar([(p["pista"], *a_casa_simple(p["x"], p["y"])) for p in m["puntos"]], en, m["t"] - antes)
                antes = m["t"]
            self.puntos_control, self.calor_noche, self.preparada = puntos, calor, True
            log("info", "noche", f"Listo en {time.perf_counter() - empezo:.1f} s: {len(puntos)} puntos de control y {len(calor.celdas)} celdas de calor")
        except Exception as e:                # sin saltos ni mapa de calor, pero la noche se reproduce igual
            avisos_py.exception("No se pudo preparar la noche")
            log("error", "noche", f"No se pudo preparar la noche: {e!r}")
        finally:
            self.lista = True

    def ir(self, fraccion: float) -> bool:
        """Salta a un momento de la noche (0 = 19:00, 1 = 20:00): el punto de control de antes y, desde ahí, hasta el momento."""
        if self.camara or not self.mensajes:
            return False
        if not self.preparada:
            log("aviso", "mandos", "Todavía se están preparando los saltos; prueba en unos segundos")
            return False
        empezo = time.perf_counter()
        objetivo = self.t0 + max(0.0, min(1.0, fraccion)) * (self.mensajes[-1]["t"] - self.t0)
        k = max(0, bisect.bisect_right([p[0] for p in self.puntos_control], objetivo) - 1)
        t_pc, i, estado = self.puntos_control[k]
        self.det, self.i, self.ultimo, self.t_sim = pickle.loads(estado), i, None, t_pc
        # Lo que se recorre de golpe va solo al detector: el aviso en directo no debe ver minutos de noche en
        # un instante (dispararía, y podría preguntar a Claude, por cada uno). Después empieza de cero aquí.
        avisos, self.avisos = self.avisos, None
        try:
            while self.i < len(self.mensajes) and self.mensajes[self.i]["t"] <= objetivo:
                self.entrar(self.mensajes[self.i])
                self.i += 1
        finally:
            self.avisos = avisos
        if self.avisos:
            self.avisos.reiniciar()
        self.t_sim = objetivo
        self.vigia, self.fin_apuntado = Vigia(), False
        log("info", "mandos", f"Salto a las {hhmm(objetivo)}", ms=round((time.perf_counter() - empezo) * 1000))
        return True

    def entrar(self, m: dict):
        if "persona" in m:
            self.det.anclar(m)
        else:
            antes = self.ultimo["t"] if self.ultimo else None
            self.det.paso(m)
            if self.avisos:
                self.avisos.paso(self.det, m)
            self.ultimo = m
            self.t_sim = m["t"]
            if self.t0 is None:
                self.t0 = m["t"]
            if self.camara and antes is not None:     # con la cámara, el calor se suma en directo
                en = {k for c in self.det.corrillos_ahora() if len(c) >= 2 for k in c}
                self.calor_vivo.sumar([(p["pista"], p["x"], p["y"]) for p in m["puntos"]], en, m["t"] - antes)

    def avanzar(self, dt_real: float):
        if self.camara or self.pausa or not self.lista or self.i >= len(self.mensajes):
            return
        hasta = self.t_sim + dt_real * self.vel
        while self.i < len(self.mensajes) and self.mensajes[self.i]["t"] <= hasta:
            self.entrar(self.mensajes[self.i])
            self.i += 1
        self.t_sim = hasta if self.i < len(self.mensajes) else self.t_sim

    def encuentros(self) -> list[dict]:
        """Los encuentros hasta ahora, como los da Detector.encuentros() pero sin cerrar los ratos que
        siguen abiertos (eso cambiaría cómo se cuentan las «veces» si la noche sigue)."""
        d = self.det
        filas = []
        for c in set(d.juntos) | set(d.vez_actual):
            abierto = d.vez_actual.get(c, 0.0)
            s = d.juntos.get(c, 0.0) + (abierto if abierto >= d.vez_min else 0.0)
            if s >= SEG_MIN:
                filas.append({"a": c[0], "b": c[1], "segundos": round(s),
                              "veces": max(1, d.veces[c] + (abierto >= VEZ_MIN)), "grupo_max": d.grupo_max[c]})
        return sorted(filas, key=lambda r: (-r["segundos"], r["a"], r["b"]))

    def guardar_encuentros(self) -> int:
        """Con la cámara, deja los encuentros donde el motor los puede leer (--encuentros). Solo parejas
        de personas que han enseñado su tarjeta y sus segundos juntos: ni posiciones ni trayectorias."""
        if not self.camara or self.t0 is None:
            return 0
        filas = self.encuentros()
        ENC_CAMARA.parent.mkdir(exist_ok=True)
        tmp = ENC_CAMARA.with_suffix(".tmp")
        tmp.write_text(json.dumps(filas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        tmp.replace(ENC_CAMARA)
        return len(filas)

    def minutos_juntos(self, a: str, b: str) -> float:
        c = tuple(sorted((a, b)))
        return round((self.det.juntos.get(c, 0.0) + self.det.vez_actual.get(c, 0.0)) / 60, 1)

    def foto(self) -> dict:
        puntos = []
        if self.ultimo:
            for p in self.ultimo["puntos"]:
                persona = self.det.nombre.get(int(p["pista"]))
                x, y = (p["x"], p["y"]) if self.camara else a_casa(p["x"], p["y"])
                d = {"pista": p["pista"], "x": x, "y": y}
                if persona:                                   # solo quien ha enseñado su tarjeta
                    d["persona"] = persona
                    d["nombre"] = self.nombres.get(persona, persona)
                puntos.append(d)
        vivas = {p["pista"] for p in puntos}
        corrillos = [[k for k in c if k in vivas] for c in self.det.corrillos_ahora()]
        return {
            "tipo": "foto",
            "fuente": "camara" if self.camara else "simulador",
            "t": self.t_sim, "t0": self.t0,
            "fin": not self.camara and self.i >= len(self.mensajes),
            "vel": self.vel, "pausa": self.pausa,
            "puntos": puntos,
            "corrillos": [c for c in corrillos if len(c) >= 2],
            "juntos": self.minutos_juntos(*self.seguir),
            "avisos": self.vigia.avisos[:6],
            "preparada": self.preparada,
            **({"aviso": self.avisos.para_web(self)} if self.avisos else {}),
        }

    def cambiar_avisos(self):
        """Enciende o apaga el aviso. Al encenderlo con la noche simulada, la noche vuelve a las 19:00:
        el vigía tiene que verla entera para que cada disparo dé con lo que se grabó."""
        if self.avisos:
            self.avisos = None
            return
        self.avisos = crear_avisos(self.camara)
        if self.avisos and not self.camara:
            self.reiniciar()


noche: Noche
clientes: set[WebSocket] = set()
clientes_logs: set[WebSocket] = set()
ARRANQUE = time.time()


async def repartir(destino: set[WebSocket], texto: str):
    for ws in list(destino):
        try:
            await ws.send_text(texto)
        except Exception as e:                # la pantalla se ha ido a medias: se deja de mandarle
            destino.discard(ws)
            log("debug", "ws", f"Se deja de mandar a una pantalla: {e!r}")


@asynccontextmanager
async def vida(_app):
    log.reloj_noche = lambda: round(noche.t_sim, 1) if noche.t_sim else None
    logging.getLogger("uvicorn.error").addHandler(AlRegistro())
    logging.getLogger("asyncio").addHandler(AlRegistro())
    logging.getLogger("vision_network").addHandler(AlRegistro())     # servidor y aviso en directo

    async def bucle():
        antes = guardado = estado = time.perf_counter()
        vueltas, lento = 0, 0.0
        siguiente = time.perf_counter()
        while True:
            # Una vuelta cada 1/FPS s contando lo que tarda la propia vuelta (si se retrasa, no acumula el retraso).
            siguiente = max(siguiente + 1 / FPS, time.perf_counter())
            await asyncio.sleep(max(0.0, siguiente - time.perf_counter()))
            ahora = time.perf_counter()
            try:
                noche.avanzar(ahora - antes)
                antes = ahora
                if noche.camara and ahora - guardado > 10:
                    guardado = ahora
                    n = noche.guardar_encuentros()
                    log("debug", "camara", f"{n} encuentros guardados para el motor")
                f = noche.foto()
                noche.vigia.mirar(f, noche.seguir, noche.nombres)
                if f["fin"] and not noche.fin_apuntado:
                    noche.fin_apuntado = True
                    log("info", "noche", "Termina la noche simulada")
                if clientes:
                    await repartir(clientes, json.dumps(f, separators=(",", ":")))
            except Exception as e:
                avisos_py.exception("Fallo en el bucle de la sala")
                log("error", "bucle", f"Fallo en el bucle de la sala: {e!r}")
            vueltas += 1
            lento = max(lento, time.perf_counter() - ahora)
            # A la pantalla de logs: lo nuevo en cada vuelta y, cada segundo, cómo va el servidor. El ritmo
            # se guarda también para /api/logs y para quien abre la pantalla.
            nuevas = log.sacar_pendientes()
            if clientes_logs and nuevas:
                await repartir(clientes_logs, json.dumps({"tipo": "nuevas", "entradas": nuevas}, ensure_ascii=False, separators=(",", ":")))
            if ahora - estado >= 1:
                RITMO.update(fps=vueltas / (ahora - estado), lento=lento)
                if clientes_logs:
                    await repartir(clientes_logs, json.dumps({"tipo": "estado", **estado_servidor()}, separators=(",", ":")))
                estado, vueltas, lento = ahora, 0, 0.0
    tarea = asyncio.create_task(bucle())
    yield
    tarea.cancel()
    n = noche.guardar_encuentros()
    if noche.camara:
        print(f"{n} encuentros de la cámara en {ENC_CAMARA.relative_to(RAIZ)}")


app = FastAPI(lifespan=vida)


@app.middleware("http")
async def sin_cache(request, call_next):
    """Que el proyector y el móvil cojan siempre la última versión de la web. Y cada petición, al registro."""
    empezo = time.perf_counter()
    ruta = request.url.path
    try:
        r = await call_next(request)
    except Exception as e:
        log("error", "http", f"{request.method} {ruta} falló: {e!r}")
        raise
    r.headers["Cache-Control"] = "no-store"
    # Lo que las pantallas piden cada pocos segundos (el organizador con ?vivo=1, el móvil) no se apunta
    # si va bien: llenaría la pestaña de logs. Si falla, sí.
    if not ruta.startswith("/api/logs") and not (
            request.method == "GET" and ruta.startswith(PERIODICAS) and r.status_code < 400):
        ms = round((time.perf_counter() - empezo) * 1000, 1)
        # Lo estático y lo que las pantallas piden cada pocos segundos va como debug, para que no tape lo demás.
        estatico = ruta.startswith(("/estatico", "/qr.svg", "/favicon"))
        nivel = "error" if r.status_code >= 500 else "aviso" if r.status_code >= 400 else "debug" if estatico else "info"
        log(nivel, "http", f"{request.method} {ruta} → {r.status_code} en {ms} ms", estado=r.status_code, ms=ms,
            consulta=str(request.url.query) or None)
    return r


# Las consultas periódicas de las pantallas: /api/vivo cada 2 s (organizador con ?vivo=1), /api/avisos/
# cada 3 s y /api/presentaciones/ cada 4 s (móvil) y /api/organizador cada 8 s.
PERIODICAS = ("/api/vivo", "/api/avisos/", "/api/presentaciones/", "/api/organizador")

# Lo último que midió el bucle de la sala (cada segundo): vueltas por segundo y la vuelta más lenta.
RITMO = {"fps": 0.0, "lento": 0.0}


def estado_servidor(fps: float | None = None, lento: float | None = None) -> dict:
    """Cómo va el servidor, para la cabecera de la pantalla de logs. Sin argumentos, el último ritmo del bucle."""
    fps = RITMO["fps"] if fps is None else fps
    lento = RITMO["lento"] if lento is None else lento
    return {"activo_s": round(time.time() - ARRANQUE), "fps": round(fps, 1), "vuelta_max_ms": round(lento * 1000, 1),
            "fuente": "camara" if noche.camara else "simulador", "hora": hhmm(noche.t_sim), "vel": noche.vel,
            "pausa": noche.pausa, "preparada": noche.preparada, "progreso": [noche.i, len(noche.mensajes)],
            "pistas": len(noche.vigia.vivas), "corrillos": len(noche.vigia.corrillos), "avisos": len(noche.vigia.avisos),
            "clientes": {"sala": len(clientes), "logs": len(clientes_logs)}, "entradas": log.n,
            "hilos": [t.name for t in threading.enumerate()]}


def numero_finito(x) -> float:
    v = float(x)
    if not math.isfinite(v):
        raise ValueError(f"número no válido: {x!r}")
    return v


def orden_sala(texto: str):
    """Una orden de los mandos de la sala, validada antes de tocar nada."""
    orden = json.loads(texto)
    if not isinstance(orden, dict):
        raise TypeError("se esperaba un objeto JSON")
    o = orden.get("orden")
    if o == "pausa":
        noche.pausa = not noche.pausa
        log("info", "mandos", "Pausa" if noche.pausa else "Sigue la noche")
    elif o == "reiniciar":
        noche.reiniciar()
    elif o == "vel":
        noche.vel = max(0.5, min(240.0, numero_finito(orden["valor"])))
        log("info", "mandos", f"Velocidad ×{noche.vel:.0f}")
    elif o == "ir":
        noche.ir(numero_finito(orden["valor"]))
    elif o == "avisos":
        noche.cambiar_avisos()
    elif o == "aviso_directo" and noche.avisos:
        persona = orden.get("persona")
        if persona is not None and (not isinstance(persona, str) or persona not in noche.nombres):
            raise ValueError(f"persona desconocida: {str(persona)[:40]!r}")
        noche.avisos.en_directo(noche.det, persona or noche.avisos.quien_en_directo(noche.seguir))


@app.websocket("/ws/sala")
async def ws_sala(ws: WebSocket):
    """La sala recibe las fotos. Sus órdenes (pausa, reiniciar, velocidad, avisos) solo valen desde la
    sala o la wifi: por el túnel se recibe la sala igual, pero las órdenes se ignoran."""
    tunel = por_tunel(ws.headers)
    await ws.accept()
    clientes.add(ws)
    log("info", "ws", f"Se conecta una pantalla de sala ({len(clientes)} abiertas)" + (" por el túnel" if tunel else ""))
    try:
        while True:
            texto = await ws.receive_text()
            if tunel:
                log("aviso", "tunel", "Orden de la sala ignorada: llega por el túnel", ip=ip_de(ws.headers, ws.client))
                continue
            if len(texto) > MAX_CUERPO:
                log("aviso", "mandos", "Orden de la sala demasiado grande: se ignora")
                continue
            try:
                orden_sala(texto)
            except (ValueError, KeyError, TypeError) as e:
                log("aviso", "mandos", f"Orden de la sala no válida: {str(e)[:120]}")
    except WebSocketDisconnect:
        pass
    finally:
        clientes.discard(ws)
        log("info", "ws", f"Se cierra una pantalla de sala ({len(clientes)} abiertas)")


@app.websocket("/ws/fuente")
async def ws_fuente(ws: WebSocket):
    """Entrada de la cámara: posiciones o anclajes, el mismo formato que el simulador."""
    if por_tunel(ws.headers):            # la cámara está en la sala: por el túnel, nunca
        log("aviso", "tunel", "Fuente de posiciones rechazada: llega por el túnel", ip=ip_de(ws.headers, ws.client))
        await ws.close(code=1008)
        return
    await ws.accept()
    log("info", "camara", "Se conecta una fuente de posiciones")
    n = malos = 0
    try:
        while True:
            texto = await ws.receive_text()
            try:
                if len(texto) > MAX_MENSAJE_WS:
                    raise ValueError("mensaje demasiado grande")
                m = validar_fuente(texto)
            except (ValueError, KeyError, TypeError, ValidationError) as e:
                malos += 1
                if malos <= 5 or malos % 100 == 0:
                    log("aviso", "camara", f"Mensaje de la fuente no válido ({malos}): {str(e)[:160]}")
                continue
            if not noche.camara:           # solo con un mensaje ya validado se para la noche simulada
                noche.camara, noche.mensajes = True, []
                noche.reiniciar(apuntar=False)
                log("aviso", "camara", "Llega la cámara: se para la reproducción y manda la cámara")
            noche.entrar(m)
            n += 1
    except WebSocketDisconnect:
        log("aviso", "camara", f"Se desconecta la fuente de posiciones tras {n} mensajes ({malos} no válidos)")


@app.websocket("/ws/logs")
async def ws_logs(ws: WebSocket):
    """El registro lleva nombres de quien enseña su tarjeta: solo desde la sala o la wifi."""
    if por_tunel(ws.headers):
        await ws.close(code=1008)
        return
    await ws.accept()
    clientes_logs.add(ws)
    try:
        await ws.send_text(json.dumps({"tipo": "historial", "entradas": log.ultimas(1500)}, ensure_ascii=False, separators=(",", ":")))
        await ws.send_text(json.dumps({"tipo": "estado", **estado_servidor()}, separators=(",", ":")))
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        clientes_logs.discard(ws)


@app.get("/api/logs")
def api_logs(request: Request, desde: int = 0, n: int = 1500):
    if (no := solo_local(request)):
        return no
    return {"entradas": log.ultimas(min(n, 3000), desde), "estado": estado_servidor()}


@app.get("/api/calor")
def api_calor():
    """El mapa de calor (por celdas, sin pistas) y lo que hace falta del plano para dibujarlo."""
    calor = noche.calor_vivo if noche.camara else noche.calor_noche
    ev = CASA["evento"]
    esquinas = [a_casa_simple(x, y) for x, y in ((0, 0), (ev["ancho"], 0), (ev["ancho"], ev["alto"]), (0, ev["alto"]))]
    return {"listo": calor is not None, "fuente": "camara" if noche.camara else "simulador",
            **(calor.json() if calor else {"paso": Calor.PASO, "celdas": []}),
            "muros": [[m["de"], m["a"]] for m in CASA.get("muros", [])], "zona": esquinas}


# Presentaciones con doble sí: la pide uno, le llega al otro y solo si acepta se presentan.
# Si dice que no, quien la pidió la sigue viendo como pendiente: nadie se entera de un no.
def presentaciones() -> list[dict]:
    return leer(SALIDA / "presentaciones.json", [])


def presentacion_de_pareja(yo: str, otro: str) -> dict:
    """Lo que ve yo tras el doble sí, sacado de lo ya calculado y sin Claude: por qué os presentamos
    (su recomendación sobre otro o, si no la tiene, la de otro sobre él: voz «mia» o «suya»), la gente
    en común y un primer mensaje. Solo los campos de esa pareja; nada del resto de su resumen."""
    recs = leer(MOTOR / "recomendaciones.json", [])
    mia = next((r for r in recs if r["para"] == yo and r["persona"] == otro), None)
    suya = next((r for r in recs if r["para"] == otro and r["persona"] == yo), None)
    rec = mia or suya or {}
    nombres = {p["id"]: p["nombre"] for p in leer(MOTOR / "perfiles.json", [])}
    comun = [nombres.get(x, x) for x in rec.get("en_comun", [])]
    pila = lambda x: noche.nombres.get(x, x).split(" ")[0]
    rol = noche.roles.get(yo, "")
    if len(rol) > 1 and rol[0].isupper() and rol[1].islower():
        rol = rol[0].lower() + rol[1:]
    lista = comun[0] if len(comun) == 1 else ", ".join(comun[:-1]) + " y " + comun[-1] if comun else ""
    mensaje = (f"Hola {pila(otro)}, soy {pila(yo)}{', ' + rol if rol else ''}. Estuvimos en Nova House sin llegar "
               f"a hablar, y los dos hemos dicho que sí a conocernos."
               + (f" Conocemos los dos a {lista.rstrip('.')}." if comun else "") + " ¿Te viene bien que hablemos esta semana?")
    return {"voz": "mia" if mia else "suya" if suya else "", "tiene_lo_que_buscas": rec.get("tiene_lo_que_buscas", ""),
            "le_aportas": rec.get("le_aportas", ""), "en_comun": comun, "mensaje": mensaje}


@app.get("/api/presentaciones/{pid}")
def api_presentaciones(pid: str):
    ps = presentaciones()
    persona = lambda x: {"nombre": noche.nombres.get(x, x), "rol": noche.roles.get(x, "")}
    hecha = lambda p, otro: {"presentacion": presentacion_de_pareja(pid, otro)} if p["estado"] == "aceptada" else {}
    return {
        "enviadas": [{"para": p["para"], **persona(p["para"]), "estado": "aceptada" if p["estado"] == "aceptada" else "pendiente",
                      **hecha(p, p["para"])} for p in ps if p["de"] == pid],
        "recibidas": [{"de": p["de"], **persona(p["de"]), "estado": p["estado"], **hecha(p, p["de"])}
                      for p in ps if p["para"] == pid and p["estado"] != "rechazada"],
    }


@app.post("/api/presentacion")
async def api_presentacion(request: Request):
    if (no := limite_movil(request)):
        return no
    c = await leer_cuerpo(request)
    if isinstance(c, JSONResponse):
        return c
    de, para, accion = c.get("de"), c.get("para"), c.get("accion")
    if not isinstance(de, str) or not isinstance(para, str) or de == para or de not in noche.nombres or para not in noche.nombres or accion not in ("pedir", "anular", "aceptar", "rechazar"):
        log("aviso", "presentaciones", "Petición de presentación no válida", de=de, para=para, accion=accion)
        return JSONResponse({"error": "petición no válida"}, 400)
    nd, np_ = noche.nombres[de], noche.nombres[para]
    with CERROJO:                               # leer, cambiar y escribir, sin que se cuele otra petición
        ps = presentaciones()
        ida = next((p for p in ps if p["de"] == de and p["para"] == para), None)
        vuelta = next((p for p in ps if p["de"] == para and p["para"] == de), None)
        if accion == "pedir":
            if vuelta and vuelta["estado"] != "aceptada":          # el otro ya la había pedido: es un sí de los dos
                vuelta.update(estado="aceptada", respuesta=time.time())
                log("info", "presentaciones", f"{nd} y {np_} se quieren conocer los dos: presentación hecha", de=para, para=de)
            elif not ida and not vuelta:
                ps.append({"de": de, "para": para, "estado": "pedida", "t": time.time()})
                log("info", "presentaciones", f"{nd} pide que le presenten a {np_}", de=de, para=para)
        elif accion == "anular" and ida and ida["estado"] == "pedida":
            ps.remove(ida)
            log("info", "presentaciones", f"{nd} retira su petición a {np_}", de=de, para=para)
        elif accion in ("aceptar", "rechazar") and vuelta and vuelta["estado"] == "pedida":
            vuelta.update(estado="aceptada" if accion == "aceptar" else "rechazada", respuesta=time.time())
            log("info", "presentaciones", f"{nd} " + ("acepta conocer" if accion == "aceptar" else "prefiere no conocer") + f" a {np_}", de=para, para=de)
        guardar("presentaciones.json", ps)
    return api_presentaciones(de)


# Cómo fue la noche, de 1 a 5, una por persona (se puede cambiar).
@app.get("/api/valoracion/{pid}")
def api_mi_valoracion(pid: str):
    return leer(SALIDA / "valoraciones.json", {}).get(pid) or {}


@app.post("/api/valoracion")
async def api_valoracion(request: Request):
    if (no := limite_movil(request)):
        return no
    c = await leer_cuerpo(request)
    if isinstance(c, JSONResponse):
        return c
    pid, nota, comentario = c.get("persona"), c.get("nota"), c.get("comentario") or ""
    if (not isinstance(pid, str) or pid not in noche.nombres or type(nota) is not int or nota not in (1, 2, 3, 4, 5)
            or not isinstance(comentario, str)):
        return JSONResponse({"error": "valoración no válida"}, 400)
    with CERROJO:
        vs = leer(SALIDA / "valoraciones.json", {})
        vs[pid] = {"nota": nota, "comentario": comentario.strip()[:400], "t": time.time()}
        guardar("valoraciones.json", vs)
    log("info", "valoraciones", f"Una valoración de {nota}/5" + (" con comentario" if vs[pid]["comentario"] else ""), nota=nota)
    return vs[pid]


def resumen_valoraciones() -> dict:
    """Para el organizador: cuántas hay y, solo con 5 o más, la media, el reparto y los comentarios (barajados, sin nombres)."""
    import random
    vs = list(leer(SALIDA / "valoraciones.json", {}).values())
    n = len(vs)
    if n < 5:
        return {"n": n}
    comentarios = [v["comentario"] for v in vs if v.get("comentario")]
    random.shuffle(comentarios)
    return {"n": n, "media": round(sum(v["nota"] for v in vs) / n, 1),
            "reparto": [sum(v["nota"] == k for v in vs) for k in range(1, 6)], "comentarios": comentarios[:6]}


def resumen_presentaciones() -> dict:
    ps = presentaciones()
    return {"pedidas": len(ps), "aceptadas": sum(p["estado"] == "aceptada" for p in ps)}


# Ediciones: la foto de las cifras de una noche, para compararla con las siguientes.
def numero(x) -> int | float | None:
    """Una cifra del informe («305», «35 %», «1,8») como número: entero si no lleva decimales."""
    if isinstance(x, (int, float)) and not isinstance(x, bool):
        return x
    m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)", str(x or ""))
    if not m:
        return None
    t = m.group(1).replace(",", ".")
    return float(t) if "." in t else int(t)


# Lo que una edición guardada tiene que llevar siempre (la nota media solo sale con 5 valoraciones o más).
CIFRAS_EDICION = ("asistentes", "pct", "pasaron", "valian", "sin_ninguna", "pendientes_media", "parejas_nuevas", "pct_conocidos")


def resumen_edicion() -> dict:
    """Las cifras de esta noche. Los asistentes, de valor.json; las parejas nuevas y el tiempo con conocidos,
    del informe por su clave exacta (la de reglas.py, la misma que lo escribe) y, si no están, de lo que
    midió el detector (cifras.json). Si alguna falta, se dice en el registro en vez de guardar un None callado."""
    v, val, pres = valor_sala(), resumen_valoraciones(), resumen_presentaciones()
    inf = leer(MOTOR / "informe.json", {}).get("cifras", {})
    det = leer(SIM / "cifras.json", {}).get("detector", {})
    resumen = leer(SIM / "valor.json", {}).get("resumen", {})
    primero = lambda *xs: next((x for x in xs if x is not None), None)
    cifras = {"asistentes": numero(resumen.get("asistentes")), "pct": v.get("pct"), "pasaron": v.get("pasaron"), "valian": v.get("valian"),
              "sin_ninguna": v.get("sin_ninguna"), "pendientes_media": v.get("pendientes_media"),
              "parejas_nuevas": primero(numero(inf.get("Parejas nuevas")), numero(det.get("encuentros_nuevos"))),
              "pct_conocidos": primero(numero(inf.get(TIEMPO_CON_CONOCIDOS)), numero(det.get("pct_tiempo_con_conocidos"))),
              "valoracion": val.get("media"), "valoraciones": val["n"], "presentaciones": pres["aceptadas"]}
    if (faltan := [k for k in CIFRAS_EDICION if cifras[k] is None]):
        log("aviso", "ediciones", f"Faltan cifras para la edición: {', '.join(faltan)} (valor.json, informe.json o cifras.json)")
    return cifras


@app.get("/api/ediciones")
def api_ediciones():
    return {"actual": resumen_edicion(), "ediciones": leer(SALIDA / "ediciones.json", [])}


@app.post("/api/ediciones")
async def api_guardar_edicion(request: Request):
    if (no := solo_local(request)):
        return no
    c = await leer_cuerpo(request)
    if isinstance(c, JSONResponse):
        return c
    nombre = (c.get("nombre") if isinstance(c.get("nombre"), str) else "").strip()[:60] or datetime.now(MADRID).strftime("Edición del %d/%m/%Y %H:%M")
    cifras = resumen_edicion()
    with CERROJO:
        eds = leer(SALIDA / "ediciones.json", [])
        eds.append({"id": uuid.uuid4().hex[:8], "nombre": nombre, "fecha": datetime.now(MADRID).isoformat(timespec="minutes"), "cifras": cifras})
        guardar("ediciones.json", eds)
    log("info", "ediciones", f"Se guarda la edición «{nombre}»")
    return api_ediciones()


@app.delete("/api/ediciones/{eid}")
def api_quitar_edicion(request: Request, eid: str):
    if (no := solo_local(request)):
        return no
    with CERROJO:
        eds = leer(SALIDA / "ediciones.json", [])
        quitada = next((e for e in eds if e["id"] == eid), None)
        guardar("ediciones.json", [e for e in eds if e["id"] != eid])
    if quitada:
        log("info", "ediciones", f"Se quita la edición «{quitada['nombre']}»")
    return api_ediciones()


@app.post("/api/demo/borrar")
async def api_borrar_demo(request: Request):
    """Deja la demo como nueva: borra presentaciones y valoraciones (las ediciones se quedan)."""
    if (no := solo_local(request)):
        return no
    c = await leer_cuerpo(request)
    if isinstance(c, JSONResponse):
        return c
    que = [x for x in c.get("que", []) if x in ("presentaciones", "valoraciones")] if isinstance(c.get("que"), list) else []
    for x in que:
        guardar(f"{x}.json", [] if x == "presentaciones" else {})
    log("aviso", "sistema", f"Datos de la demo borrados: {', '.join(que) or 'nada'}")
    return {"borrado": que}


@app.get("/api/sala")
def api_sala(request: Request, a: str = "R066", b: str = "R051"):
    a, b = a[:40], b[:40]
    if not por_tunel(request.headers):     # por el túnel, un GET no cambia nada: ni la pareja ni el plano
        noche.seguir = (a, b)
        cargar_casa()
    return {"casa": CASA, "url_movil": f"{base_movil()}/movil?p={a}",
            "nombres": {x: noche.nombres.get(x, x) for x in (a, b)}}


@app.get("/api/calibracion")
def api_calibracion():
    """El modelo de la Imou, para dibujar la sala desde donde la ve la cámara (sala?vista=camara)."""
    return leer(RAIZ / "app" / "vision" / "calibracion.json", {})


def con_tarjeta() -> set[str]:
    """Quien enseña su tarjeta esta noche: los anclajes de la noche simulada y los de la cámara."""
    return {m["persona"] for m in noche.mensajes if "persona" in m} | set(noche.det.nombre.values())


@app.get("/api/figuras")
def api_figuras():
    """Lo que hace falta para dibujar a cada persona en la sala, del kit y del motor. Solo de quien
    enseña su tarjeta esta noche (escena.js solo lo mira para los puntos con nombre); los demás se
    dibujan como silueta gris y de ellos no sale nada."""
    kit = RAIZ / "kit" / "json"
    resp = {r["id"]: r for r in leer(kit / "respuestas.json", [])}
    empresa = {h["persona_id"]: h["empresa"] for h in leer(kit / "historial_laboral.json", []) if h.get("actual") == "Sí"}
    out, tarjeta = {}, con_tarjeta()
    for p in leer(MOTOR / "perfiles.json", []):
        if p["id"] not in tarjeta:
            continue
        r = resp.get(p["id"], {})
        out[p["id"]] = {"nombre": p["nombre"], "rol": p.get("rol", ""), "area": p.get("area", ""),
                        "genero": r.get("genero", ""), "edad": r.get("edad_rango", ""),
                        "seniority": r.get("seniority", ""),
                        "empresa": "" if p.get("discreto") else empresa.get(p["id"], "")}
    return out


@app.get("/api/persona/{pid}")
def api_persona(pid: str):
    resumen = next((r for r in leer(MOTOR / "resumenes.json", []) if r["persona"] == pid), None)
    if not resumen:
        return JSONResponse({"error": "no está"}, 404)
    perfiles = {p["id"]: p for p in leer(MOTOR / "perfiles.json", [])}
    recs = sorted((r for r in leer(MOTOR / "recomendaciones.json", []) if r["para"] == pid), key=lambda r: r["puesto"])
    for r in recs:
        p = perfiles.get(r["persona"], {})
        r["nombre"], r["rol"] = p.get("nombre", r["persona"]), p.get("rol", "")
        r["en_comun_nombres"] = [perfiles.get(x, {}).get("nombre", x) for x in r.get("en_comun", [])]
    return {"resumen": resumen, "recomendaciones": recs}


@app.get("/api/nova/{pid}")
def api_nova(request: Request, pid: str, nueva: bool = False):
    """Lo que vino a buscar y no estaba en la sala, en Nova Recruiter. Con ?nueva=1 lo busca otra vez
    (Claude + el MCP de Nova, ~1 min); si no, devuelve lo último que se buscó."""
    if pid not in noche.nombres:
        return JSONResponse({"error": "no está"}, 404)
    ruta = MOTOR / f"nova_{pid}.json"
    if nueva and por_tunel(request.headers):  # buscar otra vez cuesta una llamada a Claude y a Nova: por el túnel, lo guardado
        log("aviso", "tunel", f"Búsqueda nueva en Nova ignorada por el túnel; se sirve lo guardado de {pid}")
        nueva = False
    if nueva:
        try:
            from app.nova.buscar import buscar
            return buscar(pid)
        except Exception as e:  # sin conexión con Nova o con Claude: se queda lo último
            avisos_py.exception("No se pudo buscar en Nova para %s", pid)
            log("aviso", "nova", f"No se pudo buscar en Nova para {pid}: {e!r}"[:300])
            if not ruta.exists():
                return JSONResponse({"error": "no se pudo buscar en Nova; prueba más tarde"}, 503)
    if not ruta.exists():
        return JSONResponse({"error": "sin buscar"}, 404)
    return leer(ruta, {})


@app.get("/api/avisos/{pid}")
def api_avisos(pid: str):
    """Los avisos en directo que ha recibido pid esta noche (vacío si el aviso está apagado)."""
    return noche.avisos.de_persona(pid, noche) if noche.avisos else []


@app.get("/api/organizador")
def api_organizador():
    informe = leer(MOTOR / "informe.json", {})
    cifras = leer(SIM / "cifras.json", {})
    return {"cifras": informe.get("cifras", {}), "lineas": informe.get("lineas", []),
            "evento": cifras.get("evento", {}), "valor": valor_publico(),
            "valoraciones": resumen_valoraciones(), "presentaciones": resumen_presentaciones()}


MODELO_CHAT = "claude-fable-5-2"   # si no está disponible, la API pasa a otro modelo
# Dólares por millón de tokens, por el modelo que responde de verdad (con los fallbacks puede ser otro).
# La escritura de caché de 5 minutos cuesta 1,25 × la entrada, como en app/motor/llm.py.
PRECIO_CHAT = {
    "claude-fable-5-2": {"entrada": 8.00, "salida": 40.00, "cache_escritura": 10.00, "cache_lectura": 0.20},
    "claude-opus-5-5": {"entrada": 4.00, "salida": 20.00, "cache_escritura": 5.00, "cache_lectura": 0.20},
    "claude-opus-4-8": {"entrada": 5.00, "salida": 25.00, "cache_escritura": 6.25, "cache_lectura": 0.50},
}
PASADA_CHAT = time.strftime("%Y%m%d-%H%M%S")      # como la «pasada» de llm.Cuenta: un arranque del servidor
SISTEMA_CHAT = """Eres el analista de Vision Network para el organizador de un evento de networking.
Vision Network detecta con una cámara quién coincide con quién en un corrillo (solo posiciones, ni caras ni audio)
y lo cruza con lo que cada asistente dijo que venía a buscar. Responde en español, claro y breve,
a las preguntas del organizador sobre lo que pasó en el evento y qué podría hacer distinto la próxima vez.

Reglas:
- Usa solo los datos de abajo. Si algo no está en ellos, dilo; no inventes cifras.
- Al dar una cifra, di de dónde sale (p. ej. «22 de 65 conversaciones que valían la pena»).
- Privacidad: no hay nombres ni ids y no debes intentar identificar a nadie. Cualquier cifra de menos
  de 5 personas se dice «menos de 5».
- Se sabe con quién coincidió cada uno en un corrillo, no de qué se habló.
- Distingue lo que dicen los datos de tus interpretaciones o recomendaciones.
- Escribe como una persona del equipo que conoce los datos: frases normales y directas, como en un correo.
- Nada de formato: sin negritas, sin títulos, sin tablas, sin emojis y sin guiones largos. Una lista
  corta solo si de verdad hay varias cosas en paralelo.
- Ve al grano. No empieces alabando la pregunta ni repitiéndola, no cierres con un resumen ni ofreciendo
  más ayuda, y no hables de ti ni de cómo funcionas."""


def apuntar_llamada_chat(final) -> dict:
    """Cada respuesta del chat, a salida/llamadas.jsonl con sus tokens (también los de caché) y sus dólares,
    con las mismas columnas que app/motor/salida/llamadas.jsonl más el modelo que respondió."""
    u = final.usage
    uso = {"entrada": u.input_tokens or 0, "salida": u.output_tokens or 0,
           "cache_escritura": getattr(u, "cache_creation_input_tokens", 0) or 0,
           "cache_lectura": getattr(u, "cache_read_input_tokens", 0) or 0}
    precio = PRECIO_CHAT.get(final.model, PRECIO_CHAT[MODELO_CHAT])     # uno que no esté: al precio del más caro
    fila = {"pasada": PASADA_CHAT, "paso": "chat", "persona": "organizador", "intento": 0, "modelo": final.model,
            "fin": final.stop_reason, **uso, "dolares": round(sum(uso[k] * precio[k] for k in uso) / 1_000_000, 6)}
    with CERROJO:
        SALIDA.mkdir(exist_ok=True)
        with open(SALIDA / "llamadas.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    return fila


def sin_credenciales(e: Exception) -> str | None:
    """Si el error es de credenciales (como los que llm.pedir convierte en SinCredenciales), el porqué."""
    import anthropic
    from app.motor.llm import SinCredenciales
    if isinstance(e, SinCredenciales):
        return str(e)
    if isinstance(e, anthropic.AuthenticationError):
        return "La API rechaza la credencial: revisa ANTHROPIC_API_KEY en .env o vuelve a entrar con «ant auth login»."
    if isinstance(e, anthropic.PermissionDeniedError):
        return "La credencial no tiene permiso para este modelo."
    if isinstance(e, anthropic.BadRequestError) and "credit balance" in str(e.message).lower():
        return "La organización de la Consola no tiene crédito."
    if isinstance(e, TypeError) and "authentication" in str(e).lower():
        return "No hay credenciales: entra con «ant auth login» o pon ANTHROPIC_API_KEY en el .env de la raíz."
    return None


def datos_chat() -> str:
    """Lo mismo que ve el organizador (cifras agregadas, sin nombres), para el chat."""
    informe, cifras, v = leer(MOTOR / "informe.json", {}), leer(SIM / "cifras.json", {}), valor_publico()
    v = {k: x for k, x in v.items() if k != "red"}
    if v.get("motivos"):
        v["motivos"] = [{"motivo": m, "valian_la_pena": "menos de 5" if t is None else t,
                         "pasaron": "menos de 5" if p is None else p} for m, t, p in v["motivos"]]
    return json.dumps({
        "cifras_del_informe": informe.get("cifras", {}),
        "lectura_del_informe": informe.get("lineas", []),
        "lo_que_vio_el_detector": cifras.get("detector", {}),
        "dinamica_de_la_sala": cifras.get("evento", {}),
        "conversaciones_que_valian_la_pena": v,
        "glosario": {
            "valian_la_pena": "parejas que no se conocían y donde uno busca lo que el otro tiene",
            "pasaron": "de esas, las que coincidieron en un corrillo al menos un minuto",
            "pendientes_media": "conversaciones que valían la pena y no pasaron, por persona («te faltó conocer»)",
        },
    }, ensure_ascii=False, indent=1)


@app.post("/api/preguntar")
async def api_preguntar(request: Request):
    """Chat del organizador: le pasa al modelo las cifras del evento y la conversación, y devuelve
    la respuesta en texto según se escribe. Llama a Claude (cuesta dinero): por el túnel, no."""
    if (no := solo_local(request)):
        return no
    cuerpo = await leer_cuerpo(request, MAX_CUERPO_CHAT)
    if isinstance(cuerpo, JSONResponse):
        return cuerpo
    lista = cuerpo.get("mensajes") if isinstance(cuerpo.get("mensajes"), list) else []
    mensajes = [{"role": m["role"], "content": str(m["content"])[:4000]}
                for m in lista[-20:] if isinstance(m, dict) and m.get("role") in ("user", "assistant") and m.get("content")]
    if not mensajes or mensajes[-1]["role"] != "user":
        return JSONResponse({"error": "falta la pregunta"}, 400)
    log("info", "chat", f"Pregunta del organizador: «{mensajes[-1]['content'][:140]}»", turnos=len(mensajes))
    from app.motor import llm

    def generar():
        try:
            with llm.cliente().beta.messages.stream(
                model=MODELO_CHAT, max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                output_config={"effort": "high"},
                system=[{"type": "text", "text": SISTEMA_CHAT},
                        {"type": "text", "text": "Datos del evento:\n" + datos_chat(), "cache_control": {"type": "ephemeral"}}],
                messages=mensajes,
            ) as s:
                empezo = time.perf_counter()
                yield from s.text_stream
                final = s.get_final_message()
                fila = apuntar_llamada_chat(final)
                log("info", "chat", f"Respuesta en {time.perf_counter() - empezo:.1f} s por {fila['dolares']:.4f} $", modelo=final.model,
                    **{k: fila[k] for k in ("entrada", "salida", "cache_escritura", "cache_lectura", "dolares", "fin")})
                if final.stop_reason == "refusal":
                    yield "\n\n(A esto no se puede responder.)"
        except Exception as e:      # nada de esto puede cortar la respuesta a medias con un 500
            if (porque := sin_credenciales(e)):
                log("error", "chat", f"Sin credenciales: {porque}")
                yield f"\n\n(No se puede preguntar a Claude: {porque[:1].lower() + porque[1:]})"
                return
            avisos_py.exception("La API no ha podido responder al chat")
            log("error", "chat", f"La API no ha podido responder: {str(e)[:200]}")
            yield "\n\n(No se ha podido responder ahora. Prueba otra vez en un momento.)"

    return StreamingResponse(generar(), media_type="text/plain; charset=utf-8")


def valor_sala() -> dict:
    """Conversaciones que valían la pena y cuántas pasaron, solo en total y por motivo."""
    v = leer(SIM / "valor.json", {})
    r, pares = v.get("resumen", {}), v.get("pares", [])
    if not r:
        return {}
    motivos: dict[str, list[int]] = {}
    for par in pares:
        for m in par.get("motivos", []):
            t = motivos.setdefault(m, [0, 0])
            t[0] += 1
            t[1] += bool(par.get("paso"))
    return {"valian": r.get("valian_la_pena"), "pasaron": r.get("pasaron"), "pct": r.get("pct"),
            "sin_ninguna": r.get("personas_sin_ninguna"), "pendientes_media": r.get("pendientes_por_persona_media"),
            "motivos": sorted(([m, a, b] for m, (a, b) in motivos.items()), key=lambda x: -x[1]),
            "red": red_anonima(pares, r.get("asistentes") or 0)}


# Una semilla nueva en cada arranque: con una fija (y el repo público) se podría deshacer el barajado.
# Dentro del mismo arranque no cambia, así que la red se ve igual al recargar la página.
SEMILLA_RED = secrets.randbits(64)


def valor_publico() -> dict:
    """valor_sala() con el mínimo de 5 aplicado aquí, en el servidor, antes de que salga hacia la web:
    las personas que se fueron sin ninguna, con reglas.agregado; por motivo, una cuenta de menos de 5
    conversaciones sale como null (la pantalla la escribe «menos de 5»)."""
    v = valor_sala()
    if not v:
        return v
    n = v.get("sin_ninguna")
    if isinstance(n, int) and 0 < n < MINIMO_AGREGADO:
        v["sin_ninguna"] = agregado(n, n + MINIMO_AGREGADO)       # «menos de 5»
    cinco = lambda x: None if isinstance(x, int) and 0 < x < MINIMO_AGREGADO else x
    v["motivos"] = [[m, None, None] if cinco(t) is None else [m, t, cinco(p)] for m, t, p in v.get("motivos", [])]
    return v


def red_anonima(pares: list, asistentes: int) -> dict:
    """La red de la sala para el organizador: puntos sin nombre ni id (un número barajado) y,
    por cada conversación que valía la pena, si pasó y su primer motivo."""
    ids = sorted({x for p in pares for x in (p["a"], p["b"])})
    random.Random(SEMILLA_RED).shuffle(ids)
    num = {x: i for i, x in enumerate(ids)}
    return {"puntos": max(asistentes, len(ids)),
            "lineas": [[num[p["a"]], num[p["b"]], bool(p.get("paso")), (p.get("motivos") or [""])[0]] for p in pares]}


@app.get("/qr.svg")
def qr(texto: str):
    import qrcode
    import qrcode.image.svg
    buf = BytesIO()
    qrcode.make(texto, image_factory=qrcode.image.svg.SvgPathFillImage, border=2).save(buf)
    return Response(buf.getvalue(), media_type="image/svg+xml")


@app.get("/api/lazo")
def api_lazo(p: str = ""):
    """La lista de antes del evento cruzada con el «te faltó conocer» (app/motor/lazo.py), sin Claude.
    Para toda la sala, solo cifras; con ?p=, además, qué recomendaciones de esa persona estaban en la lista."""
    from app.motor import lazo
    valor, recs, candidatos = lazo.entradas()
    out = lazo.calcular(valor, recs, candidatos)
    if p:
        out["persona"] = lazo.de_persona(valor, recs, p)
    return out


@app.get("/api/vivo")
def api_vivo():
    """El número en directo (vivo.py): las conversaciones que valían la pena cruzadas con los encuentros
    que lleva el detector ahora mismo, no con los de final de la noche. Para el organizador, las líneas
    que ya pasaron con los números de la red anónima (red_anonima), sin ids ni nombres."""
    import vivo
    v = leer(SIM / "valor.json", {})
    pares = v.get("pares", [])
    paso = vivo.pasadas(pares, noche.encuentros())
    red = red_anonima(vivo.con_paso(pares, paso), v.get("resumen", {}).get("asistentes") or 0)
    return {"hora": hhmm(noche.t_sim), "t": noche.t_sim, "minuto": vivo.minuto(noche.t_sim, noche.t0),
            "fuente": "camara" if noche.camara else "simulador",
            "fin": not noche.camara and bool(noche.mensajes) and noche.i >= len(noche.mensajes),
            **vivo.resumen(paso), "lineas": vivo.lineas_encendidas(red)}


for ruta, archivo in {"/": "sala.html", "/movil": "movil.html", "/organizador": "organizador.html", "/logs": "logs.html"}.items():
    app.add_api_route(ruta, (lambda a: lambda: FileResponse(WEB / a))(archivo), include_in_schema=False)
app.mount("/estatico", StaticFiles(directory=WEB), name="estatico")


def ip_local() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


PUERTO = 8000
PUBLICA = ""  # con --publica, el QR abre esta dirección (p. ej. https://demo.vision-network.space)


def crear_noche(vel: float, camara: bool, avisos: bool = False) -> Noche:
    """La noche de la sala (la simulada o la de la cámara). Fuera de __main__ para poder probarla."""
    n = Noche(vel, camara)
    if avisos:
        n.cambiar_avisos()
    if not camara:
        comprobar_huella()
        comprobar_noche_reproducida(n)
    return n


def base_movil() -> str:
    return PUBLICA.rstrip("/") if PUBLICA else f"http://{ip_local()}:{PUERTO}"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--vel", type=float, default=50.0, help="veces más rápido que el tiempo real (50: la hora en 72 s)")
    ap.add_argument("--camara", action="store_true", help="no reproducir: esperar a la cámara en /ws/fuente")
    ap.add_argument("--puerto", type=int, default=8000)
    ap.add_argument("--solo-min", type=float, default=3, help="minutos de la noche sin corrillo para avisar al anfitrión (en un evento real, unos 15)")
    ap.add_argument("--publica", default="", help="dirección pública del túnel para el QR del móvil, p. ej. https://demo.vision-network.space")
    ap.add_argument("--avisos", action="store_true", help="arrancar con el aviso en directo encendido (en la sala, tecla S)")
    a = ap.parse_args()
    PUERTO = a.puerto
    PUBLICA = a.publica
    Vigia.SOLO_MIN = a.solo_min
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")   # avisos, también en la consola
    if not a.camara:
        print("Preparando la noche (los saltos en el tiempo y el mapa de calor)…", flush=True)
    empezo = time.perf_counter()
    noche = crear_noche(a.vel, a.camara, a.avisos)
    if not a.camara:
        print(f"Noche lista en {time.perf_counter() - empezo:.1f} s", flush=True)
    print(f"\n  Sala:        http://localhost:{PUERTO}/\n  Móvil:       {base_movil()}/movil?p=R066"
          f"\n  Organizador: http://localhost:{PUERTO}/organizador\n  Logs:        http://localhost:{PUERTO}/logs\n")
    uvicorn.run(app, host="0.0.0.0", port=PUERTO, log_level="warning")

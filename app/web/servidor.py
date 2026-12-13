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
import json
import logging
import math
import pickle
import socket
import subprocess
import sys
import threading
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "app" / "simulador"))
sys.path.insert(0, str(RAIZ))
from detector import SEG_MIN, VEZ_MIN, Detector, leer_jsonl  # noqa: E402
from registro import AlRegistro, log  # noqa: E402

SIM = RAIZ / "app" / "simulador" / "salida"
MOTOR = RAIZ / "app" / "motor" / "salida"
SALIDA = Path(__file__).resolve().parent / "salida"      # lo que genera la demo (no va al repo)
ENC_CAMARA = SALIDA / "encuentros_camara.json"
WEB = Path(__file__).resolve().parent / "estatico"
FPS = 12                     # fotogramas por segundo hacia la web
MADRID = ZoneInfo("Europe/Madrid")


def leer(ruta: Path, defecto=None):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return defecto


def guardar(nombre: str, datos):
    """Escribe en salida/ de una vez (archivo temporal y cambio de nombre), para no dejarlo a medias."""
    SALIDA.mkdir(exist_ok=True)
    tmp = SALIDA / (nombre + ".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tmp.replace(SALIDA / nombre)


def hhmm(t: float | None) -> str:
    return datetime.fromtimestamp(t, MADRID).strftime("%H:%M") if t else "--:--"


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
        print(f"casa.json no se puede leer ({e}); sigo con el plano anterior")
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
        print(f"Sin aviso en directo: {e}")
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
            ruta = SIM / "posiciones.jsonl"
            if not ruta.exists():
                print("No está posiciones.jsonl: genero la noche simulada (menos de un minuto)…")
                subprocess.run([sys.executable, str(RAIZ / "app" / "simulador" / "simulador.py")], cwd=RAIZ, check=True)
            self.mensajes = list(leer_jsonl(ruta))
            anclajes = list(leer_jsonl(SIM / "anclajes.jsonl"))
            self.mensajes = sorted(self.mensajes + anclajes, key=lambda m: m["t"])
        perfiles = leer(MOTOR / "perfiles.json", [])
        self.nombres = {p["id"]: p["nombre"] for p in perfiles}
        self.roles = {p["id"]: p.get("rol", "") for p in perfiles}
        # Para saltar a cualquier minuto: el estado del detector al empezar cada minuto de la noche.
        # Lo prepara un hilo al arrancar (recorrer la noche entera tarda unos 15 s), junto con el mapa de calor.
        self.puntos_control: list[tuple[float, int, bytes]] = []
        self.calor_noche: Calor | None = None
        self.preparada = False
        self.reiniciar(apuntar=False)
        log("info", "sistema", "Noche en marcha: " + ("esperando a la cámara" if camara else f"{len(self.mensajes)} mensajes del simulador a ×{vel:g}"))
        if self.mensajes:
            threading.Thread(target=self.preparar, daemon=True, name="preparar-noche").start()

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
                if i % 200 == 0:
                    time.sleep(0.001)          # que el bucle de la sala no tiemble mientras tanto
            self.puntos_control, self.calor_noche, self.preparada = puntos, calor, True
            log("info", "noche", f"Listo en {time.perf_counter() - empezo:.1f} s: {len(puntos)} puntos de control y {len(calor.celdas)} celdas de calor")
        except Exception as e:
            log("error", "noche", f"No se pudo preparar la noche: {e}")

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
        if self.camara or self.pausa or self.i >= len(self.mensajes):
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
        except Exception:
            destino.discard(ws)


@asynccontextmanager
async def vida(_app):
    log.reloj_noche = lambda: round(noche.t_sim, 1) if noche.t_sim else None
    logging.getLogger("uvicorn.error").addHandler(AlRegistro())
    logging.getLogger("asyncio").addHandler(AlRegistro())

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
                log("error", "bucle", f"Fallo en el bucle de la sala: {e!r}")
            vueltas += 1
            lento = max(lento, time.perf_counter() - ahora)
            # A la pantalla de logs: lo nuevo en cada vuelta y, cada segundo, cómo va el servidor.
            nuevas = log.sacar_pendientes()
            if clientes_logs:
                if nuevas:
                    await repartir(clientes_logs, json.dumps({"tipo": "nuevas", "entradas": nuevas}, ensure_ascii=False, separators=(",", ":")))
                if ahora - estado >= 1:
                    await repartir(clientes_logs, json.dumps({"tipo": "estado", **estado_servidor(vueltas / (ahora - estado), lento)}, separators=(",", ":")))
            if ahora - estado >= 1:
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
    if not ruta.startswith("/api/logs"):
        ms = round((time.perf_counter() - empezo) * 1000, 1)
        # Lo estático y lo que las pantallas piden cada pocos segundos va como debug, para que no tape lo demás.
        estatico = ruta.startswith(("/estatico", "/qr.svg", "/favicon")) or (
            request.method == "GET" and ruta.startswith(("/api/presentaciones/", "/api/organizador")))
        nivel = "error" if r.status_code >= 500 else "aviso" if r.status_code >= 400 else "debug" if estatico else "info"
        log(nivel, "http", f"{request.method} {ruta} → {r.status_code} en {ms} ms", estado=r.status_code, ms=ms,
            consulta=str(request.url.query) or None)
    return r


def estado_servidor(fps: float = 0.0, lento: float = 0.0) -> dict:
    """Cómo va el servidor, para la cabecera de la pantalla de logs."""
    return {"activo_s": round(time.time() - ARRANQUE), "fps": round(fps, 1), "vuelta_max_ms": round(lento * 1000, 1),
            "fuente": "camara" if noche.camara else "simulador", "hora": hhmm(noche.t_sim), "vel": noche.vel,
            "pausa": noche.pausa, "preparada": noche.preparada, "progreso": [noche.i, len(noche.mensajes)],
            "pistas": len(noche.vigia.vivas), "corrillos": len(noche.vigia.corrillos), "avisos": len(noche.vigia.avisos),
            "clientes": {"sala": len(clientes), "logs": len(clientes_logs)}, "entradas": log.n,
            "hilos": [t.name for t in threading.enumerate()]}


@app.websocket("/ws/sala")
async def ws_sala(ws: WebSocket):
    await ws.accept()
    clientes.add(ws)
    log("info", "ws", f"Se conecta una pantalla de sala ({len(clientes)} abiertas)")
    try:
        while True:
            orden = json.loads(await ws.receive_text())
            o = orden.get("orden")
            if o == "pausa":
                noche.pausa = not noche.pausa
                log("info", "mandos", "Pausa" if noche.pausa else "Sigue la noche")
            elif o == "reiniciar":
                noche.reiniciar()
            elif o == "vel":
                noche.vel = max(0.5, min(240.0, float(orden["valor"])))
                log("info", "mandos", f"Velocidad ×{noche.vel:.0f}")
            elif o == "ir":
                noche.ir(float(orden["valor"]))
            elif o == "avisos":
                noche.cambiar_avisos()
            elif o == "aviso_directo" and noche.avisos:
                noche.avisos.en_directo(noche.det, orden.get("persona") or noche.avisos.quien_en_directo(noche.seguir))
    except WebSocketDisconnect:
        clientes.discard(ws)
        log("info", "ws", f"Se cierra una pantalla de sala ({len(clientes)} abiertas)")


@app.websocket("/ws/fuente")
async def ws_fuente(ws: WebSocket):
    """Entrada de la cámara: posiciones o anclajes, el mismo formato que el simulador."""
    await ws.accept()
    log("info", "camara", "Se conecta una fuente de posiciones")
    n = 0
    try:
        while True:
            m = json.loads(await ws.receive_text())
            if not noche.camara:
                noche.camara, noche.mensajes = True, []
                noche.reiniciar(apuntar=False)
                log("aviso", "camara", "Llega la cámara: se para la reproducción y manda la cámara")
            noche.entrar(m)
            n += 1
    except WebSocketDisconnect:
        log("aviso", "camara", f"Se desconecta la fuente de posiciones tras {n} mensajes")


@app.websocket("/ws/logs")
async def ws_logs(ws: WebSocket):
    await ws.accept()
    clientes_logs.add(ws)
    await ws.send_text(json.dumps({"tipo": "historial", "entradas": log.ultimas(1500)}, ensure_ascii=False, separators=(",", ":")))
    await ws.send_text(json.dumps({"tipo": "estado", **estado_servidor()}, separators=(",", ":")))
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        clientes_logs.discard(ws)


@app.get("/api/logs")
def api_logs(desde: int = 0, n: int = 1500):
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


@app.get("/api/presentaciones/{pid}")
def api_presentaciones(pid: str):
    ps = presentaciones()
    persona = lambda x: {"nombre": noche.nombres.get(x, x), "rol": noche.roles.get(x, "")}
    return {
        "enviadas": [{"para": p["para"], **persona(p["para"]), "estado": "aceptada" if p["estado"] == "aceptada" else "pendiente"}
                     for p in ps if p["de"] == pid],
        "recibidas": [{"de": p["de"], **persona(p["de"]), "estado": p["estado"]}
                      for p in ps if p["para"] == pid and p["estado"] != "rechazada"],
    }


@app.post("/api/presentacion")
async def api_presentacion(request: Request):
    c = await request.json()
    de, para, accion = str(c.get("de", "")), str(c.get("para", "")), c.get("accion")
    if de == para or de not in noche.nombres or para not in noche.nombres or accion not in ("pedir", "anular", "aceptar", "rechazar"):
        log("aviso", "presentaciones", "Petición de presentación no válida", de=de, para=para, accion=accion)
        return JSONResponse({"error": "petición no válida"}, 400)
    ps = presentaciones()
    nd, np_ = noche.nombres[de], noche.nombres[para]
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
    c = await request.json()
    pid, nota = str(c.get("persona", "")), c.get("nota")
    if pid not in noche.nombres or nota not in (1, 2, 3, 4, 5):
        return JSONResponse({"error": "valoración no válida"}, 400)
    vs = leer(SALIDA / "valoraciones.json", {})
    vs[pid] = {"nota": nota, "comentario": str(c.get("comentario") or "")[:400], "t": time.time()}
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
def numero(x) -> float | None:
    try:
        return float(str(x).split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return None


def resumen_edicion() -> dict:
    v, inf = valor_sala(), leer(MOTOR / "informe.json", {}).get("cifras", {})
    val, pres = resumen_valoraciones(), resumen_presentaciones()
    conocidos = next((x for k, x in inf.items() if "tiempo de coincidencia" in k.lower() and "conocidos" in k.lower()), None)
    return {"asistentes": numero(inf.get("Asistentes")), "pct": v.get("pct"), "pasaron": v.get("pasaron"), "valian": v.get("valian"),
            "sin_ninguna": v.get("sin_ninguna"), "pendientes_media": v.get("pendientes_media"),
            "parejas_nuevas": numero(inf.get("Parejas nuevas")), "pct_conocidos": numero(conocidos),
            "valoracion": val.get("media"), "valoraciones": val["n"], "presentaciones": pres["aceptadas"]}


@app.get("/api/ediciones")
def api_ediciones():
    return {"actual": resumen_edicion(), "ediciones": leer(SALIDA / "ediciones.json", [])}


@app.post("/api/ediciones")
async def api_guardar_edicion(request: Request):
    c = await request.json()
    nombre = str(c.get("nombre") or "").strip()[:60] or datetime.now(MADRID).strftime("Edición del %d/%m/%Y %H:%M")
    eds = leer(SALIDA / "ediciones.json", [])
    eds.append({"id": uuid.uuid4().hex[:8], "nombre": nombre, "fecha": datetime.now(MADRID).isoformat(timespec="minutes"), "cifras": resumen_edicion()})
    guardar("ediciones.json", eds)
    log("info", "ediciones", f"Se guarda la edición «{nombre}»")
    return api_ediciones()


@app.delete("/api/ediciones/{eid}")
def api_quitar_edicion(eid: str):
    eds = leer(SALIDA / "ediciones.json", [])
    quitada = next((e for e in eds if e["id"] == eid), None)
    guardar("ediciones.json", [e for e in eds if e["id"] != eid])
    if quitada:
        log("info", "ediciones", f"Se quita la edición «{quitada['nombre']}»")
    return api_ediciones()


@app.post("/api/demo/borrar")
async def api_borrar_demo(request: Request):
    """Deja la demo como nueva: borra presentaciones y valoraciones (las ediciones se quedan)."""
    que = [x for x in (await request.json()).get("que", []) if x in ("presentaciones", "valoraciones")]
    for x in que:
        guardar(f"{x}.json", [] if x == "presentaciones" else {})
    log("aviso", "sistema", f"Datos de la demo borrados: {', '.join(que) or 'nada'}")
    return {"borrado": que}


@app.get("/api/sala")
def api_sala(a: str = "R066", b: str = "R051"):
    noche.seguir = (a, b)
    cargar_casa()
    return {"casa": CASA, "url_movil": f"{base_movil()}/movil?p={a}",
            "nombres": {x: noche.nombres.get(x, x) for x in (a, b)}}


@app.get("/api/calibracion")
def api_calibracion():
    """El modelo de la Imou, para dibujar la sala desde donde la ve la cámara (sala?vista=camara)."""
    return leer(RAIZ / "app" / "vision" / "calibracion.json", {})


@app.get("/api/figuras")
def api_figuras():
    """Lo que hace falta para dibujar a cada persona en la sala, del kit y del motor. Solo se usa
    para quien tiene nombre en ese momento; los puntos sin nombre se dibujan como silueta gris."""
    kit = RAIZ / "kit" / "json"
    resp = {r["id"]: r for r in leer(kit / "respuestas.json", [])}
    empresa = {h["persona_id"]: h["empresa"] for h in leer(kit / "historial_laboral.json", []) if h.get("actual") == "Sí"}
    out = {}
    for p in leer(MOTOR / "perfiles.json", []):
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
def api_nova(pid: str, nueva: bool = False):
    """Lo que vino a buscar y no estaba en la sala, en Nova Recruiter. Con ?nueva=1 lo busca otra vez
    (Claude + el MCP de Nova, ~1 min); si no, devuelve lo último que se buscó."""
    ruta = MOTOR / f"nova_{pid}.json"
    if nueva:
        try:
            from app.nova.buscar import buscar
            return buscar(pid)
        except Exception as e:  # sin conexión con Nova o con Claude: se queda lo último
            log("aviso", "nova", f"No se pudo buscar en Nova para {pid}: {str(e)[:200]}")
            if not ruta.exists():
                return JSONResponse({"error": str(e)[:200]}, 503)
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
            "evento": cifras.get("evento", {}), "valor": valor_sala(),
            "valoraciones": resumen_valoraciones(), "presentaciones": resumen_presentaciones()}


MODELO_CHAT = "claude-fable-5-2"   # si no está disponible, la API pasa a otro modelo
SISTEMA_CHAT = """Eres el analista de Vision Network para el organizador de un evento de networking.
Vision Network detecta con una cámara quién coincide con quién en un corrillo (solo posiciones, ni caras ni audio)
y lo cruza con lo que cada asistente dijo que venía a buscar. Responde en español, claro y breve,
a las preguntas del organizador sobre lo que pasó en el evento y qué podría hacer distinto la próxima vez.

Reglas:
- Usa solo los datos de abajo. Si algo no está en ellos, dilo; no inventes cifras.
- Al dar una cifra, di de dónde sale (p. ej. «41 de 135 conversaciones que valían la pena»).
- Privacidad: no hay nombres ni ids y no debes intentar identificar a nadie. Cualquier cifra de menos
  de 5 personas se dice «menos de 5».
- Se sabe con quién coincidió cada uno en un corrillo, no de qué se habló.
- Distingue lo que dicen los datos de tus interpretaciones o recomendaciones.
- Escribe como una persona del equipo que conoce los datos: frases normales y directas, como en un correo.
- Nada de formato: sin negritas, sin títulos, sin tablas, sin emojis y sin guiones largos. Una lista
  corta solo si de verdad hay varias cosas en paralelo.
- Ve al grano. No empieces alabando la pregunta ni repitiéndola, no cierres con un resumen ni ofreciendo
  más ayuda, y no hables de ti ni de cómo funcionas."""


def datos_chat() -> str:
    """Lo mismo que ve el organizador (cifras agregadas, sin nombres), para el chat."""
    informe, cifras, v = leer(MOTOR / "informe.json", {}), leer(SIM / "cifras.json", {}), valor_sala()
    v = {k: x for k, x in v.items() if k != "red"}
    if v.get("motivos"):
        v["motivos"] = [{"motivo": m, "valian_la_pena": t, "pasaron": p} for m, t, p in v["motivos"]]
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
    la respuesta en texto según se escribe."""
    cuerpo = await request.json()
    mensajes = [{"role": m["role"], "content": str(m["content"])[:4000]}
                for m in cuerpo.get("mensajes", [])[-20:] if m.get("role") in ("user", "assistant") and m.get("content")]
    if not mensajes or mensajes[-1]["role"] != "user":
        return JSONResponse({"error": "falta la pregunta"}, 400)
    log("info", "chat", f"Pregunta del organizador: «{mensajes[-1]['content'][:140]}»", turnos=len(mensajes))
    import anthropic
    from app.motor.llm import cliente

    def generar():
        try:
            with cliente().beta.messages.stream(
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
                log("info", "chat", f"Respuesta en {time.perf_counter() - empezo:.1f} s", modelo=final.model,
                    entrada=final.usage.input_tokens, salida=final.usage.output_tokens, fin=final.stop_reason)
                if final.stop_reason == "refusal":
                    yield "\n\n(A esto no se puede responder.)"
        except anthropic.AuthenticationError:
            log("error", "chat", "La clave de la API no vale")
            yield "\n\n(La clave de la API no vale: revisa ANTHROPIC_API_KEY en .env.)"
        except anthropic.APIError as e:
            log("error", "chat", f"La API no ha podido responder: {str(e)[:200]}")
            yield f"\n\n(No se ha podido responder: {str(e)[:200]})"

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


def red_anonima(pares: list, asistentes: int) -> dict:
    """La red de la sala para el organizador: puntos sin nombre ni id (un número barajado) y,
    por cada conversación que valía la pena, si pasó y su primer motivo."""
    import random
    ids = sorted({x for p in pares for x in (p["a"], p["b"])})
    random.Random(7).shuffle(ids)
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
    noche = Noche(a.vel, a.camara)
    if a.avisos:
        noche.cambiar_avisos()
    print(f"\n  Sala:        http://localhost:{PUERTO}/\n  Móvil:       {base_movil()}/movil?p=R066"
          f"\n  Organizador: http://localhost:{PUERTO}/organizador\n  Logs:        http://localhost:{PUERTO}/logs\n")
    uvicorn.run(app, host="0.0.0.0", port=PUERTO, log_level="warning")

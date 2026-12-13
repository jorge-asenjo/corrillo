"""Servidor de la demo: reproduce la noche (o recibe la cámara), detecta corrillos y lo manda a la web.

    .venv/bin/python app/web/servidor.py            # noche simulada, la hora en unos 72 s
    .venv/bin/python app/web/servidor.py --vel 1    # en tiempo real
    .venv/bin/python app/web/servidor.py --camara   # sin reproducción: espera posiciones en /ws/fuente

La fuente: cualquier programa puede mandar por WebSocket a /ws/fuente mensajes con el formato de
posiciones o de anclajes de arquitectura.md (uno por mensaje). En cuanto llega uno, la reproducción
se para y manda la cámara. La web no cambia.
"""
import argparse
import asyncio
import json
import math
import socket
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "app" / "simulador"))
sys.path.insert(0, str(RAIZ))
from detector import SEG_MIN, VEZ_MIN, Detector, leer_jsonl  # noqa: E402

SIM = RAIZ / "app" / "simulador" / "salida"
MOTOR = RAIZ / "app" / "motor" / "salida"
ENC_CAMARA = Path(__file__).resolve().parent / "salida" / "encuentros_camara.json"
WEB = Path(__file__).resolve().parent / "estatico"
FPS = 12                     # fotogramas por segundo hacia la web


def leer(ruta: Path, defecto=None):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return defecto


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


class Noche:
    """Estado de la sala: el detector, quién es quién y lo que se reproduce."""

    def __init__(self, vel: float, camara: bool):
        self.vel, self.pausa = vel, False
        self.camara = camara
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
        self.reiniciar()

    def reiniciar(self):
        self.det = Detector()
        self.i = 0
        self.ultimo: dict | None = None
        self.t0 = self.mensajes[0]["t"] if self.mensajes else None
        self.t_sim = self.t0

    def entrar(self, m: dict):
        if "persona" in m:
            self.det.anclar(m)
        else:
            self.det.paso(m)
            self.ultimo = m
            self.t_sim = m["t"]
            if self.t0 is None:
                self.t0 = m["t"]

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
        }


noche: Noche
clientes: set[WebSocket] = set()


@asynccontextmanager
async def vida(_app):
    async def bucle():
        antes = guardado = time.perf_counter()
        while True:
            await asyncio.sleep(1 / FPS)
            ahora = time.perf_counter()
            noche.avanzar(ahora - antes)
            antes = ahora
            if noche.camara and ahora - guardado > 10:
                guardado = ahora
                noche.guardar_encuentros()
            if clientes:
                texto = json.dumps(noche.foto(), separators=(",", ":"))
                for ws in list(clientes):
                    try:
                        await ws.send_text(texto)
                    except Exception:
                        clientes.discard(ws)
    tarea = asyncio.create_task(bucle())
    yield
    tarea.cancel()
    n = noche.guardar_encuentros()
    if noche.camara:
        print(f"{n} encuentros de la cámara en {ENC_CAMARA.relative_to(RAIZ)}")


app = FastAPI(lifespan=vida)


@app.middleware("http")
async def sin_cache(request, call_next):
    """Que el proyector y el móvil cojan siempre la última versión de la web."""
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-store"
    return r


@app.websocket("/ws/sala")
async def ws_sala(ws: WebSocket):
    await ws.accept()
    clientes.add(ws)
    try:
        while True:
            orden = json.loads(await ws.receive_text())
            if orden.get("orden") == "pausa":
                noche.pausa = not noche.pausa
            elif orden.get("orden") == "reiniciar":
                noche.reiniciar()
            elif orden.get("orden") == "vel":
                noche.vel = max(0.5, min(240.0, float(orden["valor"])))
    except WebSocketDisconnect:
        clientes.discard(ws)


@app.websocket("/ws/fuente")
async def ws_fuente(ws: WebSocket):
    """Entrada de la cámara: posiciones o anclajes, el mismo formato que el simulador."""
    await ws.accept()
    try:
        while True:
            m = json.loads(await ws.receive_text())
            if not noche.camara:
                noche.camara, noche.mensajes = True, []
                noche.reiniciar()
            noche.entrar(m)
    except WebSocketDisconnect:
        pass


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
            if not ruta.exists():
                return JSONResponse({"error": str(e)[:200]}, 503)
    if not ruta.exists():
        return JSONResponse({"error": "sin buscar"}, 404)
    return leer(ruta, {})


@app.get("/api/organizador")
def api_organizador():
    informe = leer(MOTOR / "informe.json", {})
    cifras = leer(SIM / "cifras.json", {})
    return {"cifras": informe.get("cifras", {}), "lineas": informe.get("lineas", []),
            "evento": cifras.get("evento", {}), "valor": valor_sala()}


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
                yield from s.text_stream
                if s.get_final_message().stop_reason == "refusal":
                    yield "\n\n(A esto no se puede responder.)"
        except anthropic.AuthenticationError:
            yield "\n\n(La clave de la API no vale: revisa ANTHROPIC_API_KEY en .env.)"
        except anthropic.APIError as e:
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


for ruta, archivo in {"/": "sala.html", "/movil": "movil.html", "/organizador": "organizador.html"}.items():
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
    ap.add_argument("--publica", default="", help="dirección pública del túnel para el QR del móvil, p. ej. https://demo.vision-network.space")
    a = ap.parse_args()
    PUERTO = a.puerto
    PUBLICA = a.publica
    noche = Noche(a.vel, a.camara)
    print(f"\n  Sala:        http://localhost:{PUERTO}/\n  Móvil:       {base_movil()}/movil?p=R066"
          f"\n  Organizador: http://localhost:{PUERTO}/organizador\n")
    uvicorn.run(app, host="0.0.0.0", port=PUERTO, log_level="warning")

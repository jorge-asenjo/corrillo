"""El vigía: quién lleva un rato solo (o en pareja con un conocido) y qué ve Claude en ese momento.

Aquí no hay ninguna llamada a Claude. Lo que tiene que ser exacto va en código:
- Quién está en la sala y dónde: lo que dice el detector en este instante (solo pistas con nombre).
- A quién conoce cada uno: las relaciones del kit y las parejas que ya llevan 60 s juntas esta noche.
- El disparador: 4 minutos sola, o en pareja con alguien que ya conocía (de antes o de esta noche).
- Los topes, para no dar la lata: a cada persona, 2 avisos por noche y 15 minutos entre uno y otro;
  a nadie se le manda gente más de 3 veces por noche ni más de una vez cada 10 minutos.
- La discreción (la misma regla que el motor) y los permisos: solo sale como candidato quien ha dicho
  que sí a que se diga dónde está, y solo recibe avisos quien los ha pedido.

Claude recibe la foto de ese momento y decide si avisa, de quién y con qué frase (decidir.py).
Las horas son las de la noche (segundos de los mensajes de posiciones), no las del reloj del portátil:
así la noche simulada da siempre los mismos disparos, vaya a la velocidad que vaya.
"""
import hashlib
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from app.motor.kit import RAIZ, Sala
from app.motor.reglas import motivo_fuera

UMBRAL_S = 4 * 60          # sola (o en pareja con un conocido) durante esto: se mira la sala
ENTRE_AVISOS_S = 15 * 60   # a la misma persona, como mucho un aviso cada 15 minutos
MAX_AVISOS = 2             # y dos por noche
TRAS_NO_S = 8 * 60         # si Claude decide no avisar (o falla), no se vuelve a mirar a esa persona en 8 min
MAX_CONSULTAS = 3          # ni se pregunta por ella más de 3 veces por noche (coste)
OBJETIVO_ENTRE_S = 10 * 60 # a nadie se le manda gente más de una vez cada 10 minutos
OBJETIVO_MAX = 3           # ni más de 3 veces por noche
POR_MINUTO = 4             # como mucho 4 consultas por minuto de noche en toda la sala
SEG_CONOCIDO = 60.0        # una pareja que lleva esto junta esta noche ya se ha visto (como el detector)

PERMISOS = Path(__file__).resolve().parent / "datos" / "permisos.json"

# Sitios de la Nova House para decir dónde está alguien, en metros del plano (app/web/casa.json).
# Cada uno: (rectángulo x0, y0, x1, y1, «en …», «cerca de …»). Un punto es un rectángulo sin ancho.
SITIOS = [
    ((0.08, 2.5, 0.93, 4.6), "en el sofá azul de la pared de ladrillo", "cerca del sofá azul de la pared de ladrillo"),
    ((0.08, 4.9, 0.93, 6.5), "en el sofá marrón de la pared de ladrillo", "cerca del sofá marrón de la pared de ladrillo"),
    ((1.75, 0.08, 3.65, 0.93), "en el sofá claro de las ventanas de pavés", "cerca del sofá claro de las ventanas de pavés"),
    ((0.2, 0.6, 0.8, 2.3), "en los sillones de la esquina del pavés", "cerca de los sillones de la esquina del pavés"),
    ((10.65, 1.65, 11.42, 3.15), "en el sofá de la entrada", "cerca del sofá de la entrada"),
    ((1.1, 6.98, 3.9, 7.36), "en la barra, la mesa de la comida bajo la tele", "cerca de la barra, bajo la tele"),
    ((1.3, 1.1, 4.2, 3.0), "en la alfombra gris del centro", "cerca de la alfombra gris del centro"),
    ((8.6, 1.4, 10.4, 3.4), "en la alfombra de triángulos de la entrada", "cerca de la alfombra de triángulos de la entrada"),
    ((4.4, 3.7, 4.4, 3.7), "junto al pilar del centro", "cerca del pilar del centro"),
    ((8.6, 3.7, 8.6, 3.7), "junto al pilar de delante de la puerta", "cerca del pilar de delante de la puerta"),
    ((10.9, 2.8, 11.5, 5.6), "junto a la pared verde", "cerca de la pared verde"),
    ((5.9, 7.35, 7.1, 8.15), "junto a la mesa de palés", "cerca de la mesa de palés"),
]
# Palabras que nombran un sitio: si la frase de Claude dice una, tiene que ser el sitio del candidato o del puente.
PALABRAS_SITIO = ["sofá azul", "sofá marrón", "sofá claro", "sillones", "sofá de la entrada", "barra",
                  "mesa de la comida", "tele", "alfombra gris", "alfombra de triángulos", "pilar del centro",
                  "pilar de delante", "pared verde", "mesa de palés", "pavés"]


def sitio(x: float, y: float) -> str:
    """Dónde está un punto del plano de la casa, dicho como lo diría alguien de la sala."""
    mejor, dist = SITIOS[0], float("inf")
    for s in SITIOS:
        x0, y0, x1, y1 = s[0]
        d = math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))
        if d < dist:
            mejor, dist = s, d
    return mejor[1] if dist <= 0.7 else mejor[2]


def de_simulador_a_casa(x: float, y: float) -> tuple[float, float]:
    """La noche simulada vive en su zona de 10 × 6 m (casa.json → evento): un giro y un traslado."""
    ev = _evento()
    return (ev["esquina"][0] + x * ev["eje_x"][0] + y * ev["eje_y"][0],
            ev["esquina"][1] + x * ev["eje_x"][1] + y * ev["eje_y"][1])


_EV: dict = {}


def _evento() -> dict:
    if not _EV:
        _EV.update(json.loads((RAIZ / "app" / "web" / "casa.json").read_text(encoding="utf-8"))["evento"])
    return _EV


@dataclass
class Permisos:
    """Lo que cada asistente aceptó al inscribirse. En la demo, simulado (datos/permisos.json)."""
    sin_avisos: set[str] = field(default_factory=set)     # no quiere recibir avisos
    no_ubicable: set[str] = field(default_factory=set)    # no quiere que se diga a otros dónde está

    @classmethod
    def leer(cls, ruta: Path = PERMISOS) -> "Permisos":
        d = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
        return cls(set(d.get("sin_avisos", [])), set(d.get("no_ubicable", [])))

    def recibe(self, pid: str) -> bool:
        return pid not in self.sin_avisos

    def ubicable(self, pid: str) -> bool:
        return pid not in self.no_ubicable


def clave(foto: dict) -> str:
    """La misma foto da la misma clave: con ella se guarda y se reproduce lo que decidió Claude."""
    return hashlib.sha1(json.dumps(foto, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


@dataclass
class Resultado:
    """Lo que vuelve de decidir: la decisión validada (o None) y lo que costó."""
    decision: dict | None
    fuente: str                      # «grabado», «directo», «sin red» o «error»
    errores: list[str] = field(default_factory=list)
    segundos: float | None = None
    dolares: float | None = None
    uso: dict | None = None


@dataclass
class Aviso:
    """Un disparo del vigía y lo que se decidió."""
    t: float
    para: str
    clave: str
    foto: dict
    resultado: Resultado | None      # None mientras Claude piensa (en directo)

    @property
    def avisa(self) -> bool:
        return bool(self.resultado and self.resultado.decision and self.resultado.decision.get("avisar"))


PENDIENTE = object()                 # decidir() lo devuelve cuando la respuesta llegará después


class Vigia:
    """Se alimenta tras cada paso del detector, con el mismo mensaje. Devuelve los avisos que salen."""

    def __init__(self, sala: Sala, permisos: Permisos, decidir: Callable[["Aviso"], object],
                 a_casa: Callable[[float, float], tuple[float, float]] = de_simulador_a_casa):
        self.sala, self.permisos, self.decidir, self.a_casa = sala, permisos, decidir, a_casa
        self.desde: dict[str, float] = {}          # persona -> desde cuándo está sola o en pareja con un conocido
        self.grupo: dict[str, int] = {}            # persona -> corrillo del detector (-1, suelta)
        self.grupo_desde: dict[str, float] = {}    # persona -> desde cuándo está en ese corrillo (o suelta)
        self.llegada: dict[str, float] = {}
        self.vistos: dict[str, set[str]] = {p: set() for p in sala.ids}   # parejas con 60 s juntas esta noche
        self.proxima: dict[str, float] = {}        # persona -> antes de esto no se la vuelve a mirar
        self.recibidos: dict[str, int] = {}        # avisos que ha recibido
        self.consultas: dict[str, int] = {}        # veces que se ha preguntado a Claude por ella
        self.objetivo: dict[str, list[float]] = {} # persona -> cuándo se ha mandado a alguien hacia ella
        self.propuestos: dict[str, set[str]] = {}  # persona -> a quién se le ha propuesto ya (no se repite)
        self.consultas_t: list[float] = []         # todas las consultas, para el tope por minuto
        self.avisos: list[Aviso] = []
        self.ahora: dict = {}                      # lo último que se vio: persona -> (x, y, pista)
        self.t = 0.0
        self.t0: float | None = None               # el primer mensaje: el inicio de la noche

    # --- Lo que pasa en cada paso ---

    def paso(self, det, msg: dict) -> list[Aviso]:
        """Tras det.paso(msg). Solo lee el detector; no lo cambia."""
        t = float(msg["t"])
        self.t = t
        if self.t0 is None:
            self.t0 = t
        nombre = det.nombre
        ahora = {}
        for p in msg["puntos"]:
            k = int(p["pista"])
            if k in nombre and nombre[k] in self.vistos:
                ahora[nombre[k]] = (float(p["x"]), float(p["y"]), k)
        self.ahora = ahora
        miembros: dict[int, list[int]] = {}
        for k, g in det.ultimo.items():
            if g != -1:
                miembros.setdefault(g, []).append(k)
        for g, ks in miembros.items():             # quién se ha visto ya esta noche (60 s juntos)
            con = sorted(nombre[k] for k in ks if k in nombre and nombre[k] in self.vistos)
            for i, a in enumerate(con):
                for b in con[i + 1:]:
                    if b not in self.vistos[a]:
                        c = (a, b)
                        if det.juntos.get(c, 0.0) + det.vez_actual.get(c, 0.0) >= SEG_CONOCIDO:
                            self.vistos[a].add(b)
                            self.vistos[b].add(a)
        for p in [p for p in self.desde if p not in ahora]:
            del self.desde[p]
        for p in [p for p in self.grupo if p not in ahora]:
            del self.grupo[p], self.grupo_desde[p]
        for p, (_, _, k) in ahora.items():
            self.llegada.setdefault(p, t)
            g = det.ultimo.get(k, -1)
            if self.grupo.get(p) != g:
                self.grupo[p], self.grupo_desde[p] = g, t
            if self._aislada(p, k, g, miembros, nombre):
                self.desde.setdefault(p, t)
            else:
                self.desde.pop(p, None)
        salen = []
        for p in sorted(self.desde):
            if t - self.desde[p] >= UMBRAL_S and self._puede(p, t):
                salen.append(self._disparar(det, p, t))
        return salen

    def _aislada(self, p: str, k: int, g: int, miembros: dict, nombre: dict) -> bool:
        """Sola, o en pareja con alguien que ya conocía (de antes o de esta noche). Un corrillo de tres
        o más, aunque sean conocidos, es un grupo: no se le molesta."""
        if g == -1:
            return True
        otros = [j for j in miembros.get(g, []) if j != k]
        return len(otros) == 1 and otros[0] in nombre and (
            nombre[otros[0]] in self.sala.conoce[p] or nombre[otros[0]] in self.vistos.get(p, ()))

    def _puede(self, p: str, t: float) -> bool:
        self.consultas_t = [x for x in self.consultas_t if x > t - 60]
        return (self.permisos.recibe(p) and t >= self.proxima.get(p, 0.0)
                and self.recibidos.get(p, 0) < MAX_AVISOS and self.consultas.get(p, 0) < MAX_CONSULTAS
                and len(self.consultas_t) < POR_MINUTO)

    def _disparar(self, det, p: str, t: float) -> Aviso:
        foto = self.foto(det, p, t)
        aviso = Aviso(t, p, clave(foto), foto, None)
        self.consultas[p] = self.consultas.get(p, 0) + 1
        self.consultas_t.append(t)
        self.proxima[p] = t + TRAS_NO_S          # mientras Claude piensa, o si dice que no
        self.avisos.append(aviso)
        r = self.decidir(aviso)
        if r is not PENDIENTE:
            self.llega(aviso, r)
        return aviso

    def llega(self, aviso: Aviso, r: Resultado) -> None:
        """La decisión de Claude (grabada o en directo). Aquí se apuntan los topes."""
        aviso.resultado = r
        if aviso.avisa:
            d = aviso.resultado.decision
            self.recibidos[aviso.para] = self.recibidos.get(aviso.para, 0) + 1
            self.proxima[aviso.para] = aviso.t + ENTRE_AVISOS_S
            self.objetivo.setdefault(d["persona"], []).append(aviso.t)
            self.propuestos.setdefault(aviso.para, set()).add(d["persona"])

    # --- Lo que ve Claude ---

    def _objetivo_libre(self, q: str, t: float) -> bool:
        veces = self.objetivo.get(q, [])
        return len(veces) < OBJETIVO_MAX and all(t - x >= OBJETIVO_ENTRE_S for x in veces)

    def _estado(self, q: str, t: float, det) -> tuple[str, list[str]]:
        """«sola» o «en un corrillo de N», y quién está con ella (ids con nombre)."""
        g = self.grupo.get(q, -1)
        if g == -1:
            return "sola", []
        k = self.ahora[q][2]
        con = sorted(det.nombre[j] for j, gg in det.ultimo.items()
                     if gg == g and j != k and j in det.nombre and det.nombre[j] in self.ahora)
        n = sum(1 for gg in det.ultimo.values() if gg == g)
        return f"en un corrillo de {n}", con

    def foto(self, det, p: str, t: float, nueva: bool = False) -> dict:
        """La situación de este momento para la persona p: todo exacto, redondeado y en orden.
        nueva: una pregunta suelta (la llamada en directo, que no se envía): sin los topes de a quién
        se le propuso ya ni de a quién se le ha mandado gente."""
        s = self.sala
        x, y, _ = self.ahora[p]
        estado, con = self._estado(p, t, det)
        sin_nuevo = round((t - self.desde[p]) / 60) if p in self.desde else 0
        candidatos, conocidos = [], []
        for q in sorted(self.ahora):
            if q == p:
                continue
            qx, qy, _ = self.ahora[q]
            dist = round(math.hypot(qx - x, qy - y), 1)
            q_estado, q_con = self._estado(q, t, det)
            lleva = round((t - self.grupo_desde.get(q, t)) / 60)
            base = {"id": q, "distancia_m": dist, "estado": q_estado, "lleva_min": lleva,
                    "sitio": sitio(*self.a_casa(qx, qy)) if self.permisos.ubicable(q) else None}
            if q in s.conoce[p] or q in self.vistos[p]:
                if self.permisos.ubicable(q):
                    conocidos.append({**base, "de_antes": q in s.conoce[p]})
                continue
            if not self.permisos.ubicable(q) or not (nueva or self._objetivo_libre(q, t)):
                continue
            if not nueva and q in self.propuestos.get(p, ()):   # ya se le propuso: no se repite
                continue
            if motivo_fuera(s, self.vistos, p, q):         # discreción (ya conocidos y ya vistos, arriba)
                continue
            puentes = sorted(c for c in s.conoce[p] & s.conoce[q]
                             if c in self.ahora and self.permisos.ubicable(c)
                             and not (s.discreto(p) and s.actuales(c) & s.actuales(p)))
            candidatos.append({**base, "con_conocidos_tuyos": [c for c in q_con if c in s.conoce[p] | self.vistos[p]
                                                               and self.permisos.ubicable(c)],
                               "puentes_en_la_sala": puentes})
        candidatos.sort(key=lambda c: (c["distancia_m"], c["id"]))
        conocidos.sort(key=lambda c: (c["distancia_m"], c["id"]))
        return {
            "minuto": round((t - (self.t0 or t)) / 60),
            "lector": {"id": p, "estado": estado, "con": con, "aislada_min": sin_nuevo,
                       "en_la_sala_min": round((t - self.llegada.get(p, t)) / 60),
                       "sitio": sitio(*self.a_casa(x, y)),
                       "avisos_esta_noche": self.recibidos.get(p, 0)},
            "candidatos": candidatos,
            "conocidos_en_la_sala": conocidos,
        }

    def foto_de(self, det, p: str) -> dict | None:
        """La foto de alguien ahora mismo, aunque no le toque aviso (para la llamada en directo)."""
        return self.foto(det, p, self.t, nueva=True) if p in self.ahora else None


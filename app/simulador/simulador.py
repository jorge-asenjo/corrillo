"""La sala simulada: las 48 personas de Madrid del kit durante una hora de evento.

Emite posiciones con el mismo formato que la cámara (docs/arquitectura.md, «Los formatos»), unas 5 por
segundo, y los anclajes de la puerta. Aparte guarda la verdad: quién estuvo en el corrillo de quién
y cuánto rato. El detector no ve la verdad; solo sirve para medirlo.

Cómo se mueve la gente:
- Llegan por la puerta escalonadas, enseñan su QR (anclaje) y van a buscar a alguien.
- Cada cierto tiempo cada persona decide: quedarse, irse a otro corrillo, abordar a alguien que
  está solo, ir a la barra o quedarse un rato sola. Pesa sobre todo a quién conoce (relaciones.csv,
  más si la cercanía es media), un poco el azar y lo cómoda que se siente haciendo networking (P15).
- Con quien ya has hablado mucho rato apetece menos seguir: así los corrillos se deshacen.
- Unos cuantos se van antes de que acabe.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\simulador.py [--semilla 7] [--ruido 0.1] [--cortes 0]
"""
import argparse
import json
import math
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path

import numpy as np

from kit import Kit, cargar

DT = 0.2                         # 5 posiciones por segundo
DURACION = 3600.0                # una hora
ANCHO, ALTO = 10.0, 6.0          # metros
PUERTA = np.array([0.35, 3.0])
BARRA_X, BARRA_Y = (6.6, 9.4), 5.3
TAM_MAX = 6                      # más de 6 ya no es un corrillo, es un público
HUECO_VEZ = 30.0                 # separados más de esto: la siguiente vez que coinciden cuenta como otra
VEZ_MIN = 20.0                   # una vez cuenta si dura al menos esto
INICIO = datetime(2026, 12, 13, 19, 0, tzinfo=timezone(timedelta(hours=1)))   # domingo, 19:00 en Madrid

AFIN_MEDIA, AFIN_DEBIL = 6.0, 3.0
ENTRAR = {2: 1.0, 3: 0.9, 4: 0.6, 5: 0.2, 6: 0.04}      # ganas de entrar en un corrillo que se queda en ese tamaño
SEGUIR = {2: 1.0, 3: 0.9, 4: 0.7, 5: 0.45, 6: 0.25}     # ganas de seguir en uno de ese tamaño
HUECO = 0.4                                              # metros libres entre dos corrillos vecinos
APARTE = 0.15                                           # sacar a un conocido de su corrillo para hablar aparte


def norma(v) -> float:
    return math.hypot(v[0], v[1])


def radio(n: int) -> float:
    """Radio del círculo de un corrillo de n personas: 1,1 m entre dos y unos 2 m de lado a lado con seis."""
    return 0.3 + 0.115 * n


@dataclass(eq=False)
class Corrillo:
    id: int
    centro: np.ndarray
    miembros: list = field(default_factory=list)
    angulos: dict = field(default_factory=dict)


@dataclass(eq=False)
class Persona:
    i: int
    id: str
    abierta: float                  # 0 a 1, sale de P15
    llegada: float
    salida: float
    vmax: float
    estado: str = "antes"           # antes, puerta, andando, corrillo, barra, solo, saliendo, fuera
    destino: str | None = None      # adónde va cuando anda: grupo, barra, solo o puerta
    grupo: Corrillo | None = None
    en_sitio: bool = False          # ya está en su hueco del corrillo
    proxima: float = math.inf       # cuándo vuelve a decidir
    objetivo: np.ndarray | None = None
    pista: int | None = None
    recientes: deque = field(default_factory=lambda: deque(maxlen=2))
    ultima_barra: float = -1e9
    tramo_desde: float = 0.0
    se_fue: float | None = None


class Sala:
    def __init__(self, kit: Kit, semilla: int = 7, ruido: float = 0.1, cortes: float = 0.0,
                 reanclaje: float = 120.0):
        self.kit = kit
        self.rng = np.random.default_rng(semilla)
        self.ruido, self.cortes, self.reanclaje = ruido, cortes, reanclaje
        self.t0 = INICIO.timestamp()
        rng = self.rng
        self.personas: list[Persona] = []
        for i, pk in enumerate(sorted(kit.personas.values(), key=lambda p: p.id)):
            llegada = float(min(rng.exponential(300.0), 1500.0))
            r = rng.random()
            salida = float(rng.uniform(2300, 3400) if r < 0.25 else rng.uniform(3400, 3590) if r < 0.45 else math.inf)
            self.personas.append(Persona(i, pk.id, (pk.p15 - 1) / 4, llegada, salida, float(rng.uniform(0.8, 1.2))))
        self.n = len(self.personas)
        self.pos = np.zeros((self.n, 2))
        self.vaiven = np.zeros((self.n, 2))         # balanceo de quien está parado hablando
        self.grupos: list[Corrillo] = []
        self.siguiente_grupo = 1
        self.pistas_usadas: set[int] = set()
        self.anclajes: list[dict] = []
        self.anclajes_pendientes: list[tuple[float, Persona, str]] = []
        # La verdad
        self.juntos: dict[tuple[str, str], float] = defaultdict(float)
        self.ultima_vez: dict[tuple[str, str], float] = {}
        self.vez_actual: dict[tuple[str, str], float] = defaultdict(float)
        self.veces: dict[tuple[str, str], int] = defaultdict(int)
        self.grupo_max: dict[tuple[str, str], int] = defaultdict(int)
        self.tramos: list[dict] = []
        self.tiempo = {p.id: defaultdict(float) for p in self.personas}
        self.conoce = {tuple(sorted(par)) for par in kit.cercania}

    # ---------- afinidad y decisiones ----------

    def afinidad(self, p: Persona, q: Persona) -> float:
        c = self.kit.cercania.get(frozenset((p.id, q.id)))
        if c:
            base, harto = (AFIN_MEDIA if c == "Media" else AFIN_DEBIL), 2400.0
        else:
            base, harto = 0.05 + 0.25 * p.abierta, 300.0
        return base / (1.0 + self.juntos.get(self.clave(p, q), 0.0) / harto)

    @staticmethod
    def clave(p: Persona, q: Persona) -> tuple[str, str]:
        return (p.id, q.id) if p.id < q.id else (q.id, p.id)

    def estancia(self, p: Persona, g: Corrillo, quedarse: bool = False) -> float:
        otros = [m for m in g.miembros if m is not p]
        fr = sum(self.kit.se_conocen(p.id, m.id) for m in otros) / max(1, len(otros))
        mediana = 300.0 if quedarse else 360.0 * (1 + 1.0 * fr)
        return float(np.clip(mediana * math.exp(self.rng.normal(0, 0.55)), 40, 1500))

    def decidir(self, p: Persona, t: float) -> None:
        opciones: list[tuple[float, str, object]] = []
        yo = self.pos[p.i]
        for g in self.grupos:
            if g is p.grupo:
                otros = [m for m in g.miembros if m is not p]
                if otros:
                    w = sum(self.afinidad(p, m) for m in otros) * SEGUIR.get(len(g.miembros), 0.0)
                    opciones.append((w, "quedarse", g))
            elif len(g.miembros) < TAM_MAX:
                d = norma(g.centro - yo)
                extranos = sum(not self.kit.se_conocen(p.id, m.id) for m in g.miembros)
                w = (sum(self.afinidad(p, m) for m in g.miembros) * ENTRAR[len(g.miembros) + 1] * math.exp(-d / 5)
                     * (0.45 + 0.4 * p.abierta) ** extranos)     # un corrillo de desconocidos corta
                if g.id in p.recientes:
                    w *= 0.25
                opciones.append((w, "grupo", g))
        for q in self.personas:
            if q is p or q.salida <= t:
                continue
            if q.estado in ("solo", "barra"):            # abordar a quien está solo
                f = 0.9
            elif q.en_sitio and len(q.grupo.miembros) >= (4 if q.grupo is p.grupo else 3):
                f = APARTE
            else:
                continue
            d = norma(self.pos[q.i] - yo)
            opciones.append((f * self.afinidad(p, q) * math.exp(-d / 5), "persona", q))
        opciones.append((1.0 if t - p.ultima_barra > 900 else 0.05, "barra", None))
        opciones.append((0.1 + 0.25 * (1 - p.abierta), "solo", None))

        pesos = np.array([w for w, _, _ in opciones])
        _, que, cual = opciones[self.rng.choice(len(opciones), p=pesos / pesos.sum())]
        if que == "quedarse":
            p.proxima = t + self.estancia(p, cual, quedarse=True)
            return
        if que == "persona":
            sitio = self.buscar_sitio(self.pos[cual.i], radio(2))
            if sitio is None:
                que = "barra"
            else:
                self.dejar(p, t)
                self.dejar(cual, t)
                g = self.nuevo_grupo(sitio)
                self.unir(cual, g)
                self.unir(p, g)
                return
        if que == "grupo":
            self.dejar(p, t)
            self.unir(p, cual)
            return
        self.dejar(p, t)
        p.estado, p.destino = "andando", que
        p.objetivo = self.sitio_barra() if que == "barra" else self.sitio_solo()

    # ---------- corrillos ----------

    def nuevo_grupo(self, centro: np.ndarray) -> Corrillo:
        g = Corrillo(self.siguiente_grupo, centro.copy())
        self.siguiente_grupo += 1
        self.grupos.append(g)
        return g

    def unir(self, p: Persona, g: Corrillo) -> None:
        g.miembros.append(p)
        p.grupo, p.en_sitio, p.estado, p.destino, p.proxima = g, False, "andando", "grupo", math.inf
        self.recolocar(g)

    def dejar(self, p: Persona, t: float) -> None:
        g = p.grupo
        if g is None:
            return
        if p.en_sitio:
            self.tramos.append({"persona": p.id, "corrillo": g.id, "desde": round(p.tramo_desde, 1), "hasta": round(t, 1)})
        g.miembros.remove(p)
        p.grupo, p.en_sitio = None, False
        p.recientes.append(g.id)
        if len(g.miembros) == 1:              # el que se queda solo se lo piensa unos segundos
            q = g.miembros[0]
            self.dejar(q, t)
            q.estado, q.destino, q.objetivo = "solo", None, self.pos[q.i].copy()
            q.proxima = t + float(self.rng.uniform(3, 15))
            return                            # al irse q, el corrillo ya se ha borrado
        if not g.miembros:
            self.grupos.remove(g)
        else:
            self.recolocar(g)

    def recolocar(self, g: Corrillo) -> None:
        """Reparte los huecos del círculo sin cruzar a nadie: se respeta el orden en que ya están."""
        ang = {m.id: math.atan2(*(self.pos[m.i] - g.centro)[::-1]) for m in g.miembros}
        orden = sorted(g.miembros, key=lambda m: ang[m.id])
        base = ang[orden[0].id]
        g.angulos = {m.id: base + 2 * math.pi * k / len(orden) for k, m in enumerate(orden)}

    def hueco(self, p: Persona) -> np.ndarray:
        g = p.grupo
        a, r = g.angulos[p.id], radio(len(g.miembros))
        return (g.centro[0] + r * math.cos(a), g.centro[1] + r * math.sin(a))

    def zona_libre(self, c: np.ndarray, r: float, sin: Corrillo | None = None) -> bool:
        x, y = c
        if not (0.25 + r <= x <= ANCHO - 0.25 - r and 0.25 + r <= y <= ALTO - 0.25 - r):
            return False
        if x > 6.2 and y > 4.5:               # la barra
            return False
        if x < 1.5 and 2.2 < y < 3.8:         # la puerta
            return False
        return all(norma(g.centro - c) >= r + radio(len(g.miembros)) + HUECO
                   for g in self.grupos if g is not sin)

    def buscar_sitio(self, cerca: np.ndarray, r: float) -> np.ndarray | None:
        cand = np.r_[cerca + self.rng.normal(0, 1.2, (40, 2)),
                     self.rng.uniform((0, 0), (ANCHO, ALTO), (40, 2))]
        libres = [c for c in cand if self.zona_libre(c, r)]
        if libres:
            return min(libres, key=lambda c: norma(c - cerca))
        # Sala llena: se apretujan donde más hueco queda (los corrillos se apartan luego un poco).
        dentro = [c for c in cand if 0.25 + r <= c[0] <= ANCHO - 0.25 - r and 0.25 + r <= c[1] <= ALTO - 0.25 - r]
        return max(dentro or [cerca], key=lambda c: min((norma(g.centro - c) - radio(len(g.miembros)) for g in self.grupos), default=9.0))

    def sitio_barra(self) -> np.ndarray:
        ocupados = [self.pos[q.i] for q in self.personas if q.estado == "barra" or q.destino == "barra"]
        cand = [np.array([x, BARRA_Y]) for x in self.rng.uniform(*BARRA_X, 12)]
        return max(cand, key=lambda c: min((norma(c - o) for o in ocupados), default=9.0))

    def sitio_solo(self) -> np.ndarray:
        """Junto a una pared, lejos de los corrillos (mirar el móvil, esperar a alguien)."""
        mejor, mejor_d = None, -1.0
        for _ in range(30):
            lado = self.rng.integers(3)
            if lado == 0:
                c = np.array([self.rng.uniform(2, 9.5), 0.5])
            elif lado == 1:
                c = np.array([9.5, self.rng.uniform(0.5, 4.0)])
            else:
                c = np.array([self.rng.uniform(2, 6), 5.5])
            d = min((norma(g.centro - c) - radio(len(g.miembros)) for g in self.grupos), default=9.0)
            if d > mejor_d:
                mejor, mejor_d = c, d
        return mejor

    # ---------- un paso de la simulación ----------

    def nueva_pista(self) -> int:
        while True:
            k = int(self.rng.integers(1, 1000))
            if k not in self.pistas_usadas:
                self.pistas_usadas.add(k)
                return k

    def paso(self, t: float) -> None:
        rng = self.rng
        for p in self.personas:                                  # llegadas
            if p.estado == "antes" and t >= p.llegada:
                self.pos[p.i] = PUERTA + (0.1, rng.uniform(-0.4, 0.4))
                p.estado, p.objetivo, p.pista = "puerta", self.pos[p.i].copy(), self.nueva_pista()
                p.proxima = t + float(rng.uniform(5, 10))
                self.anclajes_pendientes.append((t + float(rng.uniform(2, 4)), p, "puerta"))
        for p in self.personas:                                  # se van
            if p.estado not in ("antes", "fuera", "saliendo") and t >= p.salida:
                self.dejar(p, t)
                p.estado, p.destino, p.objetivo, p.proxima = "saliendo", "puerta", PUERTA.copy(), math.inf
        for k in rng.permutation(self.n):                        # decisiones
            p = self.personas[k]
            if t >= p.proxima and p.estado in ("puerta", "corrillo", "barra", "solo"):
                p.proxima = math.inf
                self.decidir(p, t)
        if self.cortes:                                          # el seguimiento pierde a alguien
            for p in self.personas:
                if p.pista is not None and rng.random() < self.cortes * DT / 3600:
                    p.pista = self.nueva_pista()
                    if self.reanclaje > 0:
                        self.anclajes_pendientes.append((t + self.reanclaje, p, "qr"))
        for item in [a for a in self.anclajes_pendientes if a[0] <= t]:
            self.anclajes_pendientes.remove(item)
            ta, p, origen = item
            if p.pista is not None:
                self.anclajes.append({"t": round(self.t0 + ta, 1), "pista": p.pista, "persona": p.id, "origen": origen})
        self.mover(t)
        self.contar(t)

    def mover(self, t: float) -> None:
        rng = self.rng
        vivos = [p for p in self.personas if p.estado not in ("antes", "fuera")]
        if not vivos:
            return
        for g in self.grupos:                                    # los corrillos se apartan si se pisan
            gx, gy = g.centro
            rg = radio(len(g.miembros))
            mx = my = 0.0
            for h in self.grupos:
                if g is h:
                    continue
                dx, dy = gx - h.centro[0], gy - h.centro[1]
                dist = math.hypot(dx, dy) or 1e-6
                if dist < rg + radio(len(h.miembros)) + HUECO:
                    mx += 0.08 * DT * dx / dist
                    my += 0.08 * DT * dy / dist
            if mx or my:
                g.centro = np.clip(g.centro + (mx, my), 0.25 + rg, (ANCHO - 0.25 - rg, ALTO - 0.25 - rg))
        idx = np.array([p.i for p in vivos])
        P = self.pos[idx]
        T = np.empty_like(P)
        vmax = np.empty(len(vivos))
        andando = np.zeros(len(vivos), bool)
        for k, p in enumerate(vivos):
            T[k] = self.hueco(p) if p.grupo is not None else p.objetivo
            andando[k] = p.estado in ("andando", "saliendo") and not p.en_sitio
            vmax[k] = p.vmax
        d = T - P
        dist = np.hypot(d[:, 0], d[:, 1])
        vel = np.where(andando, np.minimum(vmax, 1.5 * dist), np.minimum(0.25, 0.6 * dist))
        v = d * (vel / np.maximum(dist, 1e-6))[:, None]
        diff = P[:, None, :] - P[None, :, :]                     # no atravesarse
        dd = np.hypot(diff[..., 0], diff[..., 1]) + np.eye(len(vivos))
        cerca = (dd < 0.5) & ~np.eye(len(vivos), dtype=bool)
        empuje = (cerca * ((0.5 - dd) / 0.5 * 0.8 / dd))[:, :, None] * diff
        v += empuje.sum(1) * np.where(andando, 1.0, 0.3)[:, None]
        if self.grupos and andando.any():                        # rodear los corrillos ajenos
            C = np.array([g.centro for g in self.grupos])
            R = np.array([radio(len(g.miembros)) + 0.45 for g in self.grupos])
            ajeno = np.array([[g is not p.grupo for g in self.grupos] for p in vivos])
            dc = P[:, None, :] - C[None, :, :]
            ndc = np.maximum(np.hypot(dc[..., 0], dc[..., 1]), 1e-6)
            fuera = ((ndc < R[None, :]) & ajeno & andando[:, None])[:, :, None]
            v += (fuera * 0.8 * dc / ndc[:, :, None]).sum(1)
            v[andando] += rng.normal(0, 0.05, (int(andando.sum()), 2))
        P = np.clip(P + v * DT, 0.15, (ANCHO - 0.15, ALTO - 0.15))
        self.pos[idx] = P
        tau, sigma = 4.0, 0.05                                   # balanceo de quien está parado
        self.vaiven[idx] += -self.vaiven[idx] * DT / tau + sigma * math.sqrt(2 * DT / tau) * rng.normal(size=(len(vivos), 2))

        for k, p in enumerate(vivos):                            # ¿ha llegado?
            if p.grupo is not None and not p.en_sitio:
                if norma(np.subtract(self.hueco(p), P[k])) < 0.3:
                    p.en_sitio, p.estado, p.tramo_desde = True, "corrillo", t
                    p.proxima = t + self.estancia(p, p.grupo)
            elif p.estado in ("andando", "saliendo") and norma(p.objetivo - P[k]) < 0.25:
                if p.destino == "puerta":
                    p.estado, p.pista, p.se_fue = "fuera", None, t
                elif p.destino == "barra":
                    p.estado, p.ultima_barra, p.proxima = "barra", t, t + float(rng.uniform(60, 150))
                else:
                    p.estado, p.proxima = "solo", t + float(rng.uniform(30, 100))
                p.destino = None

    def contar(self, t: float) -> None:
        """La verdad: dos personas están juntas si están en su hueco del mismo corrillo."""
        for p in self.personas:
            if p.estado not in ("antes", "fuera"):
                e = "corrillo" if p.en_sitio else ("andando" if p.estado in ("andando", "saliendo") else p.estado)
                self.tiempo[p.id][e] += DT
                self.tiempo[p.id]["presente"] += DT
        for g in self.grupos:
            dentro = [m for m in g.miembros if m.en_sitio]
            if len(dentro) < 2:
                continue
            for m in dentro:
                self.tiempo[m.id]["tam_x_seg"] += DT * len(dentro)
                if any(self.clave(m, o) in self.conoce for o in dentro if o is not m):
                    self.tiempo[m.id]["con_conocido"] += DT
            for p, q in combinations(dentro, 2):
                c = self.clave(p, q)
                if t - self.ultima_vez.get(c, -1e9) > HUECO_VEZ:
                    self.cerrar_vez(c)
                self.juntos[c] += DT
                self.vez_actual[c] += DT
                self.ultima_vez[c] = t
                self.grupo_max[c] = max(self.grupo_max[c], len(dentro))

    def cerrar_vez(self, c: tuple[str, str]) -> None:
        if self.vez_actual.get(c, 0.0) >= VEZ_MIN:
            self.veces[c] += 1
        self.vez_actual[c] = 0.0

    def puntos(self) -> list[dict]:
        vis = [p for p in self.personas if p.pista is not None and p.estado not in ("antes", "fuera")]
        if not vis:
            return []
        idx = [p.i for p in vis]
        xy = self.pos[idx] + self.vaiven[idx] * np.array([[p.en_sitio] for p in vis])
        if self.ruido > 0:
            xy = xy + self.rng.normal(0, self.ruido, xy.shape)
        xy = np.clip(xy, 0, (ANCHO, ALTO)).round(2).tolist()
        return [{"pista": p.pista, "x": x, "y": y} for p, (x, y) in zip(vis, xy)]

    # ---------- el evento entero ----------

    def correr(self, salida: Path | None = None) -> dict:
        f = open(salida / "posiciones.jsonl", "w", encoding="utf-8") if salida else None
        pasos = int(round(DURACION / DT))
        for k in range(pasos):
            t = k * DT
            self.paso(t)
            if f:
                f.write(json.dumps({"t": round(self.t0 + t, 1), "fuente": "simulador", "puntos": self.puntos()},
                                   separators=(",", ":")) + "\n")
        fin = pasos * DT
        for p in self.personas:
            self.dejar(p, fin)
        for c in list(self.vez_actual):
            self.cerrar_vez(c)
        if f:
            f.close()
            with open(salida / "anclajes.jsonl", "w", encoding="utf-8") as fa:
                for a in sorted(self.anclajes, key=lambda a: a["t"]):
                    fa.write(json.dumps(a, ensure_ascii=False) + "\n")
        verdad = self.verdad(fin)
        if salida:
            (salida / "verdad.json").write_text(json.dumps(verdad, ensure_ascii=False, indent=1), encoding="utf-8")
        return verdad

    def verdad(self, fin: float) -> dict:
        parejas = [{"a": a, "b": b, "segundos": round(s), "veces": max(1, self.veces[(a, b)]),
                    "grupo_max": self.grupo_max[(a, b)], "se_conocian": self.kit.se_conocen(a, b)}
                   for (a, b), s in sorted(self.juntos.items(), key=lambda kv: -kv[1])]
        return {
            "inicio": self.t0, "duracion": fin,
            "asistentes": [{"persona": p.id, "llegada": round(p.llegada, 1),
                            "salida": round(p.se_fue, 1) if p.se_fue is not None else None,
                            **{k: round(v) for k, v in self.tiempo[p.id].items()}}
                           for p in self.personas if p.estado != "antes"],
            "parejas": parejas,
            "tramos": sorted(self.tramos, key=lambda r: (r["persona"], r["desde"])),
        }


def simular(semilla: int = 7, ruido: float = 0.1, cortes: float = 0.0, reanclaje: float = 120.0,
            salida: Path | None = None, kit: Kit | None = None) -> dict:
    sala = Sala(kit or cargar(), semilla, ruido, cortes, reanclaje)
    if salida:
        salida.mkdir(parents=True, exist_ok=True)
    return sala.correr(salida)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--semilla", type=int, default=7)
    ap.add_argument("--ruido", type=float, default=0.1, help="error de posición en metros, como el de la cámara")
    ap.add_argument("--cortes", type=float, default=0.0, help="veces por persona y hora que el seguimiento la pierde")
    ap.add_argument("--reanclaje", type=float, default=120.0, help="segundos hasta que vuelve a tener nombre (0 = nunca)")
    ap.add_argument("--salida", type=Path, default=Path(__file__).parent / "salida")
    a = ap.parse_args()
    v = simular(a.semilla, a.ruido, a.cortes, a.reanclaje, a.salida)
    print(f"{len(v['asistentes'])} asistentes, {len(v['parejas'])} parejas que coincidieron en un corrillo. En {a.salida}.")


if __name__ == "__main__":
    main()

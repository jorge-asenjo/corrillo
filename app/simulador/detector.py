"""Detector de corrillos: de posiciones a encuentros.

Parte de pruebas/minimo_grupos.py y hace lo mismo sin la parte de vídeo: lee posiciones con el formato
de docs/arquitectura.md, le da igual que vengan del simulador o de la cámara, y saca encuentros.

Las reglas (docs/arquitectura.md, «El detector de corrillos»):
- Solo cuentan quienes se mueven a menos de 0,3 m/s.
- Un grupo es un conjunto de esas personas que cabe en un diámetro de 2 m (enlace completo).
- Se suman segundos por pareja. Un encuentro cuenta si la pareja acumula 60 s o más.

Dos modos:
- «enlace»: lo de minimo_grupos.py, cada instante por separado.
- «seguido» (por defecto): los corrillos duran en el tiempo y, para entrar o seguir en uno, cuenta la
  distancia a su centro y no a la persona más cercana. En la sala simulada se inventa menos de la
  mitad de parejas y yerra mucho menos en los segundos (ver NOTAS.md).

Lo que se añade a minimo_grupos.py:
- La velocidad y la posición se suavizan con lo del último segundo. Sin eso, un error de 10 cm en
  cada posición (lo normal con la cámara) da velocidades de 0,7 m/s y nadie parece quieto.
- Los anclajes dicen qué pista es qué persona. Una pista sin anclaje cuenta para el tamaño del grupo,
  pero no entra en ningún encuentro (regla 4 de privacidad).
- «veces»: cada vez que la pareja vuelve a juntarse tras más de 30 s separada, si dura 20 s o más.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\detector.py POSICIONES.jsonl [--anclajes ANCLAJES.jsonl] [-o encuentros.json] [--modo enlace]

En POSICIONES también pueden venir los anclajes mezclados, una línea cada uno.
"""
import argparse
import gzip
import json
import math
from collections import defaultdict, deque
from itertools import combinations
from pathlib import Path
from typing import Iterable

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

DIAMETRO_MAX_M = 2.0    # en un grupo, nadie a más de esto de otro
VEL_MAX_M_S = 0.3       # por encima va andando: no cuenta
SEG_MIN = 60.0          # segundos acumulados para llamarlo encuentro
VENTANA_POS = 0.6       # segundos que se promedian para la posición
VENTANA_VEL = 1.0       # la velocidad se mide sobre este tramo
HUECO_VEZ = 30.0        # separados más de esto, la siguiente vez cuenta como otra
VEZ_MIN = 20.0          # una vez cuenta si dura al menos esto
DT_MAX = 1.0            # si faltan mensajes, no se cuenta más de esto de golpe

# Modo «seguido»: los corrillos duran en el tiempo y se mira la distancia al centro del corrillo.
VEL_SALIR = 0.5         # quien ya está en un corrillo solo sale si se mueve a más de esto
R_SEGUIR = 1.3          # ni sale si se queda a menos de esto del centro de su corrillo
MARGEN_ENTRAR = 0.4     # entra en un corrillo si está a menos de (radio del corrillo + esto) de su centro
DIAMETRO_NUEVO = 1.6    # dos o más sueltos y quietos que caben en este diámetro forman corrillo nuevo


def grupos(pos: np.ndarray, quietos: np.ndarray, diametro: float = DIAMETRO_MAX_M) -> np.ndarray:
    """Etiqueta de grupo por punto (-1 = solo o andando). Enlace completo: no encadena grupos vecinos."""
    etiquetas = -np.ones(len(pos), int)
    idx = np.flatnonzero(quietos)
    if len(idx) >= 2:
        lab = fcluster(linkage(pos[idx], "complete"), t=diametro, criterion="distance")
        for g in np.unique(lab):
            if (lab == g).sum() >= 2:
                etiquetas[idx[lab == g]] = g
    return etiquetas


class Detector:
    def __init__(self, vel_max: float = VEL_MAX_M_S, diametro: float = DIAMETRO_MAX_M, vez_min: float = 0.0,
                 modo: str = "seguido"):
        self.vel_max, self.diametro, self.vez_min, self.modo = vel_max, diametro, vez_min, modo
        self.corrillo_de: dict[int, int] = {}          # modo seguido: pista -> corrillo
        self.siguiente = 1
        self.historia: dict[int, deque] = {}           # pista -> (t, x, y) del último par de segundos
        self.nombre: dict[int, str] = {}               # pista -> persona
        self.t_prev: float | None = None
        self.juntos: dict[tuple[str, str], float] = defaultdict(float)
        self.ultima_vez: dict[tuple[str, str], float] = {}
        self.vez_actual: dict[tuple[str, str], float] = defaultdict(float)
        self.veces: dict[tuple[str, str], int] = defaultdict(int)
        self.grupo_max: dict[tuple[str, str], int] = defaultdict(int)
        self.mensajes = 0
        self.ultimo: dict[int, int] = {}               # pista -> grupo en el último paso (-1 = suelto)

    def anclar(self, a: dict) -> None:
        """Une una pista con una persona. Si esa persona tenía otra pista, la vieja se queda sin nombre."""
        for pista in [k for k, v in self.nombre.items() if v == a["persona"]]:
            del self.nombre[pista]
        self.nombre[int(a["pista"])] = a["persona"]

    @staticmethod
    def _suave(h: deque, t: float) -> tuple[tuple[float, float], float]:
        """Posición media del último trozo y velocidad respecto a un segundo antes (inf si no hay historia)."""
        ax = ay = bx = by = 0.0
        na = nb = 0
        for tt, x, y in h:
            if tt >= t - VENTANA_POS:
                ax, ay, na = ax + x, ay + y, na + 1
            elif t - VENTANA_VEL - VENTANA_POS <= tt <= t - VENTANA_VEL:
                bx, by, nb = bx + x, by + y, nb + 1
        p = (ax / na, ay / na)
        if not nb:
            return p, float("inf")
        return p, math.hypot(p[0] - bx / nb, p[1] - by / nb) / VENTANA_VEL

    def paso(self, msg: dict) -> None:
        t = float(msg["t"])
        dt = 0.0 if self.t_prev is None else min(max(t - self.t_prev, 0.0), DT_MAX)
        self.t_prev = t
        self.mensajes += 1
        vistos = set()
        for p in msg["puntos"]:
            k = int(p["pista"])
            vistos.add(k)
            h = self.historia.setdefault(k, deque())
            h.append((t, float(p["x"]), float(p["y"])))
            while h and h[0][0] < t - VENTANA_VEL - VENTANA_POS - 0.05:
                h.popleft()
        for k in list(self.historia):
            if k not in vistos:
                del self.historia[k]               # pista perdida: si vuelve con el mismo número, empieza de cero
        if len(vistos) < 2:
            return
        pistas = list(vistos)
        pos, vel = zip(*(self._suave(self.historia[k], t) for k in pistas))
        pos, vel = np.array(pos), np.array(vel)
        if self.modo == "seguido":
            et = self._seguir(pistas, pos, vel)
        else:
            et = grupos(pos, vel < self.vel_max, self.diametro)
        self.ultimo = dict(zip(pistas, et.tolist()))
        if not dt:
            return
        for g in set(et.tolist()) - {-1}:
            miembros = [pistas[i] for i in np.flatnonzero(et == g)]
            con_nombre = sorted(self.nombre[k] for k in miembros if k in self.nombre)
            for a, b in combinations(con_nombre, 2):
                c = (a, b)
                if t - self.ultima_vez.get(c, -1e9) > HUECO_VEZ:
                    self._cerrar_vez(c)
                self.vez_actual[c] += dt
                self.ultima_vez[c] = t
                self.grupo_max[c] = max(self.grupo_max[c], len(miembros))

    def corrillos_ahora(self) -> list[list[int]]:
        """Los corrillos del último paso, como listas de pistas. Solo lee: no cambia nada."""
        por: dict[int, list[int]] = defaultdict(list)
        for k, g in self.ultimo.items():
            if g != -1:
                por[g].append(k)
        return [v for v in por.values() if len(v) >= 2]

    def _seguir(self, pistas: list[int], pos: np.ndarray, vel: np.ndarray) -> np.ndarray:
        """Corrillos que duran: quien está en uno sigue en él mientras no se vaya andando o se aleje
        de su centro. Así el de espaldas del corrillo vecino, que está a medio metro, no se cuela:
        está cerca de una persona, pero lejos del centro del corrillo.
        Es la idea de la formación en F (Kendon): un corrillo es un círculo mirando a un centro vacío."""
        donde = {k: i for i, k in enumerate(pistas)}
        for k in list(self.corrillo_de):                   # quién sale
            if k not in donde or vel[donde[k]] > VEL_SALIR:
                del self.corrillo_de[k]
        def centros() -> dict[int, tuple[np.ndarray, float]]:
            por: dict[int, list[int]] = defaultdict(list)
            for k, g in self.corrillo_de.items():
                por[g].append(donde[k])
            out = {}
            for g, idx in por.items():
                c = pos[idx].mean(axis=0)
                out[g] = (c, float(np.hypot(*(pos[idx] - c).T).mean()) if len(idx) > 1 else 0.0, idx)
            return out
        for g, (c, _, idx) in centros().items():           # quién se ha alejado de su centro
            for i in idx:
                if math.hypot(*(pos[i] - c)) > R_SEGUIR:
                    del self.corrillo_de[pistas[i]]
        cs = centros()
        for g, (_, _, idx) in cs.items():                  # un corrillo de uno ya no es corrillo
            if len(idx) < 2:
                del self.corrillo_de[pistas[idx[0]]]
        cs = {g: v for g, v in centros().items()}
        sueltos = [i for i, k in enumerate(pistas) if k not in self.corrillo_de and vel[i] < self.vel_max]
        # Primero, los sueltos que están juntos forman corrillo entre ellos. Si no, quien acaba de
        # pararse con su pareja al lado de otro corrillo acabaría metido en el de al lado.
        solos = list(sueltos)
        if len(sueltos) >= 2:
            et = grupos(pos[sueltos], np.ones(len(sueltos), bool), DIAMETRO_NUEVO)
            for g in set(et.tolist()) - {-1}:
                nuevo = self.siguiente
                self.siguiente += 1
                for j in np.flatnonzero(et == g):
                    self.corrillo_de[pistas[sueltos[j]]] = nuevo
            solos = [sueltos[j] for j in np.flatnonzero(et == -1)]
        for i in solos:                                    # el que llega solo entra en uno que ya existe
            mejor, holgura = None, 0.0
            for g, (c, r, _) in cs.items():
                h = max(r, 0.5) + MARGEN_ENTRAR - math.hypot(*(pos[i] - c))
                if h > holgura:
                    mejor, holgura = g, h
            if mejor is not None:
                self.corrillo_de[pistas[i]] = mejor
        return np.array([self.corrillo_de.get(k, -1) for k in pistas])

    def _cerrar_vez(self, c: tuple[str, str]) -> None:
        """Cierra un rato juntos. Cuenta como «vez» si dura VEZ_MIN; suma segundos si dura vez_min
        (por defecto todo: probado con 20 y 60 s, no mejora porque lo que se inventa dura minutos)."""
        s = self.vez_actual.get(c, 0.0)
        if s >= VEZ_MIN:
            self.veces[c] += 1
        if s >= self.vez_min:
            self.juntos[c] += s
        self.vez_actual[c] = 0.0

    def encuentros(self, seg_min: float = SEG_MIN) -> list[dict]:
        for c in list(self.vez_actual):
            self._cerrar_vez(c)
        filas = [{"a": a, "b": b, "segundos": round(s), "veces": max(1, self.veces[(a, b)]),
                  "grupo_max": self.grupo_max[(a, b)]}
                 for (a, b), s in self.juntos.items() if s >= seg_min]
        return sorted(filas, key=lambda r: (-r["segundos"], r["a"], r["b"]))


def leer_jsonl(ruta: Path) -> Iterable[dict]:
    abrir = gzip.open if str(ruta).endswith(".gz") else open
    with abrir(ruta, "rt", encoding="utf-8") as f:
        for linea in f:
            if linea.strip():
                yield json.loads(linea)


def detectar(mensajes: Iterable[dict], anclajes: Iterable[dict] = (), seg_min: float = SEG_MIN, **ajustes) -> list[dict]:
    """Encuentros a partir de mensajes de posiciones (y anclajes, sueltos o mezclados en el flujo)."""
    det = Detector(**ajustes)
    pendientes = deque(sorted(anclajes, key=lambda a: a["t"]))
    for m in mensajes:
        if "persona" in m:                     # un anclaje dentro del mismo flujo
            det.anclar(m)
            continue
        while pendientes and pendientes[0]["t"] <= m["t"]:
            det.anclar(pendientes.popleft())
        det.paso(m)
    return det.encuentros(seg_min)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("posiciones", type=Path)
    ap.add_argument("--anclajes", type=Path)
    ap.add_argument("-o", "--salida", type=Path, default=Path("encuentros.json"))
    ap.add_argument("--seg-min", type=float, default=SEG_MIN)
    ap.add_argument("--modo", choices=["seguido", "enlace"], default="seguido",
                    help="seguido: corrillos que duran (por defecto); enlace: cada instante por separado, como minimo_grupos.py")
    a = ap.parse_args()
    anclajes = list(leer_jsonl(a.anclajes)) if a.anclajes else []
    enc = detectar(leer_jsonl(a.posiciones), anclajes, a.seg_min, modo=a.modo)
    a.salida.write_text(json.dumps(enc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(enc)} encuentros de {a.seg_min:g} s o más en {a.salida}.")


if __name__ == "__main__":
    main()

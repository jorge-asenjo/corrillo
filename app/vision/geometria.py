"""La cámara como modelo: de un píxel a un punto del suelo (o a cualquier altura) y al revés.

Ejes los de casa.json: x por el pavés hacia la puerta, y por el ladrillo hacia la tele, z arriba.
Parámetros: posición (x, y, z), rumbo (desde el eje x hacia el y), picado (hacia abajo), giro (alrededor
del eje óptico), f (focal en píxeles a la resolución de trabajo) y k1, k2 (barril de la lente).
"""
import json
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
CALIB = AQUI / "calibracion.json"
CASA = RAIZ / "app" / "web" / "casa.json"

NOMBRES = ["x", "y", "z", "rumbo", "picado", "giro", "f", "k1", "k2"]


def casa():
    return json.loads(CASA.read_text(encoding="utf-8"))


class Camara:
    def __init__(self, p: dict, ancho: int, alto: int):
        self.p = dict(p)
        self.W, self.H = ancho, alto
        self.cx, self.cy = ancho / 2, alto / 2
        self._preparar()

    @classmethod
    def cargar(cls, ancho=2880, alto=1620):
        if CALIB.exists():
            d = json.loads(CALIB.read_text(encoding="utf-8"))
            p = d["parametros"]
            esc = ancho / d.get("ancho", ancho)
            p = {**p, "f": p["f"] * esc}
            return cls(p, ancho, alto)
        c = casa()["camara"]
        f = (ancho / 2) / np.tan(np.radians(c["fov"] / 2))
        return cls({"x": c["x"], "y": c["y"], "z": c["z"], "rumbo": c["rumbo"], "picado": c["picado"],
                    "giro": 0.0, "f": f, "k1": 0.0, "k2": 0.0}, ancho, alto)

    def vector(self):
        return np.array([self.p[k] for k in NOMBRES], float)

    @classmethod
    def desde_vector(cls, v, ancho, alto):
        return cls(dict(zip(NOMBRES, map(float, v))), ancho, alto)

    def _preparar(self):
        r, pi, g = np.radians([self.p["rumbo"], self.p["picado"], self.p["giro"]])
        fw = np.array([np.cos(pi) * np.cos(r), np.cos(pi) * np.sin(r), -np.sin(pi)])
        der = np.cross(fw, [0, 0, 1.0])
        der /= np.linalg.norm(der)
        aba = np.cross(fw, der)
        cg, sg = np.cos(g), np.sin(g)
        der, aba = cg * der + sg * aba, -sg * der + cg * aba
        self.R = np.stack([der, aba, fw])          # filas: ejes de la cámara en el mundo
        self.C = np.array([self.p["x"], self.p["y"], self.p["z"]])
        # Radio hasta el que el barril sigue creciendo (la derivada de r·(1 + k1 r² + k2 r⁴) no se anula).
        k1, k2 = self.p["k1"], self.p["k2"]
        rs = np.linspace(0, 2.0, 400)
        der = 1 + 3 * k1 * rs**2 + 5 * k2 * rs**4
        malo = np.flatnonzero(der <= 0.2)
        self.r2_max = (rs[malo[0]] ** 2) if len(malo) else 4.0

    # mundo -> píxel
    def proyectar(self, P):
        P = np.atleast_2d(np.asarray(P, float))
        Q = (P - self.C) @ self.R.T
        delante = Q[:, 2] > 1e-6
        z = np.where(delante, Q[:, 2], np.nan)
        xn, yn = Q[:, 0] / z, Q[:, 1] / z
        r2 = xn * xn + yn * yn
        # Fuera de lo que ve la lente el polinomio del barril se da la vuelta: no hay píxel.
        r2 = np.where(r2 < self.r2_max, r2, np.nan)
        d = 1 + self.p["k1"] * r2 + self.p["k2"] * r2 * r2
        return np.stack([self.cx + self.p["f"] * xn * d, self.cy + self.p["f"] * yn * d], 1)

    # píxel -> dirección del rayo en el mundo
    def rayos(self, uv):
        uv = np.atleast_2d(np.asarray(uv, float))
        xd, yd = (uv[:, 0] - self.cx) / self.p["f"], (uv[:, 1] - self.cy) / self.p["f"]
        xn, yn = xd.copy(), yd.copy()
        for _ in range(8):                          # quitar el barril (punto fijo)
            r2 = xn * xn + yn * yn
            d = 1 + self.p["k1"] * r2 + self.p["k2"] * r2 * r2
            xn, yn = xd / d, yd / d
        dc = np.stack([xn, yn, np.ones_like(xn)], 1)
        return dc @ self.R

    def a_plano(self, uv, h=0.0):
        """Dónde corta el rayo de cada píxel el plano horizontal z = h. NaN si no lo corta delante."""
        h = np.broadcast_to(np.asarray(h, float), (len(np.atleast_2d(uv)),))
        d = self.rayos(uv)
        s = (h - self.C[2]) / d[:, 2]
        s = np.where(s > 0, s, np.nan)
        return self.C[:2] + s[:, None] * d[:, :2]

    def altura_en(self, xy, v):
        """Altura de la vertical que sube desde el punto del suelo xy y cae en la fila v de la imagen."""
        xy = np.atleast_2d(xy)
        out = []
        for (x, y), vv in zip(xy, np.atleast_1d(v)):
            lo, hi = 0.0, 3.5
            for _ in range(30):
                m = (lo + hi) / 2
                if self.proyectar([x, y, m])[0, 1] > vv:
                    lo = m
                else:
                    hi = m
            out.append((lo + hi) / 2)
        return np.array(out)

    def guardar(self, extra: dict | None = None):
        d = {"ancho": self.W, "alto": self.H, "parametros": {k: round(float(self.p[k]), 5) for k in NOMBRES}}
        d.update(extra or {})
        CALIB.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

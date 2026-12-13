"""Seguimiento en metros sobre el suelo, solo por posición y movimiento (sin apariencia: ver docs/arquitectura.md).

- Empareja con el húngaro por distancia a donde debería estar cada pista; la puerta crece con el tiempo sin verla.
- Dos pasadas: primero las detecciones seguras y después las dudosas, solo para pistas que ya existen.
- Una pista nueva necesita verse 4 veces seguidas, con confianza media de 0,45, antes de salir.
- Si alguien queda tapado (pilar, lámpara, otra persona), su pista sigue saliendo quieta donde se le vio
  durante unos segundos y la recupera si reaparece cerca. Si sale por un borde de la imagen, se borra antes.
"""
import numpy as np
from scipy.optimize import linear_sum_assignment


class Pista:
    def __init__(self, k, pos, t, altura):
        self.k = k
        self.pos = np.array(pos, float)
        self.vel = np.zeros(2)
        self.t = self.t_alta = t
        self.vistas = 1
        self.alturas = [altura] if altura else []
        self.confs = []
        self.borde = False

    def prevista(self, t):
        dt = min(t - self.t, 0.6)                   # no se extrapola más de 0,6 s
        return self.pos + self.vel * dt

    def altura(self):
        return float(np.median(self.alturas[-40:])) if len(self.alturas) >= 3 else None


class Seguidor:
    def __init__(self, puerta=0.9, vel_max=2.0, confirmar=4, tapado_s=6.0, borde_s=1.0, conf_alta=0.4):
        self.puerta, self.vel_max, self.confirmar = puerta, vel_max, confirmar
        self.tapado_s, self.borde_s, self.conf_alta = tapado_s, borde_s, conf_alta
        self.pistas: list[Pista] = []
        self.siguiente = 1

    def _emparejar(self, pistas, dets, t):
        if not pistas or not dets:
            return [], list(range(len(pistas))), list(range(len(dets)))
        coste = np.full((len(pistas), len(dets)), 1e6)
        for i, p in enumerate(pistas):
            pred = p.prevista(t)
            sin_ver = t - p.t
            puerta = min(2.5, self.puerta + self.vel_max * max(0.0, sin_ver - 0.15))
            for j, d in enumerate(dets):
                dist = np.hypot(*(d["pos"] - pred))
                if dist <= puerta:
                    coste[i, j] = dist + 0.15 * min(sin_ver, 3.0)   # a igualdad, la que se vio hace menos
        fil, col = linear_sum_assignment(coste)
        pares = [(i, j) for i, j in zip(fil, col) if coste[i, j] < 1e6]
        usadas_p = {i for i, _ in pares}
        usadas_d = {j for _, j in pares}
        return (pares, [i for i in range(len(pistas)) if i not in usadas_p],
                [j for j in range(len(dets)) if j not in usadas_d])

    def _actualizar(self, p: Pista, d, t):
        dt = max(t - p.t, 1e-3)
        nueva = d["pos"]
        v = (nueva - p.pos) / dt
        rap = np.hypot(*v)
        if rap > 3.0:
            v *= 3.0 / rap
        a = 0.35 if dt < 0.5 else 1.0               # tras un hueco, la velocidad empieza de nuevo
        p.vel = (1 - a) * p.vel + a * v if dt < 0.5 else np.zeros(2)
        g = 0.6                                       # suavizado de la posición (el detector tiembla)
        p.pos = p.pos + g * (nueva - p.pos) if dt < 0.5 else nueva.copy()
        p.t = t
        p.vistas += 1
        p.borde = d.get("borde", False)
        p.confs.append(d["conf"])
        if d.get("altura"):
            p.alturas.append(d["altura"])

    def paso(self, dets, t):
        """dets: [{"pos": array([x, y]), "conf": c, "borde": bool, "altura": h|None}]. Devuelve las pistas que salen."""
        altas = [d for d in dets if d["conf"] >= self.conf_alta]
        bajas = [d for d in dets if d["conf"] < self.conf_alta]
        # Primero las confirmadas, luego las que están empezando.
        conf = [p for p in self.pistas if p.vistas >= self.confirmar]
        nuevas = [p for p in self.pistas if p.vistas < self.confirmar]
        pares, sin_p, sin_d = self._emparejar(conf, altas, t)
        for i, j in pares:
            self._actualizar(conf[i], altas[j], t)
        resto_alt = [altas[j] for j in sin_d]
        quedan = [conf[i] for i in sin_p]
        pares, sin_p, _ = self._emparejar(quedan, bajas, t)
        for i, j in pares:
            self._actualizar(quedan[i], bajas[j], t)
        pares, sin_p2, sin_d = self._emparejar(nuevas, resto_alt, t)
        for i, j in pares:
            self._actualizar(nuevas[i], resto_alt[j], t)
        for j in sin_d:
            d = resto_alt[j]
            # No abrir una pista encima de otra que existe (una persona partida en dos cajas).
            if any(np.hypot(*(d["pos"] - p.prevista(t))) < 0.45 for p in self.pistas):
                continue
            nueva = Pista(0, d["pos"], t, d.get("altura"))
            nueva.confs.append(d["conf"])
            self.pistas.append(nueva)
        # Limpiar: las que empiezan y fallan, las que salen por el borde y las tapadas demasiado tiempo.
        vivas = []
        for p in self.pistas:
            sin_ver = t - p.t
            if p.vistas < self.confirmar and sin_ver > 0.4:
                continue
            if sin_ver > (self.borde_s if p.borde else self.tapado_s):
                continue
            vivas.append(p)
        self.pistas = vivas
        salen = []
        for p in self.pistas:
            if p.vistas >= self.confirmar:
                if p.k == 0 and np.mean(p.confs[-self.confirmar:]) < 0.45:
                    continue                          # algo que parece persona a ratos (un perchero): no sale
                if p.k == 0:
                    p.k, self.siguiente = self.siguiente, self.siguiente + 1
                salen.append(p)
        return salen

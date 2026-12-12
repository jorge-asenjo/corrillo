"""Seguidor por distancia entre centros (no por IoU), pensado para cajas pequeñas de cabeza.

Mide lo mismo que compara_trackers.py para poder comparar.
Uso: python seguidor_centros.py VIDEO PESOS LADO [--puerta 2.5] [--edad 5.0] [--fps 6]
"""
import argparse
import statistics
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment
from ultralytics import YOLO


class SeguidorCentros:
    """Empareja cada detección con la pista más cercana (húngaro), con puerta proporcional al tamaño de la caja."""

    def __init__(self, puerta: float = 2.5, edad_max_s: float = 5.0, min_vistas: int = 2, suavizado: float = 0.5):
        self.puerta, self.edad_max, self.min_vistas, self.alfa = puerta, edad_max_s, min_vistas, suavizado
        self.pistas: dict[int, dict] = {}
        self.siguiente = 1

    def update(self, centros: np.ndarray, lados: np.ndarray, t: float) -> np.ndarray:
        ids = -np.ones(len(centros), int)
        claves = list(self.pistas)
        if claves and len(centros):
            pred = np.array([self.pistas[k]["pos"] + self.pistas[k]["vel"] * (t - self.pistas[k]["t"]) for k in claves])
            d = np.linalg.norm(pred[:, None, :] - centros[None, :, :], axis=2)
            tam = np.array([self.pistas[k]["lado"] for k in claves])
            # La puerta crece un poco con el tiempo sin verla (hasta el doble).
            holgura = np.array([min(2.0, 1.0 + (t - self.pistas[k]["t"])) for k in claves])
            coste = np.where(d <= self.puerta * tam[:, None] * holgura[:, None], d, 1e6)
            fil, col = linear_sum_assignment(coste)
            for f, c in zip(fil, col):
                if coste[f, c] >= 1e6:
                    continue
                p = self.pistas[claves[f]]
                dt = max(t - p["t"], 1e-6)
                vel = (centros[c] - p["pos"]) / dt
                p["vel"] = self.alfa * vel + (1 - self.alfa) * p["vel"]
                p["pos"], p["lado"], p["t"] = centros[c], 0.7 * p["lado"] + 0.3 * lados[c], t
                p["vistas"] += 1
                if p["vistas"] >= self.min_vistas:
                    ids[c] = claves[f]
        for c in np.flatnonzero(ids == -1):
            ya = any(p["t"] == t and np.allclose(p["pos"], centros[c]) for p in self.pistas.values())
            if not ya:
                self.pistas[self.siguiente] = {"pos": centros[c], "vel": np.zeros(2), "lado": lados[c], "t": t, "vistas": 1}
                self.siguiente += 1
        for k in [k for k, p in self.pistas.items() if t - p["t"] > self.edad_max]:
            del self.pistas[k]
        return ids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("pesos")
    ap.add_argument("lado", type=int)
    ap.add_argument("--puerta", type=float, default=2.5)
    ap.add_argument("--edad", type=float, default=5.0)
    ap.add_argument("--fps", type=float, default=6.0)
    ap.add_argument("--conf", type=float, default=0.25)
    a = ap.parse_args()

    modelo = YOLO(a.pesos, task="detect")
    seg = SeguidorCentros(puerta=a.puerta, edad_max_s=a.edad)
    cap = cv2.VideoCapture(a.video)
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
    salto = max(1, round(fps_video / a.fps))
    vida: dict[int, list[int]] = defaultdict(list)
    cuentas, dets = [], []
    i = n = 0
    t0 = time.time()
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % salto == 0:
            ok, frame = cap.retrieve()
            r = modelo.predict(frame, imgsz=a.lado, conf=a.conf, classes=[0], verbose=False, max_det=1000)[0]
            caja = r.boxes.xyxy.numpy()
            centros = np.c_[(caja[:, 0] + caja[:, 2]) / 2, (caja[:, 1] + caja[:, 3]) / 2]
            lados = np.maximum(caja[:, 2] - caja[:, 0], caja[:, 3] - caja[:, 1])
            ids = seg.update(centros, lados, i / fps_video)
            dets.append(len(caja))
            cuentas.append(int((ids >= 0).sum()))
            for k in ids[ids >= 0]:
                vida[int(k)].append(n)
            n += 1
        i += 1
    cap.release()
    dt = time.time() - t0
    paso = salto / fps_video
    largos = {k: v for k, v in vida.items() if len(v) * paso >= 2.0}
    cortes = sum(sum(1 for x, y in zip(v, v[1:]) if y - x > 1) for v in vida.values())
    dur = sorted((len(v) * paso for v in vida.values()), reverse=True)
    print(
        f"centros puerta={a.puerta} edad={a.edad}s | {Path(a.pesos).stem} lado {a.lado} | {n / dt:4.1f} fps | "
        f"detecciones por fotograma: media {statistics.mean(dets):5.1f} | con id: media {statistics.mean(cuentas):5.1f} | "
        f"identidades {len(vida):4d} (>=2 s: {len(largos):3d}) | huecos {cortes:4d} | "
        f"vida media {statistics.mean(dur) if dur else 0:4.1f} s | más largas: " + ", ".join(f"{d:.0f}" for d in dur[:6])
    )


if __name__ == "__main__":
    main()

"""Lo mínimo de punta a punta: cabezas -> seguimiento -> metros -> grupos -> segundos juntos por pareja.

Uso:
    .venv\\Scripts\\python.exe pruebas\\minimo_grupos.py VIDEO [--pesos ...] [--lado 960] [--max 0]

OJO: PIX y MET son de ejemplo. Hay que poner los de la sala (ver docs\\investigacion\\herramientas-vision.md).
"""
import argparse
from collections import defaultdict
from itertools import combinations

import cv2
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from ultralytics import YOLO

FPS_ANALISIS = 6.0
DIAMETRO_MAX_M = 2.0   # en un grupo, nadie a más de esto de otro
VEL_MAX_M_S = 0.3      # por encima va andando: no cuenta
SEG_MIN = 20.0         # segundos acumulados para llamarlo conversación

# Dónde sale la cabeza de alguien puesto en 4 marcas (píxeles) y esas marcas en metros.
PIX = np.float32([[400, 300], [2200, 300], [2400, 1300], [200, 1300]])
MET = np.float32([[0, 0], [8, 0], [8, 5], [0, 5]])
H = cv2.getPerspectiveTransform(PIX, MET)


def a_metros(xy: np.ndarray) -> np.ndarray:
    return cv2.perspectiveTransform(xy.reshape(-1, 1, 2).astype(np.float32), H).reshape(-1, 2)


def grupos(pos: np.ndarray, quietos: np.ndarray, diametro: float = DIAMETRO_MAX_M) -> np.ndarray:
    """Etiqueta de grupo por persona (-1 = sola o andando). Enlace completo: no encadena grupos vecinos."""
    etiquetas = -np.ones(len(pos), int)
    idx = np.flatnonzero(quietos)
    if len(idx) >= 2:
        lab = fcluster(linkage(pos[idx], "complete"), t=diametro, criterion="distance")
        for g in np.unique(lab):
            if (lab == g).sum() >= 2:
                etiquetas[idx[lab == g]] = g
    return etiquetas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--pesos", default="pruebas/modelos/cabezas_scuthead_yolov8n.pt")
    ap.add_argument("--lado", type=int, default=960)
    ap.add_argument("--max", type=int, default=0, help="fotogramas analizados como mucho (0 = todos)")
    a = ap.parse_args()

    modelo = YOLO(a.pesos, task="detect")
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    salto = max(1, round(fps / FPS_ANALISIS))
    dt = salto / fps
    juntos: dict[tuple[int, int], float] = defaultdict(float)   # (id_a, id_b) -> segundos en el mismo grupo
    ultima: dict[int, np.ndarray] = {}                           # id -> última posición en metros
    i = n = 0
    while cap.grab():
        i += 1
        if (i - 1) % salto:
            continue
        if a.max and n >= a.max:
            break
        _, frame = cap.retrieve()
        n += 1
        r = modelo.track(frame, persist=True, imgsz=a.lado, conf=0.25, tracker="bytetrack.yaml", verbose=False)[0]
        if r.boxes.id is None:
            continue
        ids, c = r.boxes.id.int().numpy(), r.boxes.xyxy.numpy()
        pos = a_metros(np.c_[(c[:, 0] + c[:, 2]) / 2, (c[:, 1] + c[:, 3]) / 2])   # centro de cada cabeza
        vel = np.array([np.linalg.norm(pos[k] - ultima[j]) / dt if j in ultima else 0.0 for k, j in enumerate(ids)])
        et = grupos(pos, vel < VEL_MAX_M_S)
        for g in set(et.tolist()) - {-1}:
            for p, q in combinations(sorted(ids[et == g].tolist()), 2):
                juntos[(p, q)] += dt
        ultima = {int(j): pos[k] for k, j in enumerate(ids)}
    cap.release()

    largas = {p: s for p, s in juntos.items() if s >= SEG_MIN}
    print(f"Fotogramas analizados: {n}. Parejas vistas juntas: {len(juntos)}. Con {SEG_MIN:g} s o más: {len(largas)}.")
    for (p, q), s in sorted(juntos.items(), key=lambda kv: -kv[1])[:8]:
        print(f"  {p}-{q}: {s:.0f} s")


if __name__ == "__main__":
    main()

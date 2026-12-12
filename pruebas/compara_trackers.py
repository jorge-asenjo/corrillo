"""Misma medida que pruebas/medir_video.py, pero con el tracker como parámetro (para comparar)."""
import argparse
import statistics
import time
from collections import defaultdict
from pathlib import Path

import cv2
from ultralytics import YOLO


def mide(video: str, modelo_ruta: str, tracker: str, fps_obj: float, lado: int, conf: float, t_max: float) -> None:
    cap = cv2.VideoCapture(video)
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
    salto = max(1, round(fps_video / fps_obj))
    modelo = YOLO(modelo_ruta)
    cuentas: list[int] = []
    vida: dict[int, list[int]] = defaultdict(list)
    i = n = 0
    t0 = time.time()
    while True:
        ok, frame = cap.read()
        if not ok or (t_max and i / fps_video > t_max):
            break
        if i % salto == 0:
            r = modelo.track(frame, persist=True, classes=[0], conf=conf, imgsz=lado, tracker=tracker, verbose=False)[0]
            ids = [] if r.boxes.id is None else [int(x) for x in r.boxes.id.tolist()]
            cuentas.append(len(ids))
            for k in ids:
                vida[k].append(n)
            n += 1
        i += 1
    cap.release()
    dt = time.time() - t0
    seg = 1.0 / (fps_video / salto)
    largos = {k: v for k, v in vida.items() if len(v) * seg >= 2.0}
    cortes = sum(sum(1 for x, y in zip(v, v[1:]) if y - x > 1) for v in vida.values())
    dur = sorted((len(v) * seg for v in vida.values()), reverse=True)
    media_dur = statistics.mean(dur) if dur else 0
    print(
        f"{Path(tracker).stem:<26} | {n / dt:4.1f} fps | con id por fotograma: media {statistics.mean(cuentas):5.1f} | "
        f"identidades {len(vida):4d} (>=2 s: {len(largos):3d}) | huecos {cortes:4d} | "
        f"vida media {media_dur:4.1f} s | más largas: " + ", ".join(f"{d:.0f}" for d in dur[:6])
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--modelo", required=True)
    ap.add_argument("--trackers", nargs="+", required=True)
    ap.add_argument("--fps", type=float, default=6.0)
    ap.add_argument("--lado", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--tmax", type=float, default=0.0)
    a = ap.parse_args()
    print(f"== {Path(a.video).name} | {Path(a.modelo).name} | lado {a.lado} | {a.fps:g} fps analizados")
    for t in a.trackers:
        mide(a.video, a.modelo, t, a.fps, a.lado, a.conf, a.tmax)

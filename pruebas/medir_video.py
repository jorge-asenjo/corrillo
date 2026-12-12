"""Mide cómo aguanta la detección y el seguimiento de personas en un vídeo.

Uso:
    .venv\\Scripts\\python.exe pruebas\\medir_video.py VIDEO --personas 5

Saca por pantalla un resumen y guarda, junto al vídeo, tres fotogramas
anotados (inicio, mitad y final) para ver qué está cogiendo.
"""
import argparse
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
from ultralytics import YOLO


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--personas", type=int, default=0, help="cuántas personas hay de verdad en el vídeo")
    ap.add_argument("--modelo", default="yolo11s.pt")
    ap.add_argument("--fps", type=float, default=6.0, help="fotogramas por segundo que se analizan")
    ap.add_argument("--lado", type=int, default=960, help="tamaño de entrada del modelo")
    ap.add_argument("--conf", type=float, default=0.25)
    a = ap.parse_args()

    ruta = Path(a.video)
    cap = cv2.VideoCapture(str(ruta))
    if not cap.isOpened():
        print(f"No puedo abrir {ruta}")
        return 1
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ancho = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    alto = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    salto = max(1, round(fps_video / a.fps))

    modelo = YOLO(a.modelo)
    cuentas: list[int] = []
    vida: dict[int, list[int]] = defaultdict(list)  # id -> índices de fotograma analizado
    muestras = {}
    mitad = max(1, (total // salto) // 2)
    ultimo = None
    i = n = 0
    t0 = time.time()
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if i % salto == 0:
            r = modelo.track(frame, persist=True, classes=[0], conf=a.conf, imgsz=a.lado,
                             tracker="bytetrack.yaml", verbose=False)[0]
            ids = [] if r.boxes.id is None else [int(x) for x in r.boxes.id.tolist()]
            cuentas.append(len(r.boxes))
            for k in ids:
                vida[k].append(n)
            if n == 0:
                muestras["inicio"] = r.plot()
            elif n == mitad:
                muestras["mitad"] = r.plot()
            ultimo = r
            n += 1
        i += 1
    cap.release()
    dt = time.time() - t0
    if not cuentas:
        print("El vídeo no tiene fotogramas.")
        return 1

    seg = 1.0 / (fps_video / salto)  # segundos entre fotogramas analizados
    largos = {k: v for k, v in vida.items() if len(v) * seg >= 2.0}
    cortes = sum(
        sum(1 for x, y in zip(v, v[1:]) if y - x > 1) for v in vida.values()
    )
    print(f"\n== {ruta.name} ==")
    print(f"Vídeo: {ancho}x{alto}, {total / fps_video:.0f} s. Analizados {n} fotogramas ({a.fps:g} por segundo), modelo {a.modelo}.")
    print(f"Velocidad en este portátil: {n / dt:.1f} fotogramas por segundo.")
    print(f"Personas por fotograma: media {statistics.mean(cuentas):.1f}, mediana {statistics.median(cuentas):g}, mínimo {min(cuentas)}, máximo {max(cuentas)}.")
    if a.personas:
        bien = sum(1 for c in cuentas if c == a.personas)
        menos = sum(1 for c in cuentas if c < a.personas)
        mas = sum(1 for c in cuentas if c > a.personas)
        print(f"Con {a.personas} personas reales: acierta el número en {bien} de {n} fotogramas; ve de menos en {menos} y de más en {mas}.")
    print(f"Identidades distintas que ha repartido: {len(vida)} (que duren 2 s o más: {len(largos)}).")
    if a.personas:
        print(f"  Lo ideal sería {a.personas}. Cada identidad de más es una vez que ha perdido a alguien y lo ha vuelto a coger como nuevo.")
    print(f"Huecos dentro de una misma identidad (la pierde y la recupera): {cortes}.")
    if largos:
        dur = sorted((len(v) * seg for v in largos.values()), reverse=True)
        print("Duración de las identidades más largas (s): " + ", ".join(f"{d:.0f}" for d in dur[:8]))

    if ultimo is not None and n > 1:
        muestras["final"] = ultimo.plot()
    for nombre, img in muestras.items():
        sal = ruta.with_name(f"{ruta.stem}_{nombre}.jpg")
        cv2.imwrite(str(sal), img)
        print(f"Fotograma anotado: {sal}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

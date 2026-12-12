"""Detección pura (sin tracker) en instantes sueltos de un vídeo, con varios modelos.

Uso: python detecta_frames.py VIDEO SALIDA_DIR --t 0.5 3 6 --modelos a.pt b.pt --lado 960 1280 --conf 0.15
"""
import argparse
from pathlib import Path

import cv2
from ultralytics import YOLO


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("salida")
    ap.add_argument("--t", type=float, nargs="+", default=[1.0])
    ap.add_argument("--modelos", nargs="+", required=True)
    ap.add_argument("--lado", type=int, nargs="+", default=[960])
    ap.add_argument("--conf", type=float, default=0.15)
    ap.add_argument("--clases", type=int, nargs="*", default=[0])
    a = ap.parse_args()

    sal = Path(a.salida)
    sal.mkdir(parents=True, exist_ok=True)
    cap = cv2.VideoCapture(a.video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = {}
    for t in a.t:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps))
        ok, f = cap.read()
        if ok:
            frames[t] = f
    cap.release()

    stem = Path(a.video).stem[:18]
    for m in a.modelos:
        modelo = YOLO(m)
        nombre = Path(m).stem
        print(f"\n## {nombre}  clases={modelo.names}")
        for lado in a.lado:
            for t, f in frames.items():
                r = modelo.predict(f, imgsz=lado, conf=a.conf, classes=a.clases, verbose=False, max_det=1000)[0]
                n = len(r.boxes)
                n25 = int((r.boxes.conf >= 0.25).sum()) if n else 0
                n50 = int((r.boxes.conf >= 0.50).sum()) if n else 0
                print(f"  lado {lado} t={t:>4}s: {n} cajas (conf>={a.conf}), {n25} con conf>=0.25, {n50} con conf>=0.5")
                img = r.plot(labels=False, line_width=2)
                h, w = img.shape[:2]
                if w > 1600:
                    img = cv2.resize(img, (1600, int(h * 1600 / w)))
                cv2.imwrite(str(sal / f"{stem}__{nombre}__{lado}__t{t}.jpg"), img)


if __name__ == "__main__":
    main()

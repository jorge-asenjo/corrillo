"""Comprueba el PDF de tarjetas: pasa cada hoja a imagen a 300 ppp, lee el marcador con
OpenCV, comprueba que el ID es el esperado y que el lado mide 12 cm a tamaño real.

    python app/tarjetas/verificar.py [tarjetas.pdf] [--desde 1]
"""
import argparse
from pathlib import Path
import sys

import cv2
import fitz  # PyMuPDF
import numpy as np

PPP = 300
LADO_CM = 12.0


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("pdf", nargs="?", type=Path, default=Path(__file__).with_name("tarjetas.pdf"))
    a.add_argument("--desde", type=int, default=1, help="ID de la primera hoja")
    a.add_argument("--una-cara", action="store_true", help="el PDF tiene una hoja por tarjeta")
    args = a.parse_args()
    caras = 1 if args.una_cara else 2

    aruco = cv2.aruco
    det = aruco.ArucoDetector(aruco.getPredefinedDictionary(aruco.DICT_5X5_50), aruco.DetectorParameters())
    mal = 0
    for n, pag in enumerate(fitz.open(args.pdf)):
        w_cm, h_cm = pag.rect.width / 72 * 2.54, pag.rect.height / 72 * 2.54
        pix = pag.get_pixmap(dpi=PPP, colorspace=fitz.csGRAY)
        img = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width)
        esquinas, ids, _ = det.detectMarkers(img)
        if ids is None or len(ids) != 1:
            print(f"hoja {n + 1}: lee {0 if ids is None else len(ids)} marcadores")
            mal += 1
            continue
        leido = int(ids.flatten()[0])
        p = esquinas[0].reshape(4, 2)
        cm = np.mean([np.linalg.norm(p[i] - p[(i + 1) % 4]) for i in range(4)]) / PPP * 2.54
        bien = leido == args.desde + n // caras and abs(cm - LADO_CM) <= 0.05
        print(f"hoja {n + 1}: ID {leido}, lado {cm:.2f} cm, hoja {w_cm:.1f}x{h_cm:.1f} cm" + ("" if bien else "  <-- MAL"))
        mal += not bien
    print("TODO BIEN" if not mal else f"{mal} hojas con problemas")
    sys.exit(1 if mal else 0)


if __name__ == "__main__":
    main()

"""Abre la webcam (o un vídeo) y dibuja el ID de cada marcador ArUco DICT_5X5_50 que lee.
No guarda imágenes ni vídeo.

    python app/tarjetas/probar.py                 # webcam 0
    python app/tarjetas/probar.py --camara 1      # otra cámara
    python app/tarjetas/probar.py --video clip.mp4
Salir con Esc o q.
"""
import argparse
import sys

import cv2

VERDE = (0, 200, 0)


def abrir(args):
    if args.video:
        return cv2.VideoCapture(args.video)
    cap = cv2.VideoCapture(args.camara, cv2.CAP_DSHOW) if sys.platform == "win32" else cv2.VideoCapture(args.camara)
    if not cap.isOpened():
        cap = cv2.VideoCapture(args.camara)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.ancho)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.ancho * 9 // 16)
    return cap


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--camara", type=int, default=0)
    p.add_argument("--video", help="ruta de un vídeo en lugar de la webcam")
    p.add_argument("--ancho", type=int, default=1280, help="ancho pedido a la webcam")
    p.add_argument("--sin-ventana", action="store_true", help="solo imprime los IDs por consola")
    p.add_argument("--max-fotogramas", type=int, default=0, help="parar tras N fotogramas (0 = sin límite)")
    args = p.parse_args()

    cap = abrir(args)
    if not cap.isOpened():
        sys.exit("No se puede abrir la cámara o el vídeo.")

    aruco = cv2.aruco
    par = aruco.DetectorParameters()
    par.minMarkerPerimeterRate = 0.01
    det = aruco.ArucoDetector(aruco.getPredefinedDictionary(aruco.DICT_5X5_50), par)

    vistos = set()
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        n += 1
        gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        esquinas, ids, _ = det.detectMarkers(gris)
        actuales = set()
        if ids is not None:
            for c, i in zip(esquinas, ids.flatten()):
                i = int(i)
                actuales.add(i)
                pts = c.reshape(4, 2)
                cv2.polylines(frame, [pts.astype(int)], True, VERDE, 3)
                cx, cy = pts.mean(axis=0).astype(int)
                cv2.putText(frame, str(i), (cx - 30, cy + 20), cv2.FONT_HERSHEY_SIMPLEX, 2.5, (0, 0, 0), 8)
                cv2.putText(frame, str(i), (cx - 30, cy + 20), cv2.FONT_HERSHEY_SIMPLEX, 2.5, VERDE, 4)
        if actuales != vistos:
            print("IDs:", sorted(actuales) if actuales else "ninguno", flush=True)
            vistos = actuales
        if not args.sin_ventana:
            cv2.imshow("Tarjetas (Esc para salir)", frame)
            k = cv2.waitKey(1) & 0xFF
            if k in (27, ord("q")):
                break
        if args.max_fotogramas and n >= args.max_fotogramas:
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

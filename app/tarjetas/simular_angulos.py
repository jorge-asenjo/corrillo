"""¿Hasta qué distancia y con qué ángulo se lee la tarjeta? Simulación con cámara de pinhole.

Renderiza la hoja 1 del PDF, la coloca en 3D (colgada del pecho, vertical), la mira una cámara
inclinada, y la proyecta en un fotograma con desenfoque, ruido y compresión JPEG (como un vídeo por wifi).
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")

import cv2
import fitz
import numpy as np

pdf = sys.argv[1] if len(sys.argv) > 1 else "app/tarjetas/tarjetas.pdf"
pag = fitz.open(pdf)[0]
DPI = 200
pix = pag.get_pixmap(dpi=DPI, colorspace=fitz.csGRAY)
hoja = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width).copy()
mm_por_px = 25.4 / DPI
alto_px, ancho_px = hoja.shape
# hoja centrada en el origen, en metros
W, H = ancho_px * mm_por_px / 1000, alto_px * mm_por_px / 1000

camaras = {
    # nombre: (ancho, alto, campo horizontal en grados)
    "Imou 2K (2304x1296, ~91°)": (2304, 1296, 91),
    "Imou secundaria (640x360, ~91°)": (640, 360, 91),
    "iPhone 1080p lente 1x (~70°)": (1920, 1080, 70),
    "iPhone 4K lente 0,5x (~106°)": (3840, 2160, 106),
}

det_por_defecto = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_50),
                                          cv2.aruco.DetectorParameters())
par = cv2.aruco.DetectorParameters()
par.minMarkerPerimeterRate = 0.01
det_fino = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_5X5_50), par)
rng = np.random.default_rng(0)


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def lee(cam, dist, inclin, giro, det):
    w, h, fov = cam
    f = (w / 2) / np.tan(np.radians(fov / 2))
    K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
    # esquinas de la hoja en su plano (x a la derecha, y hacia abajo), z = 0
    P = np.array([[-W / 2, -H / 2, 0], [W / 2, -H / 2, 0], [W / 2, H / 2, 0], [-W / 2, H / 2, 0]])
    R = rot_y(np.radians(giro)) @ rot_x(np.radians(inclin))
    Pc = (R @ P.T).T + np.array([0, 0, dist])
    p = (K @ Pc.T).T
    p = p[:, :2] / p[:, 2:3]
    src = np.float32([[0, 0], [ancho_px, 0], [ancho_px, alto_px], [0, alto_px]])
    M = cv2.getPerspectiveTransform(src, np.float32(p))
    fondo = np.full((h, w), 110, np.uint8)
    img = cv2.warpPerspective(hoja, M, (w, h), dst=fondo, borderMode=cv2.BORDER_TRANSPARENT, flags=cv2.INTER_AREA)
    img = cv2.GaussianBlur(img, (0, 0), 0.9)
    img = np.clip(img.astype(np.int16) + rng.normal(0, 6, img.shape), 0, 255).astype(np.uint8)
    _, jpg = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
    img = cv2.imdecode(jpg, cv2.IMREAD_GRAYSCALE)
    _, ids, _ = det.detectMarkers(img)
    lado_px = f * 0.12 / dist
    return ids is not None and 1 in ids.flatten(), lado_px


distancias = [1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 8, 10, 12]
print("Distancia máxima de lectura (m). Inclinación = cuánto mira la cámara de arriba abajo a la tarjeta;"
      " giro = cuánto está la persona de lado.")
for nombre, cam in camaras.items():
    print(f"\n{nombre}")
    print("  incl. / giro |  0°   30°   50°")
    for inclin in (0, 20, 35, 50, 65):
        fila = []
        for giro in (0, 30, 50):
            maxd = 0
            for d in distancias:
                ok, _ = lee(cam, d, inclin, giro, det_fino)
                if ok:
                    maxd = d
            fila.append(f"{maxd:>5}")
        print(f"  {inclin:>3}°         |" + " ".join(fila))
    _, lado = lee(cam, 3, 0, 0, det_fino)
    ok_def, _ = lee(cam, 6, 0, 0, det_por_defecto)
    print(f"  (de frente a 3 m, el marcador mide {lado:.0f} px; a 6 m con los ajustes por defecto: {'lee' if ok_def else 'no lee'})")

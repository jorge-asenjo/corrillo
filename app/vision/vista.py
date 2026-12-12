"""Lo que ve la visión, para comprobarla: la imagen con el plano encima, las cajas y las pistas.

Solo en memoria. Se ve en una ventana (--ventana) o en http://localhost:8001/ (--web), que manda
JPEG codificados en memoria al navegador. No se escribe ninguna imagen en el disco.
"""
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

COL_PLANO = (90, 200, 90)
COL_PILAR = (60, 160, 255)


def _linea3d(img, cam, a, b, col, grosor=2, pasos=24):
    P = np.linspace(a, b, pasos)
    uv = cam.proyectar(P)
    ok = ~np.isnan(uv).any(1)
    for i in range(pasos - 1):
        if ok[i] and ok[i + 1]:
            p, q = uv[i], uv[i + 1]
            if max(abs(p).max(), abs(q).max()) < 1e5:
                cv2.line(img, tuple(int(v) for v in p), tuple(int(v) for v in q), col, grosor, cv2.LINE_AA)


def plano(img, cam, casa):
    """El suelo cada metro, las paredes y los pilares del plano, vistos desde la cámara."""
    for x in range(0, 12):
        _linea3d(img, cam, [x, 0, 0], [x, 7.4, 0], COL_PLANO, 1)
    for y in range(0, 8):
        _linea3d(img, cam, [0, y, 0], [11.5, y, 0], COL_PLANO, 1)
    for m in casa["muros"][:6]:
        a, b = m["de"] + [0], m["a"] + [0]
        _linea3d(img, cam, a, b, (255, 255, 255), 2)
    for p in [p for p in casa["pilares"] if p.get("medido")]:
        w, d = p.get("w", 0.45) / 2, p.get("d", 0.45) / 2
        esq = [(p["x"] - w, p["y"] - d), (p["x"] + w, p["y"] - d), (p["x"] + w, p["y"] + d), (p["x"] - w, p["y"] + d)]
        for i in range(4):
            (x0, y0), (x1, y1) = esq[i], esq[(i + 1) % 4]
            _linea3d(img, cam, [x0, y0, 0], [x1, y1, 0], COL_PILAR, 2, 4)
            _linea3d(img, cam, [x0, y0, 0], [x0, y0, 2.6], COL_PILAR, 2, 4)
    for x in range(0, 12, 2):
        for y in range(0, 8, 2):
            uv = cam.proyectar([x, y, 0])[0]
            if not np.isnan(uv).any() and 0 <= uv[0] < img.shape[1] and 0 <= uv[1] < img.shape[0]:
                cv2.putText(img, f"{x},{y}", (int(uv[0]) + 4, int(uv[1]) - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.9,
                            COL_PLANO, 2, cv2.LINE_AA)


COLORES = {"rojo": (0, 0, 255), "azul": (255, 80, 0), "amarillo": (0, 255, 255), "verde": (0, 220, 0),
           "rosa": (255, 0, 255), "blanco": (255, 255, 255), "cian": (255, 255, 0)}


def marcas(img, ruta):
    """Puntos numerados (en píxeles de la imagen) para decir a alguien dónde ponerse."""
    import json
    try:
        mk = json.loads(open(ruta, encoding="utf-8").read())
    except Exception:  # noqa: BLE001
        return
    for m in mk.get("puntos", []):
        c = COLORES[m["color"]]
        u, v = int(m["u"]), int(m["v"])
        cv2.circle(img, (u, v), 26, (0, 0, 0), -1)
        cv2.circle(img, (u, v), 21, c, -1)
        cv2.putText(img, m.get("txt", ""), (u + 30, v - 14), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0, 0, 0), 10)
        cv2.putText(img, m.get("txt", ""), (u + 30, v - 14), cv2.FONT_HERSHEY_SIMPLEX, 2.0, c, 4)


def color(k):
    h = (k * 47) % 180
    c = cv2.cvtColor(np.uint8([[[h, 220, 255]]]), cv2.COLOR_HSV2BGR)[0, 0]
    return tuple(int(v) for v in c)


class Escaparate:
    """Servidor MJPEG en localhost: guarda en memoria solo el último JPEG."""

    def __init__(self, puerto=8001):
        self.jpeg = None
        self.lock = threading.Lock()
        yo = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path.startswith("/uno"):
                    with yo.lock:
                        j = yo.jpeg or b""
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(j)
                elif self.path.startswith("/img"):
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
                    self.end_headers()
                    try:
                        while True:
                            with yo.lock:
                                j = yo.jpeg
                            if j is not None:
                                self.wfile.write(b"--f\r\nContent-Type: image/jpeg\r\n\r\n" + j + b"\r\n")
                            time.sleep(0.1)
                    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                        return
                else:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(b"<body style='margin:0;background:#111'><img id=i src='/uno' style='width:100vw'>"
                                     b"<script>const i=document.getElementById('i');i.onload=i.onerror=()=>"
                                     b"setTimeout(()=>i.src='/uno?'+Date.now(),150)</script></body>")

        self.srv = ThreadingHTTPServer(("127.0.0.1", puerto), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        print(f"Vista de la visión: http://localhost:{puerto}/")

    def poner(self, img, ancho=1600):
        alto = int(ancho * img.shape[0] / img.shape[1])
        ok, j = cv2.imencode(".jpg", cv2.resize(img, (ancho, alto)), [cv2.IMWRITE_JPEG_QUALITY, 75])
        if ok:
            with self.lock:
                self.jpeg = j.tobytes()

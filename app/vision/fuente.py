"""La imagen de la Imou, siempre la última y sin guardar nada.

El código de la pegatina se lee de .env (IMOU_CODIGO=...) y no va al repo. Se decodifica con la
gráfica (HEVC a 2880×1620: 25 imágenes/s; sin ella, unas 9). Si el RTSP se corta, vuelve a abrirlo.
"""
import os
import threading
import time
from urllib.parse import quote

os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
import cv2  # noqa: E402

from .geometria import RAIZ  # noqa: E402

IP = "192.168.68.65"


def codigo():
    env = RAIZ / ".env"
    if env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("IMOU_CODIGO="):
                return linea.split("=", 1)[1].strip().strip('"')
    return os.environ.get("IMOU_CODIGO")


def url(ip=IP, sub=0):
    cod = codigo()
    if not cod:
        raise SystemExit("Falta IMOU_CODIGO=... en el .env de la raíz.")
    return f"rtsp://admin:{quote(cod, safe='')}@{ip}:554/cam/realmonitor?channel=1&subtype={sub}"


class Lector(threading.Thread):
    """Lee en segundo plano y se queda solo con la última imagen (sin retraso acumulado)."""

    def __init__(self, fuente: str):
        super().__init__(daemon=True)
        self.fuente = fuente
        self.img, self.t, self.n = None, 0.0, 0
        self.vivo = True
        self.cap = None

    def _abrir(self):
        es_rtsp = str(self.fuente).startswith("rtsp")
        params = [cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY] if es_rtsp else []
        self.cap = cv2.VideoCapture(self.fuente, cv2.CAP_FFMPEG, params)
        return self.cap.isOpened()

    def run(self):
        while self.vivo:
            if not self._abrir():
                print("No abre la cámara; reintento en 2 s")
                time.sleep(2)
                continue
            fallos = 0
            while self.vivo:
                ok, img = self.cap.read()
                if not ok:
                    fallos += 1
                    if fallos > 25:
                        print("La cámara se ha cortado; vuelvo a abrirla")
                        break
                    time.sleep(0.02)
                    continue
                fallos = 0
                self.img, self.t, self.n = img, time.time(), self.n + 1
            self.cap.release()

    def esperar(self, n_previo: int, tope=2.0):
        """La siguiente imagen nueva (o None si no llega)."""
        t0 = time.time()
        while self.n == n_previo and time.time() - t0 < tope:
            time.sleep(0.003)
        return (self.img, self.t, self.n) if self.n != n_previo else (None, 0.0, n_previo)

    def parar(self):
        self.vivo = False

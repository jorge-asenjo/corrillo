"""La imagen de la Imou, siempre la última y sin guardar nada.

El código de la pegatina se lee de .env (IMOU_CODIGO=...) y no va al repo. Se decodifica con la
gráfica (HEVC a 2880×1620: 25 imágenes/s; sin ella, unas 9).

La cámara se lee en un **proceso aparte**. En un hilo no vale: mientras YOLO trabaja, el hilo apenas
corre, los fotogramas se amontonan en el RTSP y el retraso crece sin parar (medido: 50 s al rato).
El proceso lee todo lo que llega y deja solo la última imagen en memoria compartida. Si el RTSP se
corta, vuelve a abrirlo.
"""
import multiprocessing as mp
import os
import time
from multiprocessing import shared_memory
from urllib.parse import quote

import numpy as np

from .geometria import RAIZ

IP = "192.168.68.65"
MAX = 3840 * 2160 * 3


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


def _leer(fuente, nombre, forma, n, t, cerrojo, vivo):
    os.environ.setdefault("OPENCV_FFMPEG_CAPTURE_OPTIONS", "rtsp_transport;tcp")
    import cv2
    shm = shared_memory.SharedMemory(name=nombre)
    es_rtsp = str(fuente).startswith("rtsp")
    params = [cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY] if es_rtsp else []
    while vivo.value:
        cap = cv2.VideoCapture(fuente, cv2.CAP_FFMPEG, params)
        if not cap.isOpened():
            print("No abre la cámara; reintento en 2 s", flush=True)
            time.sleep(2)
            continue
        fallos = 0
        while vivo.value:
            ok, img = cap.read()
            if not ok:
                fallos += 1
                if fallos > 25:
                    print("La cámara se ha cortado; vuelvo a abrirla", flush=True)
                    break
                time.sleep(0.02)
                continue
            fallos = 0
            if not es_rtsp:
                time.sleep(1 / 25)              # un vídeo de prueba, a su ritmo
            h, w = img.shape[:2]
            with cerrojo:
                forma[0], forma[1] = h, w
                np.ndarray((h, w, 3), np.uint8, shm.buf)[:] = img
                n.value += 1
                t.value = time.time()
        cap.release()
    shm.close()


class Lector:
    """Misma forma de uso que antes: start(), esperar(n) -> (img, t, n), parar()."""

    def __init__(self, fuente: str):
        self.fuente = fuente
        self.shm = shared_memory.SharedMemory(create=True, size=MAX)
        self.forma = mp.Array("i", 2)
        self.n = mp.Value("q", 0, lock=False)
        self.t = mp.Value("d", 0.0, lock=False)
        self.cerrojo = mp.Lock()
        self.vivo = mp.Value("b", 1, lock=False)
        self.proc = None

    def start(self):
        self.proc = mp.Process(target=_leer, daemon=True, args=(
            self.fuente, self.shm.name, self.forma, self.n, self.t, self.cerrojo, self.vivo))
        self.proc.start()

    def esperar(self, n_previo: int, tope=2.0):
        """La imagen más nueva si es distinta de la n_previo (o None si no llega ninguna)."""
        t0 = time.time()
        while self.n.value == n_previo and time.time() - t0 < tope:
            time.sleep(0.003)
        if self.n.value == n_previo:
            return None, 0.0, n_previo
        with self.cerrojo:
            h, w = self.forma[0], self.forma[1]
            img = np.ndarray((h, w, 3), np.uint8, self.shm.buf).copy()
            return img, self.t.value, self.n.value

    def parar(self):
        self.vivo.value = 0
        if self.proc:
            self.proc.join(timeout=3)
        self.shm.close()
        self.shm.unlink()

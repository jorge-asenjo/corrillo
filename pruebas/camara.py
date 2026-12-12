"""La Imou en el portátil, lo más rápido posible: encontrarla en la red, ver la imagen y apuntarla.

Uso, desde la carpeta del hackathon:
  .venv\\Scripts\\python.exe pruebas\\camara.py base        # antes de enchufarla: apunta lo que ya hay en la red
  .venv\\Scripts\\python.exe pruebas\\camara.py buscar      # después: enseña lo nuevo con RTSP abierto
  .venv\\Scripts\\python.exe pruebas\\camara.py ver [IP]    # imagen en directo, con la guía para apuntarla

- El código de seguridad (pegatina de la cámara) se lee de .env (IMOU_CODIGO=...). No va al repo.
- La Cruiser SE+ acepta ONVIF pero no se mueve con él: se apunta desde la app Imou Life.
- Teclas en «ver» (por si otra cámara sí se mueve): flechas o WASD,
  F quita o pone la guía, G guarda la posición como «inicio» (preset 1), H vuelve a ella, Q sale. No se guarda vídeo.
"""
import json
import os
import socket
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
import cv2  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
BASE = Path(tempfile.gettempdir()) / "corrillo_red_base.json"


def codigo():
    env = RAIZ / ".env"
    if env.exists():
        for linea in env.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("IMOU_CODIGO="):
                return linea.split("=", 1)[1].strip().strip('"')
    return os.environ.get("IMOU_CODIGO")


def mi_red():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    s.close()
    return ip, ip.rsplit(".", 1)[0]


def abierto(ip, puerto, t=0.5):
    with socket.socket() as s:
        s.settimeout(t)
        return s.connect_ex((ip, puerto)) == 0


def escanear():
    yo, red = mi_red()
    ips = [f"{red}.{i}" for i in range(1, 255) if f"{red}.{i}" != yo]
    with ThreadPoolExecutor(128) as ex:
        con554 = [ip for ip, ok in zip(ips, ex.map(lambda i: abierto(i, 554), ips)) if ok]
    return yo, con554


def url(ip, cod, sub=0):
    return f"rtsp://admin:{quote(cod, safe='')}@{ip}:554/cam/realmonitor?channel=1&subtype={sub}"


def buscar(guardar_base=False):
    yo, con554 = escanear()
    print(f"Portátil: {yo}. Con RTSP (puerto 554): {con554 or 'ninguno'}")
    if guardar_base:
        BASE.write_text(json.dumps(con554))
        print("Línea base guardada. Enchufa la cámara y luego: camara.py buscar")
        return []
    viejos = set(json.loads(BASE.read_text())) if BASE.exists() else set()
    nuevos = [ip for ip in con554 if ip not in viejos]
    print(f"Nuevos desde la línea base: {nuevos or 'ninguno'}")
    return nuevos or con554


class Lector(threading.Thread):
    """Lee el RTSP en segundo plano y se queda solo con la última imagen (sin retraso acumulado)."""

    def __init__(self, fuente):
        super().__init__(daemon=True)
        self.cap = cv2.VideoCapture(fuente, cv2.CAP_FFMPEG)
        self.img, self.n, self.vivo = None, 0, self.cap.isOpened()

    def run(self):
        while self.vivo:
            ok, img = self.cap.read()
            if not ok:
                self.vivo = False
                break
            self.img, self.n = img, self.n + 1


class Mando:
    """Mover la cámara por ONVIF. Si no responde, la imagen sigue y se apunta desde la app."""

    def __init__(self, ip, cod):
        self.ptz = None
        try:
            from onvif import ONVIFCamera
            for puerto in (80, 8080, 8000):
                if not abierto(ip, puerto):
                    continue
                try:
                    cam = ONVIFCamera(ip, puerto, "admin", cod)
                    self.token = cam.create_media_service().GetProfiles()[0].token
                    self.ptz = cam.create_ptz_service()
                    print(f"ONVIF responde en el puerto {puerto}: la cámara se mueve con las flechas.")
                    return
                except Exception as e:  # noqa: BLE001
                    print(f"ONVIF en {puerto}: {type(e).__name__}: {e}")
        except ImportError:
            pass
        print("Sin ONVIF: apuntadla desde la app (o activad ONVIF en Imou Life y volved a abrir).")

    def mover(self, vx, vy, dur=0.25):
        if not self.ptz:
            return
        try:
            self.ptz.ContinuousMove({"ProfileToken": self.token, "Velocity": {"PanTilt": {"x": vx, "y": vy}}})
            time.sleep(dur)
            self.ptz.Stop({"ProfileToken": self.token})
        except Exception as e:  # noqa: BLE001
            print("Mover:", e)

    def preset(self, guardar):
        if not self.ptz:
            return
        try:
            if guardar:
                self.ptz.SetPreset({"ProfileToken": self.token, "PresetName": "inicio", "PresetToken": "1"})
                print("Posición guardada como «inicio».")
            else:
                self.ptz.GotoPreset({"ProfileToken": self.token, "PresetToken": "1"})
        except Exception as e:  # noqa: BLE001
            print("Preset:", e)


def guia(img):
    """Dónde tiene que caer cada cosa con la cámara en la esquina del punto rojo (rumbo 160, picado 30)."""
    h, w = img.shape[:2]
    col = (0, 255, 255)
    cv2.drawMarker(img, (w // 2, h // 2), col, cv2.MARKER_CROSS, 60, 3)
    cv2.putText(img, "centro: esquina ventanas negras / tele", (w // 2 + 40, h // 2 - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, col, 3)
    cv2.putText(img, "arriba: cabezas contra la pared del fondo", (40, 60), cv2.FONT_HERSHEY_SIMPLEX, 1.2, col, 3)
    cv2.putText(img, "abajo: suelo a ~2,5 m de la camara", (40, h - 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, col, 3)


def ver(ip):
    cod = codigo()
    if not cod:
        sys.exit("Falta el código: añade IMOU_CODIGO=... en el .env de la raíz.")
    lector = Lector(url(ip, cod))
    if not lector.vivo:
        sys.exit("No abre el RTSP. Por orden: misma red, IP, código, y en Imou Life activar RTSP/ONVIF si existe.")
    lector.start()
    mando = Mando(ip, cod)
    t0, guia_on = time.time(), True
    flechas = {2424832: (-0.5, 0), 2555904: (0.5, 0), 2490368: (0, 0.5), 2621440: (0, -0.5),
               ord("a"): (-0.5, 0), ord("d"): (0.5, 0), ord("w"): (0, 0.5), ord("s"): (0, -0.5)}
    while lector.vivo:
        if lector.img is None:
            time.sleep(0.05)
            continue
        img = lector.img.copy()
        if lector.n // 300 != getattr(lector, "ultimo_aviso", 0):
            lector.ultimo_aviso = lector.n // 300
            print(f"{img.shape[1]}x{img.shape[0]}, {lector.n / (time.time() - t0):.1f} imágenes/s")
        if guia_on:
            guia(img)
        alto = int(1280 * img.shape[0] / img.shape[1])
        cv2.imshow("Imou (Q sale, flechas mueven, G guarda, H vuelve, F guia)", cv2.resize(img, (1280, alto)))
        k = cv2.waitKeyEx(1)
        if k in (ord("q"), ord("Q"), 27):
            break
        if k in flechas:
            mando.mover(*flechas[k])
        elif k in (ord("g"), ord("G")):
            mando.preset(True)
        elif k in (ord("h"), ord("H")):
            mando.preset(False)
        elif k in (ord("f"), ord("F")):
            guia_on = not guia_on
    lector.vivo = False
    cv2.destroyAllWindows()


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else "ver"
    if orden == "base":
        buscar(guardar_base=True)
    elif orden == "buscar":
        buscar()
    elif orden == "ver":
        ip = sys.argv[2] if len(sys.argv) > 2 else None
        if not ip:
            cand = buscar()
            if len(cand) != 1:
                sys.exit("No sé cuál es: pásame la IP (camara.py ver <IP>).")
            ip = cand[0]
        ver(ip)
    else:
        sys.exit(__doc__)

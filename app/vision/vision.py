"""Carril A: de la Imou a puntos en metros sobre el plano de casa.json, por ws://localhost:8000/ws/fuente.

Uso, desde la raíz del repo (antes, el servidor: .venv\\Scripts\\python app\\web\\servidor.py --camara):
  .venv\\Scripts\\python -m app.vision.vision            # cámara -> servidor
  .venv\\Scripts\\python -m app.vision.vision --web      # además, lo que ve en http://localhost:8001/
  .venv\\Scripts\\python -m app.vision.vision --sin-ws   # sin servidor, solo para mirar

Cada persona se detecta entera (YOLO, clase persona) y se sitúa por los pies: el centro del borde de
abajo de la caja, llevado al suelo con el modelo de la cámara (calibracion.json). Si los pies quedan
fuera de la imagen o tapados, se sitúa por lo alto de la cabeza con la altura que se le ha medido a esa
pista. No se guarda vídeo ni fotogramas; nada sale del portátil salvo los puntos al servidor local.
"""
import argparse
import json
import sys
import time

import cv2
import numpy as np

from . import vista
from .fuente import IP, Lector, url
from .geometria import AQUI, CALIB, Camara, casa
from .seguidor import Seguidor

MODELO = AQUI.parent.parent / "pruebas" / "modelos" / "yolo11n.pt"
MODELO_OV = AQUI.parent.parent / "pruebas" / "modelos" / "yolo11n_openvino_model"
ALTURA_TIPO = 1.72          # lo alto de la caja de una persona de pie (pelo incluido) si aún no se le ha medido


def dentro(pol, x, y):
    return cv2.pointPolygonTest(pol, (float(x), float(y)), False) >= 0


class Situador:
    """De cajas en la imagen a candidatos en el suelo."""

    def __init__(self, cam: Camara, zona):
        self.cam = cam
        self.zona = np.array(zona, np.float32)

    def candidatos(self, cajas, confs, pistas, t):
        H, W = self.cam.H, self.cam.W
        dets = []
        for (x1, y1, x2, y2), c in zip(cajas, confs):
            u = (x1 + x2) / 2
            corte_abajo = y2 > H - 10
            corte_arriba = y1 < 6
            borde = x1 < 10 or x2 > W - 10 or corte_abajo
            pies = self.cam.a_plano([u, y2], 0.0)[0]
            opciones = []
            altura = None
            if not corte_abajo and not np.isnan(pies).any():
                altura = None if corte_arriba else float(self.cam.altura_en(pies, y1)[0])
                opciones.append(pies)
            if not corte_arriba:
                cerca = [p for p in pistas if np.hypot(*(p.prevista(t) - (pies if opciones else p.pos))) < 2.5]
                h = next((p.altura() for p in cerca if p.altura()), None) or ALTURA_TIPO
                cab = self.cam.a_plano([u, y1], h)[0]
                if not np.isnan(cab).any():
                    # Con los pies a la vista, la cabeza solo cuenta si la caja es corta para lo que mide
                    # (pies tapados por un mueble u otra persona); sentado también es corta: decide la pista.
                    if not opciones or (altura is not None and altura < h - 0.3):
                        opciones.append(cab)
            if not opciones:
                continue
            pos = opciones[0]
            if len(opciones) == 2 and len(dets_previas := [p.prevista(t) for p in pistas]):
                # Los pies mandan. La cabeza, solo si encaja con una pista y los pies no encajan con ninguna.
                d_pies = min(np.hypot(*(opciones[0] - q)) for q in dets_previas)
                d_cab = min(np.hypot(*(opciones[1] - q)) for q in dets_previas)
                if d_cab < 0.6 and d_pies > 1.0:
                    pos, altura = opciones[1], None
            if altura is not None and not (0.9 < altura < 2.25):
                altura_ok = None
            else:
                altura_ok = altura
            if altura is not None and altura < 0.7:
                continue                              # no es una persona entera (un reflejo, un abrigo)
            if not dentro(self.zona, *pos):
                continue
            dets.append({"pos": np.asarray(pos, float), "conf": float(c), "borde": borde,
                         "altura": altura_ok if (altura_ok and altura_ok > 1.45) else None, "caja": (x1, y1, x2, y2)})
        # Dos cajas para la misma persona (la lámpara la parte): queda la más segura.
        dets.sort(key=lambda d: -d["conf"])
        finales = []
        for d in dets:
            if all(np.hypot(*(d["pos"] - f["pos"])) > 0.35 for f in finales):
                finales.append(d)
        return finales


class Detector:
    """YOLO (clase persona). En la gráfica Intel con OpenVINO si está exportado (unos 50 ms); si no, en la CPU."""

    def __init__(self, imgsz=960, conf=0.2, cpu=False):
        from ultralytics import YOLO
        self.imgsz, self.conf, self.dev = imgsz, conf, None
        if MODELO_OV.exists() and not cpu:
            try:
                import openvino  # noqa: F401
                self.modelo, self.dev = YOLO(str(MODELO_OV), task="detect"), "intel:gpu"
            except ImportError:
                pass
        if self.dev is None:
            self.modelo = YOLO(str(MODELO))
        print("Detector:", self.dev or "torch en la CPU")

    def __call__(self, img):
        # Se reduce antes (mucho más barato que dejárselo a YOLO con 2880 px) y se vuelve a la escala original.
        esc = 1280 / img.shape[1]
        peq = cv2.resize(img, (1280, int(img.shape[0] * esc)), interpolation=cv2.INTER_AREA)
        kw = {"device": self.dev} if self.dev else {}
        r = self.modelo.predict(peq, imgsz=self.imgsz, classes=[0], conf=self.conf, verbose=False, **kw)[0]
        return r.boxes.xyxy.cpu().numpy() / esc, r.boxes.conf.cpu().numpy()


def zona_por_defecto():
    if CALIB.exists():
        z = json.loads(CALIB.read_text(encoding="utf-8")).get("zona")
        if z:
            return z
    return [[0.3, 0.2], [11.4, 0.2], [11.4, 6.8], [0.3, 6.8]]      # sin las mesas de trabajo del fondo


class Envio:
    """WebSocket al servidor; si no está, lo reintenta sin parar la visión."""

    def __init__(self, direccion):
        self.dir, self.ws, self.proximo = direccion, None, 0.0

    def mandar(self, msg):
        if self.ws is None and time.time() >= self.proximo:
            try:
                from websockets.sync.client import connect
                self.ws = connect(self.dir, open_timeout=3)
                print("Conectado a", self.dir)
            except Exception as e:  # noqa: BLE001
                print("Sin servidor en", self.dir, f"({type(e).__name__}); reintento en 3 s")
                self.proximo = time.time() + 3
        if self.ws is not None:
            try:
                self.ws.send(json.dumps(msg, separators=(",", ":")))
            except Exception:  # noqa: BLE001
                self.ws = None
                self.proximo = time.time() + 1


def dibujar(img, cam, plano_casa, dets, salen, fps, zona=None):
    vista.plano(img, cam, plano_casa)
    if zona is not None:                           # lo que vigila la cámara, en amarillo
        for i in range(len(zona)):
            a, b = zona[i], zona[(i + 1) % len(zona)]
            vista._linea3d(img, cam, [a[0], a[1], 0], [b[0], b[1], 0], (0, 220, 255), 3)
    for d in dets:
        x1, y1, x2, y2 = map(int, d["caja"])
        cv2.rectangle(img, (x1, y1), (x2, y2), (200, 200, 200), 2)
        cv2.putText(img, f"{d['conf']:.2f}", (x1, y2 + 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 200, 200), 2)
    for p in salen:
        uv = cam.proyectar([p.pos[0], p.pos[1], 0])[0]
        if np.isnan(uv).any():
            continue
        col = vista.color(p.k)
        u, v = int(uv[0]), int(uv[1])
        cv2.circle(img, (u, v), 16, col, -1 if p.t >= time.time() - 0.3 else 3)
        h = p.altura()
        txt = f"{p.k} ({p.pos[0]:.1f},{p.pos[1]:.1f})" + (f" {h:.2f}m" if h else "")
        cv2.putText(img, txt, (u + 20, v + 10), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 6)
        cv2.putText(img, txt, (u + 20, v + 10), cv2.FONT_HERSHEY_SIMPLEX, 1.1, col, 2)
    cv2.putText(img, f"{fps:.1f} /s", (30, img.shape[0] - 30), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (0, 255, 255), 3)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default=IP)
    ap.add_argument("--fuente", help="otra fuente (un vídeo de prueba) en vez de la cámara")
    ap.add_argument("--servidor", default="ws://127.0.0.1:8000/ws/fuente")
    ap.add_argument("--sin-ws", action="store_true")
    ap.add_argument("--web", action="store_true", help="enseñar lo que ve en http://localhost:8001/")
    ap.add_argument("--ventana", action="store_true", help="enseñarlo en una ventana")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.2)
    ap.add_argument("--marcas", help="JSON con puntos numerados que pintar en la vista")
    ap.add_argument("--cpu", action="store_true", help="detectar en la CPU aunque haya OpenVINO")
    ap.add_argument("--registro", action="store_true", help="escribir las pistas cada segundo (solo números)")
    a = ap.parse_args()

    detector = Detector(a.imgsz, a.conf, a.cpu)
    lector = Lector(a.fuente or url(a.ip))
    lector.start()
    img, _, n = lector.esperar(0, tope=15)
    if img is None:
        raise SystemExit("No llega imagen de la cámara.")
    cam = Camara.cargar(img.shape[1], img.shape[0])
    print("Cámara:", {k: round(v, 3) for k, v in cam.p.items()}, "calibrada" if CALIB.exists() else "SIN CALIBRAR (casa.json)")
    situador = Situador(cam, zona_por_defecto())
    seguidor = Seguidor()
    envio = None if a.sin_ws else Envio(a.servidor)
    escaparate = vista.Escaparate() if a.web else None
    plano_casa = casa()
    fps, t_ant, t_vista, t_reg, n_reg = 0.0, time.time(), 0.0, 0.0, n

    while True:
        img, t, n = lector.esperar(n)
        if img is None:
            continue
        cajas, confs = detector(img)
        dets = situador.candidatos(cajas, confs, seguidor.pistas, t)
        salen = seguidor.paso(dets, t)
        puntos = [{"pista": p.k, "x": round(float(p.pos[0]), 2), "y": round(float(p.pos[1]), 2)} for p in salen]
        if envio:
            envio.mandar({"t": round(t, 2), "fuente": "camara", "puntos": puntos})
        ahora = time.time()
        if a.registro and ahora - t_reg > 1.0:
            lect = (n - n_reg) / (ahora - t_reg) if t_reg else 0.0
            t_reg, n_reg = ahora, n
            print(time.strftime("%H:%M:%S"), f"cámara {lect:.0f}/s, detección {fps:.1f}/s, retraso {ahora - t:.2f} s",
                  " ".join(f"#{p['pista']}({p['x']:.2f},{p['y']:.2f})" for p in puntos), flush=True)
        fps = 0.9 * fps + 0.1 / max(ahora - t_ant, 1e-3)
        t_ant = ahora
        if (escaparate or a.ventana) and ahora - t_vista > 0.2:
            t_vista = ahora
            ver = img.copy()
            dibujar(ver, cam, plano_casa, dets, salen, fps, situador.zona)
            if a.marcas:
                vista.marcas(ver, a.marcas)
            if escaparate:
                escaparate.poner(ver)
            if a.ventana:
                cv2.imshow("vision (Q sale)", cv2.resize(ver, (1440, int(1440 * ver.shape[0] / ver.shape[1]))))
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
    lector.parar()


if __name__ == "__main__":
    main()

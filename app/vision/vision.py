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
import time

import cv2
import numpy as np

from . import vista
from .fuente import IP, Lector, url
from .geometria import AQUI, CALIB, Camara, casa
from .seguidor import Seguidor

MODELO = AQUI.parent.parent / "pruebas" / "modelos" / "yolo11n.pt"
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
            if len(opciones) == 2 and pistas:
                prev = [p.prevista(t) for p in pistas]
                dmin = [min(np.hypot(*(o - q)) for q in prev) for o in opciones]
                pos = opciones[int(np.argmin(dmin))]
                if pos is opciones[1]:
                    altura = None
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


def zona_por_defecto():
    if CALIB.exists():
        z = json.loads(CALIB.read_text(encoding="utf-8")).get("zona")
        if z:
            return z
    return [[0.3, 0.2], [11.4, 0.2], [11.4, 7.3], [0.3, 7.3]]


class Envio:
    """WebSocket al servidor; si no está, lo reintenta sin parar la visión."""

    def __init__(self, direccion):
        self.dir, self.ws, self.proximo = direccion, None, 0.0

    def mandar(self, msg):
        if self.ws is None and time.time() >= self.proximo:
            try:
                from websockets.sync.client import connect
                self.ws = connect(self.dir, open_timeout=1)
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


def dibujar(img, cam, plano_casa, dets, salen, fps):
    vista.plano(img, cam, plano_casa)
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", default=IP)
    ap.add_argument("--fuente", help="otra fuente (un vídeo de prueba) en vez de la cámara")
    ap.add_argument("--servidor", default="ws://localhost:8000/ws/fuente")
    ap.add_argument("--sin-ws", action="store_true")
    ap.add_argument("--web", action="store_true", help="enseñar lo que ve en http://localhost:8001/")
    ap.add_argument("--ventana", action="store_true", help="enseñarlo en una ventana")
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--conf", type=float, default=0.2)
    a = ap.parse_args()

    from ultralytics import YOLO
    modelo = YOLO(str(MODELO))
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
    fps, t_ant, t_vista = 0.0, time.time(), 0.0

    while True:
        img, t, n = lector.esperar(n)
        if img is None:
            continue
        r = modelo.predict(img, imgsz=a.imgsz, classes=[0], conf=a.conf, verbose=False)[0]
        cajas = r.boxes.xyxy.cpu().numpy()
        confs = r.boxes.conf.cpu().numpy()
        dets = situador.candidatos(cajas, confs, seguidor.pistas, t)
        salen = seguidor.paso(dets, t)
        puntos = [{"pista": p.k, "x": round(float(p.pos[0]), 2), "y": round(float(p.pos[1]), 2)} for p in salen]
        if envio:
            envio.mandar({"t": round(t, 2), "fuente": "camara", "puntos": puntos})
        ahora = time.time()
        fps = 0.9 * fps + 0.1 / max(ahora - t_ant, 1e-3)
        t_ant = ahora
        if (escaparate or a.ventana) and ahora - t_vista > 0.2:
            t_vista = ahora
            ver = img.copy()
            dibujar(ver, cam, plano_casa, dets, salen, fps)
            if escaparate:
                escaparate.poner(ver)
            if a.ventana:
                cv2.imshow("vision (Q sale)", cv2.resize(ver, (1440, int(1440 * ver.shape[0] / ver.shape[1]))))
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break
    lector.parar()


if __name__ == "__main__":
    main()

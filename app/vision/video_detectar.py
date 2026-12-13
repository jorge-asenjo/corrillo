"""Detección en diferido sobre las grabaciones de la Imou: personas y su postura, fotograma a fotograma.

    python -m app.vision.video_detectar ~/Downloads/corrillo ~/corrillo-video/det
    python -m app.vision.video_detectar VIDEOS SALIDA --desde 19:46:30 --hasta 19:47:30

Para el montaje de la presentación, no para el directo (eso es vision.py). Como no hay prisa por
fotograma, va el modelo de postura más grande (YOLO11x-pose: caja, confianza y 17 articulaciones con
caderas, rodillas y tobillos) sobre todos los fotogramas, en la gráfica del Mac (mps):

- la imagen entera a 1280 px, para la gente de cerca (que llega a cortarse por abajo);
- la franja de arriba a resolución completa, en dos trozos solapados, para la gente del fondo.

En un PC sin Mac (gráfica Intel) va con OpenVINO: `--modelo` y `--modelo-trozos` son carpetas exportadas a
tamaño fijo (la imagen entera a 736×1280 y los trozos a 1024×1536), `--dispositivo intel:gpu` y `--paso 2` para
pasar uno de cada dos fotogramas.

Las detecciones de los trozos y de la imagen entera se juntan quitando las repetidas. Por cada trozo de
vídeo sale un .npz con la hora de cada fotograma (segundos desde la hora del nombre del archivo, que es la
de la cámara) y las detecciones. No se guarda ninguna imagen. Si ya existe la salida de un tramo, se salta.
"""
import argparse
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

MODELO = Path.home() / "corrillo-video" / "modelos" / "yolo11x-pose.pt"
# Franja de arriba a resolución completa (píxeles de 2880×1620): ahí está el fondo de la sala.
TROZOS = [(0, 0, 1536, 1024), (1344, 0, 2880, 1024)]


def hora_de(nombre: str) -> datetime:
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{2})-(\d{2})-(\d{2})", nombre)
    return datetime.strptime(f"{m[1]} {m[2]}:{m[3]}:{m[4]}", "%Y-%m-%d %H:%M:%S")


def iou(a, b):
    x1, y1 = np.maximum(a[:, None, 0], b[None, :, 0]), np.maximum(a[:, None, 1], b[None, :, 1])
    x2, y2 = np.minimum(a[:, None, 2], b[None, :, 2]), np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    aa = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    bb = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (aa[:, None] + bb[None, :] - inter + 1e-9), inter / (np.minimum(aa[:, None], bb[None, :]) + 1e-9)


def tamano_fijo(modelo):
    """El tamaño (alto, ancho) de un modelo exportado a OpenVINO, que no admite otro; None si es un .pt."""
    meta = Path(modelo) / "metadata.yaml"
    if not meta.exists():
        return None
    import yaml
    return tuple(yaml.safe_load(meta.read_text(encoding="utf-8"))["imgsz"])


class Detector:
    def __init__(self, modelo=MODELO, imgsz=1280, conf=0.12, trozos=True, dispositivo="mps", modelo_trozos=None):
        from ultralytics import YOLO
        self.m = YOLO(str(modelo), task="pose")
        self.mt = YOLO(str(modelo_trozos), task="pose") if modelo_trozos else self.m
        self.imgsz = tamano_fijo(modelo) or imgsz
        self.imgsz_t = tamano_fijo(modelo_trozos) if modelo_trozos else None
        self.conf, self.trozos, self.dev = conf, trozos, dispositivo

    def _pred(self, imgs, imgsz, m=None):
        extra = {"half": True} if self.dev == "mps" else {}
        rs = (m or self.m).predict(imgs, imgsz=imgsz, conf=self.conf, classes=[0], device=self.dev,
                                   verbose=False, iou=0.6, max_det=120, **extra)
        out = []
        for r in rs:
            b = r.boxes.xyxy.cpu().numpy().astype(np.float32)
            c = r.boxes.conf.cpu().numpy().astype(np.float32)
            k = r.keypoints.data.cpu().numpy().astype(np.float32) if r.keypoints is not None else np.zeros((0, 17, 3), np.float32)
            out.append((b, c, k))
        return out

    def __call__(self, img):
        H, W = img.shape[:2]
        b, c, k = self._pred([img], self.imgsz)[0]
        origen = np.zeros(len(b), np.int8)                     # 0: imagen entera; 1, 2: trozos
        if self.trozos:
            crops = [img[y0:y1, x0:x1] for x0, y0, x1, y1 in TROZOS]
            res = self._pred(crops, self.imgsz_t or max(x1 - x0 for x0, _, x1, _ in TROZOS), self.mt)
            bs, cs, ks, os_ = [b], [c], [k], [origen]
            for i, ((x0, y0, x1, y1), (bt, ct, kt)) in enumerate(zip(TROZOS, res)):
                if not len(bt):
                    continue
                # Lo que toca el borde interior de un trozo está cortado: lo ve mejor el otro trozo o la imagen entera.
                cortado = ((bt[:, 0] < 4) & (x0 > 0)) | ((bt[:, 2] > x1 - x0 - 4) & (x1 < W)) | (bt[:, 3] > y1 - y0 - 4)
                bt, ct, kt = bt[~cortado], ct[~cortado], kt[~cortado]
                bt = bt + np.array([x0, y0, x0, y0], np.float32)
                kt = kt.copy()
                kt[:, :, 0] += x0
                kt[:, :, 1] += y0
                bs.append(bt), cs.append(ct), ks.append(kt), os_.append(np.full(len(bt), i + 1, np.int8))
            b, c, k, origen = np.concatenate(bs), np.concatenate(cs), np.concatenate(ks), np.concatenate(os_)
            b, c, k, origen = juntar(b, c, k, origen)
        return b, c, k, origen


def juntar(b, c, k, origen):
    """Quita las repetidas entre la imagen entera y los trozos: de cada grupo que se solapa queda la más segura."""
    if len(b) < 2:
        return b, c, k, origen
    orden = np.argsort(-c)
    b, c, k, origen = b[orden], c[orden], k[orden], origen[orden]
    io, cont = iou(b, b)
    quedan = []
    for i in range(len(b)):
        if any(io[i, j] > 0.55 or (cont[i, j] > 0.85 and origen[i] != origen[j]) for j in quedan):
            continue
        quedan.append(i)
    q = np.array(quedan)
    return b[q], c[q], k[q], origen[q]


def segundos(hhmmss: str, base: datetime) -> float:
    h, m, s = map(int, hhmmss.split(":"))
    return (base.replace(hour=h, minute=m, second=s) - base).total_seconds()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", help="carpeta con los imou_*.mkv")
    ap.add_argument("salida", help="carpeta para los .npz (fuera del repo)")
    ap.add_argument("--modelo", default=str(MODELO))
    ap.add_argument("--modelo-trozos", help="otro modelo para los trozos (OpenVINO: exportado a 1024×1536)")
    ap.add_argument("--dispositivo", default="mps", help="mps, cpu, intel:gpu, intel:cpu…")
    ap.add_argument("--paso", type=int, default=1, help="pasar uno de cada N fotogramas")
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--sin-trozos", action="store_true")
    ap.add_argument("--desde", help="hora de la cámara, HH:MM:SS")
    ap.add_argument("--hasta", help="hora de la cámara, HH:MM:SS")
    ap.add_argument("--tramo", type=float, default=60.0, help="segundos por archivo de salida")
    a = ap.parse_args()

    import av
    videos = sorted(Path(a.videos).expanduser().glob("imou_*.mkv"))
    salida = Path(a.salida).expanduser()
    salida.mkdir(parents=True, exist_ok=True)
    det = None
    for v in videos:
        base = hora_de(v.name)
        desde = segundos(a.desde, base) if a.desde else -1e9
        hasta = segundos(a.hasta, base) if a.hasta else 1e9
        cont = av.open(str(v))
        dur = float(cont.duration) / 1e6
        if hasta < 0 or desde > dur:
            continue
        tramos = [(s, s + a.tramo) for s in np.arange(0, dur, a.tramo) if s + a.tramo > desde and s < hasta]
        pendientes = [(s, e) for s, e in tramos if not (salida / f"{base:%H-%M-%S}_{int(s):04d}.npz").exists()]
        if not pendientes:
            continue
        if det is None:
            det = Detector(a.modelo, a.imgsz, trozos=not a.sin_trozos, dispositivo=a.dispositivo,
                           modelo_trozos=a.modelo_trozos)
        st = cont.streams.video[0]
        st.thread_type = "AUTO"
        for s0, s1 in pendientes:
            cont.seek(int(max(0.0, s0 - 0.1) / st.time_base), stream=st, backward=True)
            ts, cajas, confs, kps, origs, cuadro = [], [], [], [], [], []
            t_ini = time.time()
            n_fr = 0
            for fr in cont.decode(st):                  # el tramo entero, aunque --desde/--hasta corten dentro
                t = float(fr.pts * st.time_base)
                if t < s0:
                    continue
                if t >= s1:
                    break
                n_fr += 1
                if (n_fr - 1) % a.paso:
                    continue
                img = fr.to_ndarray(format="bgr24")
                b, c, k, o = det(img)
                i = len(ts)
                ts.append(t)
                cajas.append(b), confs.append(c), kps.append(k), origs.append(o), cuadro.append(np.full(len(b), i, np.int32))
            if not ts:
                continue
            ruta = salida / f"{base:%H-%M-%S}_{int(s0):04d}.npz"
            np.savez_compressed(ruta, base=str(base), t=np.array(ts), cuadro=np.concatenate(cuadro),
                                caja=np.concatenate(cajas), conf=np.concatenate(confs), kp=np.concatenate(kps),
                                origen=np.concatenate(origs))
            dt = time.time() - t_ini
            print(f"{ruta.name}: {len(ts)} fotogramas, {sum(map(len, confs))} detecciones, "
                  f"{dt / len(ts) * 1000:.0f} ms/fotograma", flush=True)
        cont.close()


if __name__ == "__main__":
    main()

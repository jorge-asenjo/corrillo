"""Un trozo de la grabación de la Imou, enderezado y a 25/s constantes, para fundirlo con la sala dibujada.

    python -m app.vision.video_real VIDEOS SALIDA.mp4 --desde 19:46:00 --hasta 19:48:00
    python -m app.vision.video_real VIDEOS CARPETA --desde ... --hasta ... --fotos 0,250   # fotogramas sueltos (PNG)

Quita el barril de la lente con la calibración (f, k1 y k2 de calibracion.json, centro en el medio) y deja la
imagen con la misma proyección que la sala?vista=camara de la web a 1920×1080: una encima de otra, casan.
La grabación pierde fotogramas (huecos de 1 a 4 s): en cada instante de 25/s va el último fotograma que llegó.
Dice cuántos huecos hay y el más largo. Todo lo que sale va fuera del repo.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from .video_detectar import hora_de
from .video_pistas import FPS, a_segundos
from .geometria import Camara

ANCHO, ALTO = 1920, 1080


def mapas(ancho=ANCHO, alto=ALTO):
    cam = Camara.cargar(2880, 1620)
    f, k1, k2 = cam.p["f"], cam.p["k1"], cam.p["k2"]
    K = np.array([[f, 0, 1440.0], [0, f, 810.0], [0, 0, 1]])
    s = ancho / 2880
    K2 = np.array([[f * s, 0, ancho / 2], [0, f * s, alto / 2], [0, 0, 1]])
    return cv2.initUndistortRectifyMap(K, np.array([k1, k2, 0, 0, 0.0]), None, K2, (ancho, alto), cv2.CV_16SC2)


def fotogramas(videos: Path, desde: float, hasta: float):
    """(segundo del día, imagen BGR) de cada fotograma real entre desde y hasta, de los imou_*.mkv que toquen."""
    import av
    for v in sorted(Path(videos).expanduser().glob("imou_*.mkv")):
        b = hora_de(v.name)
        base = b.hour * 3600 + b.minute * 60 + b.second
        c = av.open(str(v))
        st = c.streams.video[0]
        st.codec_context.thread_type = "AUTO"
        dur = float(c.duration) / 1e6
        if base + dur < desde - 5 or base > hasta:
            c.close()
            continue
        c.seek(int(max(0.0, desde - base - 5) / st.time_base), stream=st, backward=True)
        for fr in c.decode(st):
            t = base + float(fr.pts * st.time_base)
            if t > hasta:
                break
            yield t, fr
        c.close()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videos", help="carpeta con los imou_*.mkv")
    ap.add_argument("salida", help="el .mp4 (o la carpeta, con --fotos)")
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--fotos", help="solo estos fotogramas (números desde --desde), como PNG")
    ap.add_argument("--crf", type=int, default=16)
    a = ap.parse_args()
    desde, hasta = a_segundos(a.desde), a_segundos(a.hasta)
    m1, m2 = mapas()
    tq = np.arange(np.ceil(desde * FPS), np.floor(hasta * FPS) + 1) / FPS
    fotos = set(int(v) for v in a.fotos.split(",")) if a.fotos else None
    salida = Path(a.salida)
    if fotos is not None:
        salida.mkdir(parents=True, exist_ok=True)
        ff = None
    else:
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                               "-s", f"{ANCHO}x{ALTO}", "-r", str(int(FPS)), "-i", "-", "-c:v", "libx264",
                               "-preset", "medium", "-crf", str(a.crf), "-pix_fmt", "yuv420p", str(salida)],
                              stdin=subprocess.PIPE)
    fuente = fotogramas(Path(a.videos), desde, hasta)
    sig = next(fuente, None)
    img, t_img, huecos, reales = None, None, [], []
    for k, t in enumerate(tq):
        nuevo = False
        while sig is not None and sig[0] <= t + 0.5 / FPS:          # el último que ha llegado hasta este instante
            t_img, fr = sig
            img, nuevo = fr, True
            sig = next(fuente, None)
        if img is None:
            continue
        if not nuevo and (not huecos or huecos[-1][1] != k - 1):
            huecos.append([k, k])
        elif not nuevo:
            huecos[-1][1] = k
        if nuevo:
            reales.append(k)
        if ff is not None or k in fotos:
            if not isinstance(img, np.ndarray):
                img = cv2.remap(img.to_ndarray(format="bgr24"), m1, m2, cv2.INTER_LINEAR)
            if ff is not None:
                ff.stdin.write(img.tobytes())
            else:
                cv2.imwrite(str(salida / f"real_{k:05d}.png"), img)
    if ff is not None:
        ff.stdin.close()
        ff.wait()
    largos = sorted((h[1] - h[0] + 1) / FPS for h in huecos)
    print(f"{len(tq)} fotogramas, {len(reales)} reales; {len(huecos)} huecos, el más largo de {largos[-1] if largos else 0:.2f} s")
    np.save(salida.with_suffix(".reales.npy") if ff is not None else salida / "reales.npy", np.array(reales))


if __name__ == "__main__":
    main()

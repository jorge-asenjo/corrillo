"""Grabar la Imou tal cual sale de la cámara, para montar la presentación después.

  .venv\\Scripts\\python -m app.vision.grabar              # hasta Ctrl+C
  .venv\\Scripts\\python -m app.vision.grabar --carpeta D:\\grabaciones

Copia el vídeo sin volver a comprimirlo (HEVC 2880×1620 a 25 imágenes/s: máxima calidad y casi nada de
CPU), en trozos de 10 minutos con la hora en el nombre, para que un corte no se lleve todo. Va por su
propia conexión RTSP: la visión en directo sigue funcionando a la vez.

Las grabaciones van FUERA del repo (por defecto, Vídeos\\corrillo). Con permiso de la organización
(12-dic) y solo para el montaje; lo que no se use, se borra.
"""
import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .fuente import IP, url


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--ip", default=IP)
    ap.add_argument("--carpeta", default=str(Path.home() / "Videos" / "corrillo"))
    ap.add_argument("--trozo", type=int, default=600, help="segundos por archivo")
    a = ap.parse_args()
    ff = shutil.which("ffmpeg")
    if not ff:
        sys.exit("Falta ffmpeg (winget install Gyan.FFmpeg).")
    carpeta = Path(a.carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    patron = str(carpeta / "imou_%Y-%m-%d_%H-%M-%S.mkv")
    orden = [ff, "-hide_banner", "-loglevel", "warning", "-rtsp_transport", "tcp", "-i", url(a.ip),
             "-map", "0", "-c", "copy", "-f", "segment", "-segment_time", str(a.trozo),
             "-reset_timestamps", "1", "-strftime", "1", patron]
    print(f"Grabando en {carpeta} (trozos de {a.trozo // 60} min). Ctrl+C para parar.", flush=True)
    while True:                                   # si la cámara se corta, se vuelve a empezar otro trozo
        p = subprocess.Popen(orden)
        try:
            p.wait()
        except KeyboardInterrupt:
            p.terminate()
            p.wait(timeout=10)
            print("Parado.")
            return
        print("ffmpeg ha parado; reintento en 2 s", flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main()

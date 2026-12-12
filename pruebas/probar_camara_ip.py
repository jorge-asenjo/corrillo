"""Prueba rápida de una cámara IP por RTSP (la Imou): ¿llega la imagen al portátil y a cuántas imágenes por segundo?

Uso, desde la carpeta del hackathon y con el portátil en la misma red que la cámara:
  .venv\\Scripts\\python.exe pruebas\\probar_camara_ip.py <IP de la cámara> <código de seguridad> [0|1]

- El código de seguridad («safety code») está en la pegatina de debajo de la cámara. No se guarda en ningún sitio.
- 0 = imagen principal (2K), 1 = imagen secundaria (baja resolución, menos retardo).
- No guarda vídeo ni fotogramas: solo enseña la imagen en una ventana. Se cierra con q.
"""
import os
import sys
import time
from urllib.parse import quote

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
import cv2  # noqa: E402

if len(sys.argv) < 3:
    sys.exit(__doc__)
ip, codigo = sys.argv[1], sys.argv[2]
sub = sys.argv[3] if len(sys.argv) > 3 else "0"
url = f"rtsp://admin:{quote(codigo, safe='')}@{ip}:554/cam/realmonitor?channel=1&subtype={sub}"

cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
if not cap.isOpened():
    sys.exit("No abre. Mira, por orden: que el portátil y la cámara estén en la misma red, la IP, "
             "el código, y en la app de Imou si hay que activar RTSP u ONVIF.")

n, t0 = 0, time.time()
while True:
    ok, frame = cap.read()
    if not ok:
        print("Se ha cortado la imagen.")
        break
    n += 1
    if n == 1:
        print(f"Llega imagen: {frame.shape[1]}x{frame.shape[0]}")
    if n % 50 == 0:
        print(f"{n / (time.time() - t0):.1f} imágenes por segundo")
    alto = int(960 * frame.shape[0] / frame.shape[1])
    cv2.imshow("camara (q para salir)", cv2.resize(frame, (960, alto)))
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()

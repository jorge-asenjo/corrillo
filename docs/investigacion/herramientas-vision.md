# Visión con cámara alta: herramientas, pruebas y trampas

Investigación del 12-dic-2026. «Probado» quiere decir ejecutado en este portátil (CPU, Python 3.14, ultralytics 8.4.234, torch 2.15.0, cv2 5.1.0). Lo que no he podido comprobar lleva «sin comprobar».

## Recomendación

**Lo que cambia el plan: detectar cabezas, no personas.** Medido aquí, en dos vídeos de Pexels (detección sola, confianza ≥ 0,25, un fotograma):

| Modelo | Cenital puro (mercado, unas 100 personas a ojo) | Picado (centro comercial, más de 150) |
|---|---|---|
| yolo11n COCO, 960 px | 0 | 8 a 15 |
| yolo11s COCO, 960 px | 3 | 11 a 16 |
| «Top view» UPCT (Zenodo), 960 px | 8, con cajas que agrupan a varios | 5 a 9 |
| **Cabezas YOLOv8n (SCUT-HEAD), 960 px** | **57** | **123 a 130** |
| **Cabezas YOLO11m de Idiap, 640 px** | **51** | **137 a 163** |

Miré las imágenes: las cajas de los dos modelos de cabezas caen sobre cabezas de verdad. Las del modelo «top view» agrupan a varias personas y marca lonas como persona.

### Pila principal (no hay que instalar nada)

1. **Detección: cabezas.** `pruebas\modelos\cabezas_scuthead_yolov8n.pt` (6 MB, igual de rápido que yolo11n). Ya está descargado.
2. **Seguimiento: por distancia entre centros**, no por IoU. Las cajas de cabeza son pequeñas y el IoU se rompe en cuanto alguien anda. 60 líneas con `scipy` (`pruebas\seguidor_centros.py`). De reserva, ByteTrack de ultralytics con `pruebas\trackers\bytetrack_parados.yaml`.
3. **Píxeles a metros: homografía en el plano de las cabezas** (no en el suelo). Una persona se pone en 4 a 6 marcas medidas, se apunta dónde sale su cabeza y `cv2.findHomography`. Vale para cenital y para esquina.
4. **Grupos: posición + quietos + duración**, sin orientación. Agrupación por enlace completo con diámetro máximo de 2 m, solo entre quienes se mueven a menos de 0,3 m/s; se suman segundos por pareja.
5. **Cámara: la decide la altura del techo.** Con techo de 3 m, el iPhone cenital solo ve cabezas en unos 3,5 × 2 m (calculado, ver «Trampas»). Si el techo no llega a 4,5 m, esquina alta.

Pesos (ya en `pruebas\modelos\`; para repetirlo):

```
curl -L -o pruebas\modelos\cabezas_scuthead_yolov8n.pt https://github.com/Abcfsa/YOLOv8_head_detector/raw/main/nano.pt
curl -L -o pruebas\modelos\cabezas_idiap_yolo11m.torchscript https://huggingface.co/Idiap/HeadTracking/resolve/main/yolo11m_merged.torchscript
```

Opcional, para dibujar trazas y zonas (comprobado con `--dry-run`, sin instalar: trae `av` 19.0.2 de 28 MB y `pyDeprecate`):

```
.venv\Scripts\python.exe -m pip install supervision==0.33.2
```

### Plan B

Si las cabezas fallan en la sala real (gorras, luz, pelo oscuro sobre suelo oscuro):

- Cámara en esquina alta, **personas enteras** con `yolo11s.pt` a 1280 px o más (en el picado, yolo11n pasa de 8-15 personas a 960 px a 45-49 a 1600 px).
- Punto de los pies (centro del borde inferior de la caja) y homografía del suelo.
- Seguimiento con BoT-SORT y ReID del propio detector (`pruebas\trackers\botsort_parados_reid.yaml`). Con cuerpos enteros la apariencia debería distinguir (sin probar); con cabezas no aporta nada (medido).
  - **No usar en el producto (nota añadida el 12-dic):** reconocer a alguien por su apariencia al volver al plano es la línea roja de `legal.md` (Directrices 3/2019 del CEPD, apartado 82). En el plan B se sigue igual por posición y movimiento.
- **No usar el tracker por defecto de ultralytics sin mirar**: desde la 8.4.231 es `ultralytics-tracker.yaml` y con detecciones flojas se queda con 1 de cada 20 personas (medido). Pasar siempre `tracker=`.
- Nada que instalar. Si se quiere el ByteTrack de Roboflow: `pip install trackers==2.7.1` (sin comprobar en Python 3.14; sus clasificadores llegan a 3.13).

Si hace falta más calidad que velocidad: el modelo de Idiap va a 1 fotograma por segundo en este portátil. Sirve para procesar un vídeo grabado, no en directo.

### Fragmento mínimo

Ejecutado tal cual desde la carpeta del hackathon (corre de punta a punta; los números no significan nada hasta poner los `PIX` y `MET` de la sala). La misma lógica, con argumentos, en `pruebas\minimo_grupos.py`.

```python
import cv2, numpy as np
from collections import defaultdict
from itertools import combinations
from scipy.cluster.hierarchy import fcluster, linkage
from ultralytics import YOLO

modelo = YOLO("pruebas/modelos/cabezas_scuthead_yolov8n.pt")
PIX = np.float32([[400, 300], [2200, 300], [2400, 1300], [200, 1300]])  # cabeza de alguien en 4 marcas (píxeles)
MET = np.float32([[0, 0], [8, 0], [8, 5], [0, 5]])                      # esas marcas, en metros
H = cv2.getPerspectiveTransform(PIX, MET)

def a_metros(xy):
    return cv2.perspectiveTransform(xy.reshape(-1, 1, 2).astype(np.float32), H).reshape(-1, 2)

def grupos(pos, quietos, diametro=2.0):
    etiquetas = -np.ones(len(pos), int)
    idx = np.flatnonzero(quietos)
    if len(idx) >= 2:
        lab = fcluster(linkage(pos[idx], "complete"), t=diametro, criterion="distance")
        for g in np.unique(lab):
            if (lab == g).sum() >= 2:
                etiquetas[idx[lab == g]] = g
    return etiquetas

juntos, ultima = defaultdict(float), {}
cap = cv2.VideoCapture("video.mp4")
salto = 5                                    # 1 de cada 5 fotogramas: 6 por segundo si el vídeo va a 30
dt = salto / (cap.get(cv2.CAP_PROP_FPS) or 30)
i = 0
while cap.grab():
    i += 1
    if (i - 1) % salto:
        continue
    _, frame = cap.retrieve()
    r = modelo.track(frame, persist=True, imgsz=960, conf=0.25,
                     tracker="pruebas/trackers/bytetrack_parados.yaml", verbose=False)[0]
    if r.boxes.id is None:
        continue
    ids, c = r.boxes.id.int().numpy(), r.boxes.xyxy.numpy()
    pos = a_metros(np.c_[(c[:, 0] + c[:, 2]) / 2, (c[:, 1] + c[:, 3]) / 2])   # centro de cada cabeza
    vel = np.array([np.linalg.norm(pos[k] - ultima[j]) / dt if j in ultima else 0 for k, j in enumerate(ids)])
    et = grupos(pos, vel < 0.3)              # solo los que están quietos
    for g in set(et.tolist()) - {-1}:
        for a, b in combinations(sorted(ids[et == g].tolist()), 2):
            juntos[(a, b)] += dt             # segundos que esa pareja lleva en el mismo grupo
    ultima = {int(j): pos[k] for k, j in enumerate(ids)}
print(sorted(juntos.items(), key=lambda kv: -kv[1])[:5])
```

Usa ByteTrack para que quepa en una pantalla. Para cambiarlo por el seguidor por centros, la clase `SeguidorCentros` está en `pruebas\seguidor_centros.py`.

## Prueba práctica

### Vídeos (en `pruebas\videos\`, 106,5 MB en total, ninguno pasa de 40 s)

| Archivo | Qué es | Origen | Licencia |
|---|---|---|---|
| `cenital_mercado_pexels36012384.mp4` (52,9 MB, 26 s, 1920×1080) | Dron en cenital puro sobre un corro de gente de pie. **El dron sube**: empieza a 2-3 m de las cabezas y acaba muy alto | [página](https://www.pexels.com/video/top-down-aerial-view-of-a-crowded-market-gathering-36012384/), [archivo](https://videos.pexels.com/video-files/36012384/15270584_1920_1080_30fps.mp4) | [Licencia de Pexels](https://www.pexels.com/license/): uso y modificación gratis, sin atribución; no revender sin modificar |
| `picado_centro_comercial_pexels15007111.mp4` (53,6 MB, 31 s, 2560×1440) | Vista picada fija de un centro comercial lleno, gente andando y parada | [página](https://www.pexels.com/video/high-angle-view-of-a-crowded-shopping-mall-15007111/), [archivo](https://videos.pexels.com/video-files/15007111/15007111-uhd_3840_2160_31fps.mp4) | La misma |

Ninguno es un evento con corrillos. Sirven para la detección; para los grupos hay que grabar uno propio.

### Salida literal del medidor (yolo11n, 960 px)

```
== cenital_mercado_pexels36012384.mp4 ==
Vídeo: 1920x1080, 26 s. Analizados 158 fotogramas (6 por segundo), modelo pruebas\yolo11n.pt.
Velocidad en este portátil: 4.5 fotogramas por segundo.
Personas por fotograma: media 0.3, mediana 0, mínimo 0, máximo 9.
Identidades distintas que ha repartido: 10 (que duren 2 s o más: 0).
Huecos dentro de una misma identidad (la pierde y la recupera): 1.
Fotograma anotado: pruebas\videos\cenital_mercado_pexels36012384_inicio.jpg
Fotograma anotado: pruebas\videos\cenital_mercado_pexels36012384_mitad.jpg
Fotograma anotado: pruebas\videos\cenital_mercado_pexels36012384_final.jpg

== picado_centro_comercial_pexels15007111.mp4 ==
Vídeo: 2560x1440, 31 s. Analizados 191 fotogramas (6 por segundo), modelo pruebas\yolo11n.pt.
Velocidad en este portátil: 4.0 fotogramas por segundo.
Personas por fotograma: media 11.0, mediana 11, mínimo 3, máximo 20.
Identidades distintas que ha repartido: 146 (que duren 2 s o más: 51).
Huecos dentro de una misma identidad (la pierde y la recupera): 216.
Duración de las identidades más largas (s): 16, 14, 12, 12, 12, 11, 10, 8
Fotograma anotado: pruebas\videos\picado_centro_comercial_pexels15007111_inicio.jpg
Fotograma anotado: pruebas\videos\picado_centro_comercial_pexels15007111_mitad.jpg
Fotograma anotado: pruebas\videos\picado_centro_comercial_pexels15007111_final.jpg
```

Lo que se ve en los fotogramas anotados:

- **Cenital.** En el primer fotograma (dron muy bajo) marca 6 o 7 personas de verdad, todas en los bordes, donde se las ve de lado. A las que están justo debajo no las marca. En el de la mitad y el del final (dron alto), cero cajas.
- **Picado.** Las 12 o 13 cajas son personas de verdad, pero solo las cercanas y grandes. Hay más de 150 personas en la imagen.
- **Las 146 identidades** para 11 personas por fotograma dicen que ByteTrack las pierde y las renombra todo el rato (gente andando, cajas que entran y salen del umbral).

Dos avisos sobre el medidor:

- «Personas por fotograma» cuenta las cajas **que el tracker ha confirmado**, no las detectadas. En el cenital, con el dron subiendo, casi ninguna caja se confirma. Con el modelo de cabezas el medidor dice 1,0 de media y la detección sola da 30 a 60.
- La velocidad incluye decodificar los 5 fotogramas que se salta por cada uno que analiza (vídeo de 1440p). El modelo solo va más rápido. Además había otro proceso de Python ocupando la CPU durante mis pruebas.

### Detección sola, por modelo (probado, `pruebas\detecta_frames.py`)

Cajas con confianza ≥ 0,25 en un fotograma. Cenital en los segundos 0,3 / 2 / 3 / 4,5 (el dron va subiendo). Picado en los segundos 5 / 15.

| Modelo y tamaño | Cenital 0,3 s | 2 s | 3 s | 4,5 s | Picado 5 s | 15 s |
|---|---|---|---|---|---|---|
| yolo11n, 960 | 10 | 0 | 0 | 0 | 8 | 15 |
| yolo11n, 1600 | 15 | 10 | 4 | 0 | 45 | 49 |
| yolo11s, 960 | 19 | 11 | 3 | 2 | 11 | 16 |
| yolo11s, 1600 | 25 | 48 | 38 | 9 | 42 | 47 |
| top view UPCT 11n, 960 | 3 | 9 | 8 | 4 | 9 | 5 |
| top view UPCT 11n, 1600 | 10 | 22 | 24 | 10 | 29 | 22 |
| cabezas v8n, 960 | 6 | 32 | 57 | 58 | 130 | 123 |
| cabezas v8n, 1600 | 12 | 23 | 30 | 67 | 267 | 213 |
| cabezas Idiap 11m, 640 | 9 | 40 | 51 | 50 | 163 | 137 |

Lectura:

- Las cabezas ganan en las dos vistas. En el cenital quedan en torno a la mitad de las cabezas reales (corro muy apretado); en el picado, casi todas las visibles.
- El nano falla más con pelo oscuro sobre ropa oscura (lado derecho del corro). El de Idiap ahí acierta más y casi no da falsos.
- Con el dron muy bajo (cabezas de más de 100 px) los dos modelos de cabezas ven pocas: 6 a 12 de unas 20. No sé si es por el tamaño o porque salen cortadas en el borde. **Sin comprobar con un techo real.**
- yolo11s a 1600 px ve gente en cenital, pero con cajas enormes que se pisan, y no va en tiempo real en CPU.
- **Pose** (`yolo11n-pose.pt`, 960 px): en el cenital saca esqueleto de 7 a 13 personas de unas 110, solo las que se ven de lado, y alguno lo pinta cruzando a tres personas. En el picado, 4 a 6 (46 a 1600 px).

### Seguimiento, por tracker (probado, `pruebas\compara_trackers.py` y `pruebas\seguidor_centros.py`)

Vídeo picado entero, 6 fotogramas por segundo analizados. Sin verdad anotada: mide cuánto duran las identidades, **no** si se intercambian entre vecinos.

| Detector | Seguidor | Con identidad por fotograma | Identidades en 31 s | Vida media |
|---|---|---|---|---|
| Cabezas nano, 960 | `bytetrack.yaml` tal cual | 76,7 | 1227 | 2,0 s |
| Cabezas nano, 960 | `bytetrack_parados.yaml` | 99,9 | 750 | 4,2 s |
| Cabezas nano, 960 | BoT-SORT, mismos ajustes, con ReID | 99,6 | 744 | 4,2 s |
| Cabezas nano, 960 | `ultralytics-tracker.yaml` (el nuevo por defecto) | 35,1 | 310 | 3,5 s |
| Cabezas nano, 960 | **Por centros** | **116,6** de 118,9 detectadas | **427** | **8,5 s** |
| Cabezas Idiap, 640 | `bytetrack_parados.yaml` | 124,7 | 887 | 4,4 s |
| Cabezas Idiap, 640 | Por centros | 145,2 de 147,6 | 445 | 10,2 s |
| yolo11n personas, 960 | `bytetrack.yaml` tal cual | 11,0 | 146 | 2,4 s |
| yolo11n personas, 960 | `ultralytics-tracker.yaml` | 0,5 | 16 | 0,9 s |

Lectura (menos identidades con las mismas cajas o más = mejor):

- El seguidor por centros sigue a casi todas las cabezas detectadas y sus identidades duran el doble que con el mejor ByteTrack.
- El ReID no aporta nada con cabezas.
- **El tracker nuevo por defecto tira a casi todo el mundo** cuando las detecciones son flojas: 0,5 personas con identidad por fotograma donde ByteTrack da 11. Bajarle `new_track_thresh` a 0,25 no lo cambia (35,3 frente a 35,1). `medir_video.py` no lo sufre porque pide ByteTrack a mano; cualquier `model.track()` sin `tracker=` sí.
- Subir de 6 a 10 fotogramas por segundo no mejoró: por centros, 519 identidades en vez de 427; con `bytetrack_parados`, 883 en vez de 750.
- Es un vídeo de gente andando, más duro que un cóctel. Con gente parada todos irán mejor; cuánto, sin comprobar.

Velocidad del modelo solo, sobre un fotograma ya leído (`imgsz` y milisegundos; había otro proceso usando la CPU, tomarlo como orientación):

| Modelo | Tamaño | ms por fotograma | Por segundo |
|---|---|---|---|
| Cabezas nano | 640 | 54 | 18,5 |
| Cabezas nano | 960 | 83 | 12,1 |
| yolo11n | 960 | 155 | 6,5 |
| yolo11s | 960 | 187 | 5,4 |
| Cabezas Idiap 11m | 640 | 849 | 1,2 |

## 1. Detección desde arriba

Qué hay listo para descargar. Las cinco primeras filas están probadas arriba.

| Candidato | Descarga | Licencia | Tamaño | Carga |
|---|---|---|---|---|
| **Cabezas YOLOv8n, SCUT-HEAD** ([Abcfsa/YOLOv8_head_detector](https://github.com/Abcfsa/YOLOv8_head_detector)) | [nano.pt](https://github.com/Abcfsa/YOLOv8_head_detector/raw/main/nano.pt) | El repo no declara licencia. SCUT-HEAD es [«solo para investigación»](https://datasetninja.com/scut-head) | 6,25 MB | `YOLO("nano.pt")`, cualquier `imgsz`, clase 0 = `head` |
| **Cabezas YOLO11m, 7 datasets** ([Idiap/HeadTracking](https://huggingface.co/Idiap/HeadTracking)) | [yolo11m_merged.torchscript](https://huggingface.co/Idiap/HeadTracking/resolve/main/yolo11m_merged.torchscript) | CC BY-NC 4.0 (no comercial) | 80,8 MB | `YOLO(ruta, task="detect")`, entrada fija de 640 px |
| «Top view» de la UPCT, bibliotecas ([Zenodo 15731095](https://zenodo.org/records/15731095)) | [Yolo_v11_n.pt](https://zenodo.org/records/15731095/files/Yolo_v11_n.pt?download=1), [Yolo_v8_n.pt](https://zenodo.org/records/15731095/files/Yolo_v8_n.pt?download=1) | CC BY 4.0 en la ficha; derivan de Ultralytics (AGPL-3.0) | 5,4 y 6,2 MB | `YOLO(ruta)`, clase 0 = `persona` |
| yolo11n / yolo11s COCO | ya en `pruebas\` | AGPL-3.0 | 5,6 y 19,3 MB | `YOLO(ruta)`, `classes=[0]` |
| yolo11n-pose | [yolo11n-pose.pt](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n-pose.pt) | AGPL-3.0 | 6,3 MB | `YOLO(ruta)`; hombros = puntos 5 y 6 ([orden](https://docs.ultralytics.com/tasks/pose/)) |
| Cabezas YOLOv8m, SCUT-HEAD (mismo repo de Abcfsa) | [medium.pt](https://github.com/Abcfsa/YOLOv8_head_detector/raw/main/medium.pt) | Igual que el nano | 52,0 MB | Igual. **Sin probar** |
| Persona + cabeza YOLO11s, CrowdHuman ([Sharath33/Person](https://huggingface.co/Sharath33/Person)) | [yolov11_phd_s.onnx](https://huggingface.co/Sharath33/Person/resolve/main/yolov11_phd_s.onnx) | OpenRAIL++ | 37,9 MB | ONNX. **Sin probar** |
| Cabezas YOLOv8, CrowdHuman ([Owen718](https://github.com/Owen718/Head-Detection-Yolov8)) | [Google Drive](https://drive.google.com/file/d/1qlBmiEU4GBV13fxPhLZqjhjBbREvs8-m/view?usp=sharing) | Sin licencia declarada | Sin comprobar | **Sin probar** |
| RF-DETR Nano / Small ([docs](https://rfdetr.roboflow.com/latest/getting-started/install/)) | `pip install rfdetr` (1.13.1) | Apache 2.0 | paquete de 1,2 MB más pesos | Entrenado con vistas normales: espero el mismo fallo que COCO desde arriba. **Sin probar** |
| Roboflow Universe: [topview-people-detection](https://universe.roboflow.com/overhead-people-detection/topview-people-detection), [overhead-detection](https://universe.roboflow.com/abhayfinal/overhead-detection), [top-view-human](https://universe.roboflow.com/lines-workspace-bkr2k/top-view-human-zipd1) | Con cuenta y clave de API | Varía | — | Las páginas me dieron 403. Uno de ellos se entrenó con 114 imágenes. Respuestas antiguas de [su foro](https://discuss.roboflow.com/t/is-it-possible-to-run-roboflow-model-offline/4370) dicen que los pesos de Universe no se bajan como archivo: se usan con su API o con el paquete `inference`, que pide numpy < 2.4 y opencv < 4.14 y chocaría con este venv. **Sin comprobar** |
| RAPiD, ojo de pez cenital ([BU](https://vip.bu.edu/rapid/)) | Formulario con captcha | Sin comprobar | — | YOLOv3 propio, no ultralytics. Descartado por tiempo |

- **Probaría primero** el nano de cabezas (ya probado, rápido).
- **De reserva** el de Idiap (mejor, pero a 0,9 fotogramas por segundo aquí) y, si las cabezas fallan, yolo11s con personas enteras desde la esquina.
- **Descartado**: el «top view» de la UPCT. Era el candidato obvio y fuera de sus bibliotecas no funciona.
- **Licencias**: los dos modelos de cabezas vienen de datos de uso no comercial o de investigación. Para el hackathon vale; para un producto habría que reentrenar con datos propios.
- **Seguridad**: un `.pt` es un pickle y ejecuta código al cargarse. Antes de cargarlos listé sus imports sin ejecutarlos: solo `torch`, `ultralytics` y `collections`, como el `yolo11n.pt` oficial.

## 2. Seguimiento

**Qué trae ultralytics 8.4.234** (visto en `.venv\Lib\site-packages\ultralytics\cfg\trackers\`):

- `ultralytics-tracker.yaml`: **es el nuevo por defecto** desde la 8.4.231 ([blog](https://www.ultralytics.com/blog/bytetrack-vs-botsort-ultralytics-tracker)). Usa la apariencia que saca el propio detector, sin modelo aparte. Guarda identidades perdidas `max_age: 10.0` segundos.
- `bytetrack.yaml`: solo movimiento e IoU. Es el que usa `medir_video.py`.
- `botsort.yaml`: ByteTrack + compensación de cámara + ReID opcional (`with_reid: True`, `model: auto` usa las características del detector; [docs](https://docs.ultralytics.com/modes/track/)).
- También `ocsort`, `deepocsort`, `fasttrack` y `tracktrack`. Sin probar.

**ByteTrack frente a BoT-SORT, con y sin ReID:**

- Según Ultralytics (pruebas suyas, MOT17): BoT-SORT da algo más de IDF1 que ByteTrack (57,5 frente a 54,9) y cuesta más por fotograma (19,8 ms frente a 14,8); su tracker nuevo, 60,1 y 14,8 ms ([blog](https://www.ultralytics.com/blog/bytetrack-vs-botsort-ultralytics-tracker)).
- Medido aquí con cabezas: BoT-SORT con ReID da lo mismo que ByteTrack con los mismos ajustes (744 identidades frente a 750). Una cabeza vista desde arriba no tiene apariencia que distinga.
- La compensación de cámara de BoT-SORT (`gmc_method: sparseOptFlow`) sobra con cámara fija: `gmc_method: none`.

**Ajustes para gente casi parada** (`pruebas\trackers\bytetrack_parados.yaml`):

```yaml
tracker_type: bytetrack
track_high_thresh: 0.25
track_low_thresh: 0.1
new_track_thresh: 0.4   # que una detección floja no abra identidad nueva
track_buffer: 180       # fotogramas ANALIZADOS que aguanta a alguien perdido: 30 s a 6 por segundo
match_thresh: 0.9       # más permisivo al emparejar
fuse_score: False       # que una detección floja no empareje peor
```

- `track_buffer` se cuenta en fotogramas analizados (leído en el código: `max_frames_lost = args.track_buffer`). El valor por defecto, 30, son 5 s a 6 por segundo.
- En el tracker nuevo, `max_age` va en segundos, pero si se le pasan fotogramas sueltos (`model.track(frame, persist=True)`) supone 30 por segundo (leído en `trackers\track.py`, `_frame_dt`). A 6 por segundo, sus 10 s son 50 s reales.
- **El problema de fondo con cabezas**: la caja mide lo que una cabeza. Alguien andando a 1,4 m/s se mueve más de una cabeza entre dos fotogramas a 6 por segundo, el IoU sale 0 y el tracker le da identidad nueva. Y la identidad tiene que aguantar justo cuando alguien cambia de corrillo.
- Por eso el seguidor por centros: empareja por distancia (algoritmo húngaro de `scipy`), con una puerta de 2,5 cabezas, y predice con la velocidad. En el vídeo picado dobla la vida media de las identidades.
- Su riesgo: con la puerta ancha puede saltar de una cabeza a la de al lado. Mis medidas no lo ven; hay que mirarlo en un clip propio con 5 personas contadas.
- Siguiente mejora lógica: emparejar **en metros**, después de la homografía, con puerta fija (0,5 m por fotograma a 6 por segundo). Sin probar.
- Analizar más fotogramas por segundo no arregló nada en la prueba (ver tabla).
- Remiendo barato para gente parada: si una identidad muere y otra nace a menos de 0,5 m en menos de 10 s, son la misma. Sin probar.

**`supervision` de Roboflow** (0.33.2, MIT, admite Python 3.14; [docs](https://supervision.roboflow.com/latest/)):

- `sv.Detections.from_ultralytics(r)`: pasa el resultado a un formato común.
- `sv.PolygonZone`: quién está dentro de un polígono (la zona útil de la sala, la barra).
- `sv.DetectionsSmoother(length=5)`: suaviza las cajas de cada identidad ([docs](https://supervision.roboflow.com/latest/detection/tools/smoother/)).
- `sv.TraceAnnotator`, `sv.BoxAnnotator`, `sv.LabelAnnotator`: trazas, cajas y etiquetas para la demo. `sv.HeatMapAnnotator` (mapa de calor) existía en versiones anteriores; en la 0.33, sin comprobar.
- `sv.InferenceSlicer(callback, slice_wh=640, overlap_wh=100)`: trocea la imagen para objetos pequeños ([docs](https://supervision.roboflow.com/latest/detection/tools/inference_slicer/)). Multiplica el coste.
- `sv.VideoSink`, `sv.get_video_frames_generator`: leer y escribir vídeo.
- **No trae** el paso al plano del suelo. El `ViewTransformer` que sale en sus ejemplos es una clase de 10 líneas sobre `cv2.getPerspectiveTransform` ([tutorial](https://blog.roboflow.com/estimate-speed-computer-vision)).
- **Ya no trae tracker**: `sv.ByteTrack` se quitó en la 0.31 y ahora es `ByteTrackTracker` del paquete `trackers` ([docs](https://supervision.roboflow.com/latest/how_to/track_objects/)). Parámetros: `lost_track_buffer=30`, `frame_rate=30`, `track_activation_threshold=0.7`, `minimum_consecutive_frames=2` ([docs](https://trackers.roboflow.com/develop/api/trackers/)).
- Mi consejo: instalarla solo para dibujar. Nada del núcleo depende de ella.

## 3. Grupos de conversación

**Heurística propuesta** (mía, apoyada en los umbrales de abajo):

1. Posiciones en metros, suavizadas (mediana de 1 a 2 s).
2. Fuera quien se mueva a más de 0,3 m/s: está pasando.
3. Agrupar por **enlace completo** con diámetro máximo de 2 m: en un grupo nadie está a más de 2 m de otro. Evita el fallo de «todos conectados en cadena» que tiene la distancia simple (o DBSCAN) en una sala llena.
4. Sumar segundos por pareja mientras estén en el mismo grupo.
5. Llamarlo conversación a partir de 20-30 s acumulados, tolerando huecos de 5 s. Entrar a 1,2 m y salir a 1,8 m, para que no parpadee.

**Umbrales en la literatura:**

- **Distancia.** Zona personal de Hall, de 0,45 a 1,2 m; social, de 1,2 a 3,7 m ([Wikipedia](https://en.wikipedia.org/wiki/Proxemics)). SocioPatterns, las insignias RFID usadas en congresos: contacto cara a cara a menos de 1-1,5 m ([arXiv 1109.1015](https://arxiv.org/pdf/1109.1015)).
- **Tiempo.** SocioPatterns cuenta en ventanas de 20 s: hay contacto si se detectan al menos una vez en la ventana, y sigue mientras no pase una ventana vacía (misma fuente). ConfLab anota los grupos a 1 Hz ([paper](https://arxiv.org/pdf/2205.05177)): **un fotograma por segundo basta para los grupos**; los 6-10 por segundo hacen falta para no perder identidades.
- **GCFF**: cada persona «vota» un centro a una distancia D delante de ella; el grupo son los que votan el mismo sitio. D = 70 en el dataset Cocktail Party y 30 en CoffeeBreak ([paper](https://arxiv.org/pdf/1409.2702)); la unidad no está clara (centímetros o píxeles), así que 0,7 m es **sin comprobar**.

**Implementaciones abiertas:**

- [GCFF](https://github.com/franzsetti/GCFF): MIT, **MATLAB** con mex en C++. Entrada `[ID, x, y, orientación]` por fotograma. Necesita orientación.
- [FF_conflab](https://github.com/steph-tan/FF_conflab): GCFF y GTCG para ConfLab. MATLAB.
- [vrichter/fformation](https://github.com/vrichter/fformation): C++, LGPL-3.0.
- **No he encontrado ninguna en Python** que pueda recomendar. No merece portar GCFF en 48 h.

**Orientación: prescindir de ella al principio.**

- En ConfLab, con orientación de cabeza, hombros o cadera sacada de puntos **anotados a mano**, GCFF y GTCG se quedan en F1 de 0,39 a 0,56 ([tabla 4](https://arxiv.org/pdf/2205.05177)). Ni con orientación buena es un problema resuelto.
- El mismo paper dice que los estimadores de pose van mal en vista cenital (AP de puntos clave de 13,5 con Mask R-CNN). Mi prueba con `yolo11n-pose` lo confirma: esqueleto en 1 de cada 10 personas.
- Desde la esquina y de cerca, la pose sí da hombros (45 de 46 personas detectadas a 1600 px). Dirección = perpendicular a la línea de hombros; el sentido lo dan nariz u orejas.
- Si sobra tiempo, lo más barato en cenital: ajustar una elipse a la máscara de `yolo11n-seg` (el eje largo es la línea de hombros) y elegir el sentido que mira al centro del grupo. **Sin probar.**
- La dirección de la marcha no sirve: están parados.

## 4. Vídeos de prueba

**Con descarga directa (URL comprobada):**

| Vídeo | Vista | Tamaño | Licencia |
|---|---|---|---|
| [Corro en un mercado](https://videos.pexels.com/video-files/36012384/15270584_1920_1080_30fps.mp4) (descargado) | Cenital puro, gente de pie, dron que sube | 52,9 MB, 26 s | Pexels |
| [Centro comercial](https://videos.pexels.com/video-files/15007111/15007111-uhd_3840_2160_31fps.mp4) (descargado) | Picado fijo, interior | 53,6 MB, 31 s | Pexels |
| [Gente en una escalinata](https://videos.pexels.com/video-files/37215129/15765178_1440_2560_60fps.mp4) ([página](https://www.pexels.com/video/aerial-view-of-diverse-crowd-walking-37215129/)) | **Cenital puro y fijo**, unas 100 personas andando, vertical | 29,3 MB, 12 s | Pexels |
| [Reunión vista desde arriba](https://videos.pexels.com/video-files/6192937/6192937-hd_1920_1080_25fps.mp4) ([página](https://www.pexels.com/video/people-having-a-meeting-6192937/)) | Cenital muy cercano, 5 personas sentadas a una mesa | 5,8 MB | Pexels |
| [Grupo de pie con móviles](https://videos.pexels.com/video-files/8088615/8088615-hd_2048_1080_25fps.mp4) ([página](https://www.pexels.com/video/high-angle-video-of-people-using-phones-8088615/)) | Picado suave, estudio, unas 20 personas quietas | 10,5 MB | Pexels |
| [Cruce de Shibuya](https://upload.wikimedia.org/wikipedia/commons/5/53/Shibuya_Crossing%2C_Tokyo%2C_Japan_%28video%29.webm) ([ficha](https://commons.wikimedia.org/wiki/File:Shibuya_Crossing,_Tokyo,_Japan_(video).webm)) | Picado con teleobjetivo, multitud andando | 57,7 MB, 59 s | CC BY-SA 4.0 |

- El tercero es el mejor para probar seguimiento en cenital (cámara fija). No lo bajé por el tope de 120 MB.
- Wikimedia Commons limita las peticiones seguidas (me devolvió 429). Bajar de uno en uno.
- No encontré ningún vídeo libre de un cóctel o un evento con corrillos visto desde arriba. En Pexels, «aerial view … gathering» da sobre todo drones muy altos.

**Datasets de investigación:**

- **ConfLab: no se puede descargar sin pedir acceso.** Hay que rellenar el EULA y mandarlo a un correo de TU Delft; solo para investigación académica ([4TU](https://data.4tu.nl/datasets/e9ef2b64-0a20-49ac-a075-8637fbf090fe)). Lo único público es el propio EULA, la ficha técnica y el [código](https://github.com/TUDelft-SPC-Lab/conflab).
- **SALSA: sí, enlaces directos** a Google Drive desde la [página oficial](https://tev.fbk.eu/resources/salsa), sin formulario (comprobé que dos enlaces abren sin iniciar sesión). 18 personas, sesión de pósteres y cóctel, 4 cámaras fijas a 15 fotogramas por segundo, **con grupos anotados**. CC BY-NC-SA 3.0. Cada vídeo es un `.avi` de 143 a 185 MB; no lo bajé. La colocación de las cámaras, sin comprobar. Es lo más parecido al producto que hay abierto.
- CoffeeBreak: por correo a los autores ([página](https://profs.scienze.univr.it/~cristanm/datasets/CoffeeBreak/index.html)). Cocktail Party: escribiendo a los autores. MatchNMingle: EULA firmado ([página](https://matchmakers.ewi.tudelft.nl/matchnmingle/pmwiki/pmwiki.php)).
- CEPDOF (ojo de pez cenital, BU): formulario, 9 GB ([página](https://vip.bu.edu/projects/vsns/cossy/datasets/cepdof)). LOAF: [repo](https://github.com/BUPT-PRIV/LOAF), sin licencia clara; sin comprobar.

## 5. Trampas

**Cobertura con techo bajo (la más seria).**

- El 0,5× del iPhone equivale a 13 mm y Apple da 120° ([reseña](https://photofocus.com/mobile/taking-a-look-at-the-new-iphone-13-camera-system)). Si son en diagonal, en vídeo 16:9 quedan unos 106° × 74°. **Calculado, sin medir**; la estabilización recorta algo más.
- Lo que cuenta es la distancia de la cámara **a las cabezas** (techo menos 1,7 m), no al suelo:

| Altura de la cámara | Zona donde se ven cabezas |
|---|---|
| 2,7 m | 2,7 × 1,5 m |
| 3,0 m | 3,5 × 2,0 m |
| 3,5 m | 4,8 × 2,7 m |
| 4,0 m | 6,1 × 3,4 m |
| 5,0 m | 8,8 × 4,9 m |

- Con techo de oficina, la cenital ve uno o dos corrillos. ConfLab necesitó entre 8 y 10 cámaras cenitales a unos 3,5 m para una zona de 10 × 5 m ([paper](https://arxiv.org/pdf/2205.05177)).
- Medirlo el sábado: grabar una cinta métrica en el suelo y contar cuántos metros entran.
- Desde la esquina se cubre la sala entera, a cambio de que unos tapen a otros y de menos precisión lejos.

**Paralaje: la cabeza no está sobre los pies.**

- En cenital con gran angular, quien está lejos del centro sale inclinado hacia fuera. Si se pasa el centro de la cabeza por una homografía **del suelo**, las distancias desde el punto bajo la cámara se inflan por techo / (techo − 1,7): con 3 m, 2,3 veces.
- Solución: calibrar la homografía a la altura de las cabezas (punto 3 de la pila principal). Todas las cabezas de gente de pie están casi en el mismo plano.
- Error que queda: 10 cm de diferencia de estatura × tangente del ángulo desde la vertical. A 60°, 17 cm; a 75°, 37 cm. Desde la esquina, no fiarse de quien quede a más de 70-75° de la vertical.

**Distorsión del gran angular.**

- El iPhone corrige la lente del 0,5× por defecto (Ajustes > Cámara > Corrección de lente; [Apple](https://support.apple.com/en-kg/guide/iphone/change-advanced-camera-settings-iphb362b394e/15.0)). Apple lo describe para fotos; que se aplique igual al vídeo, **sin comprobar**.
- La homografía supone líneas rectas. Si las baldosas se curvan en los bordes: usar 6 a 9 puntos con `cv2.findHomography` y mirar el error, o quedarse con el 80 % central.
- Arreglo completo: `cv2.calibrateCamera` con un tablero de ajedrez y `cv2.undistortPoints` sobre los centros (no hace falta corregir la imagen entera). 15 minutos. `cv2.fisheye` está en el cv2 instalado.

**De píxeles a metros, rápido.**

- 4 a 6 marcas de cinta en el suelo formando un rectángulo medido (3 × 2 m y el centro).
- Una persona se pone en cada marca; el centro de su cabeza lo da el detector. `H, _ = cv2.findHomography(pix, metros)` y `cv2.perspectiveTransform`.
- Comprobación: dos personas a 1 m medido, en el centro y en un borde. Si sale entre 0,85 y 1,15 m, vale.
- ArUco (comprobado que `cv2.aruco.ArucoDetector` funciona en el cv2 instalado) sirve para el plano del suelo, es decir, para el plan B con pies. Un marcador de A4 a 4 m se ve pequeño: mejor A3 o las marcas de cinta.

**Luz.**

- Las cabezas se detectan por contraste con lo que tienen detrás. En la prueba, el nano perdió las de pelo oscuro sobre ropa oscura.
- Contraluz de ventanas y focos de escenario: fijar exposición y enfoque en el iPhone (mantener pulsado). Sin comprobar aquí.
- Poca luz = más desenfoque de movimiento al andar, justo cuando más falla el seguimiento.
- Grabar en «Más compatible» (H.264, sin HDR): el HDR sale lavado en OpenCV. **Sin comprobar** en este portátil.

**Otras.**

- En el venv hay dos OpenCV a la vez (`opencv-python` 5.1.0.95 y `opencv-python-headless` 4.13.0.92). Se importa el 5.1.0 y funciona. Si algo raro pasa con `cv2`, es lo primero que miraría.
- Gente sentada o agachada rompe el plano de las cabezas.
- Sin caras y sin guardar vídeo: el detector de cabezas no identifica a nadie, pero el fotograma pasa por memoria. Guardar solo trayectorias.

## Qué probar primero el sábado por la mañana

1. **Medir el techo de la sala** y mirar la tabla de cobertura. Decide cenital o esquina. 5 minutos.
2. **Grabar dos clips de 90 s** con el iPhone en 0,5×, uno cenital y otro desde la esquina más alta. 5 o 6 personas: dos corrillos, una que cambia de corrillo a mitad, una que cruza sin pararse. Cuatro marcas de cinta en el suelo, medidas.
3. **Contar cabezas** en los dos clips, con el nano a 640 y a 960 px:
   `.venv\Scripts\python.exe pruebas\detecta_frames.py pruebas\videos\<clip> pruebas\salida --t 5 30 60 --modelos pruebas\modelos\cabezas_scuthead_yolov8n.pt --lado 640 960`
   Si ve a todos en uno de los dos clips, esa es la cámara. Si no, repetir con el de Idiap (`--lado 640`) y con `pruebas\yolo11s.pt --lado 1280`.
4. **Seguimiento**: ¿la persona que cambia de corrillo conserva su número?
   `.venv\Scripts\python.exe pruebas\seguidor_centros.py pruebas\videos\<clip> pruebas\modelos\cabezas_scuthead_yolov8n.pt 960`
   y lo mismo con `pruebas\compara_trackers.py … --trackers pruebas\trackers\bytetrack_parados.yaml ultralytics-tracker.yaml`.
5. **Homografía con las cuatro marcas** y la comprobación del metro.
6. **Grupos** con `pruebas\minimo_grupos.py`: ¿salen los dos corrillos y los segundos de cada pareja?
7. Solo si todo lo anterior va: orientación.

Lo que no sé todavía y decide el sábado:

- Si el nano de cabezas ve cabezas grandes, a 1-1,5 m de la cámara (techo bajo).
- Cuántos intercambios de identidad hay entre vecinos de un mismo corrillo. Mis medidas no lo ven.
- El campo de visión real del 0,5× en vídeo.
- Cómo llega el vídeo del iPhone al portátil en directo. No lo he mirado.

# Identidad sin caras y captura del iPhone: herramientas

Hecho el sáb 12-dic-2026 de madrugada. Entrega: dom 13-dic, 15:30.

Cómo leerlo:
- Cada dato lleva su enlace. Lo que no he podido confirmar va marcado **sin comprobar**.
- «Prueba sintética» = prueba hecha esta noche en este portátil con el OpenCV del `.venv` del proyecto, con imágenes generadas en memoria (marcador pegado en un fondo, con ruido, desenfoque de lente y compresión JPEG). No se ha instalado ni escrito nada. Es **optimista**: no hay vídeo real, ni H.264, ni luz mala. Detalles en el anexo.
- Los cálculos de geometría son propios; la fórmula va al lado.

---

## 0. Recomendación

### Idea común a los dos escenarios

No intentar leer la identidad de lejos. **Leerla en un «punto de registro» y dejar que el tracker la lleve.**

- Punto de registro = una marca en el suelo, cerca de la cámara (2-3 m), definida como un polígono en metros.
- Disparador = algo que dice «esta persona es X ahora». El sistema une X con **el único punto que está dentro de la zona**. Si hay 0 o 2 puntos, no une y pide repetir.
- Tres disparadores, del más fiable al más vistoso:
  1. **Panel manual**: alguien del equipo pincha el punto y elige el nombre. Funciona siempre.
  2. **Botón «Estoy aquí»**: la persona abre su enlace una vez, pulsa y guarda el móvil. No hay visión por medio.
  3. **Tarjeta ArUco**: la persona enseña a la cámara su acreditación con un marcador grande. Automático.

### (a) Demo, 5-8 personas a 2-5 m

- **Identidad:** tarjeta **ArUco `DICT_5X5_50`** de **12 cm** de lado (cabe en un A5), colgada al pecho, mate y rígida. Se lee sola cuando la persona mira a la cámara.
- **Lente:** la principal (1×) a 1080p si el grupo cabe en 67° de ancho, o la 0,5× a 4K. Con la 0,5× a 1080p, 12 cm a 5 m se quedan en 18 px: justo.
- **Plan B:** panel manual. Con 8 personas son 2 minutos.
- **Cámara:** en alto y en oblicuo (trípode alto o esquina). No en el techo mirando abajo (ver aviso 1).

### (b) Comida, 30-50 personas

- **Cámara:** en la **esquina alta más cercana a la puerta**, con la 0,5×, inclinada unos 30° hacia abajo.
- **Identidad:** punto de registro en la puerta, a unos 2 m de la cámara. Tarjeta ArUco de **8,5 cm** (A6) que se entrega al llegar. Segunda zona en la barra para volver a anclar.
- **Plan B:** botón «Estoy aquí» y panel manual. Contar con que el tracker pierde a gente a menudo con 30-50 personas: un punto que se pierde pasa a «sin identificar» hasta el siguiente anclaje, no hereda el nombre.
- No fiarse de leer marcadores por toda la sala: una tarjeta de 8,5 cm solo se lee hasta unos 2,6 m con la 0,5× a 1080p y hasta unos 5 m a 4K.

### Captura del vídeo

- **Principal:** app de webcam virtual por **cable USB**. **Camo** (de pago para la 0,5× y más de 720p) o **DroidCam Pro** (pago único, hasta 1080p). Se abre con `cv2.VideoCapture(i, cv2.CAP_DSHOW)`.
- **Reserva:** página propia en Safari (`getUserMedia`) que manda JPEG por WebSocket al FastAPI que ya tenéis, servida por un túnel HTTPS. Gratis y sin instalar nada en el móvil.
- **Último recurso:** grabar con la app Cámara (0,5×, 4K) y pasar el archivo por el mismo código. `pruebas/medir_video.py` ya lee archivos.

### Tres avisos antes de empezar

1. **Un iPhone en el techo mirando abajo no cubre la sala.** Con techo de 2,6 m ve cabezas enteras en 2,4 × 1,3 m. Con 3,2 m, en 3,9 × 2,2 m (0,5×, 16:9). Sirve para 3-8 personas muy juntas, no para 30-50. Tabla en 3.2.
2. **A 4K, ArUco con los parámetros por defecto no gana alcance.** El filtro `minMarkerPerimeterRate=0.03` descarta todo lo que mida menos de unos 29 px de lado. Hay que bajarlo a 0.01. Tabla en 1.1.
3. **En el `.venv` hay dos OpenCV a la vez:** `opencv-python 5.1.0.95` y `opencv-python-headless 4.13.0.92`. `import cv2` carga la **5.1.0**, no la 4.13. Todo lo de este informe (aruco, homografía, QR) está probado en esa 5.1.0 y funciona. No he tocado nada.

---

## 1. Identificar sin caras

### 1.1 ArUco y AprilTag: cuántos píxeles hacen falta

**Prueba sintética** (40 intentos por casilla, marcador de frente, giro en el plano al azar). Porcentaje de veces que sale el ID correcto según el lado del marcador en píxeles:

| Diccionario y parámetros | 12 px | 14 | 16 | 18 | 20 | 24 | 32 | 40 |
|---|---|---|---|---|---|---|---|---|
| `4X4_50`, por defecto, 1080p | 0 | 0 | 62 | 82 | 100 | 100 | 100 | 100 |
| `4X4_50`, `minMarkerPerimeterRate=0.01`, 1080p | 58 | 88 | 92 | 98 | 100 | 100 | 100 | 100 |
| `5X5_50`, `0.01`, 1080p | 42 | 70 | 92 | 100 | 98 | 100 | 100 | 100 |
| `6X6_50`, `0.01`, 1080p | 20 | 70 | 92 | 100 | 100 | 100 | 100 | 100 |
| `APRILTAG_36h11`, `0.01`, 1080p | 18 | 52 | 85 | 100 | 100 | 100 | 100 | 100 |
| Cualquiera, **por defecto, 4K** | 0 | 0 | 0 | 0 | 0 | 0 | 55-58 | 100 |

Lo que sale de ahí:
- **Regla: 20 px de lado como mínimo; diseñar para 24 px.** Por debajo de 16 px no es fiable.
- El filtro por defecto es relativo al lado mayor de la imagen: `minMarkerPerimeterRate = 0.03` ([cabecera de OpenCV](https://github.com/opencv/opencv/blob/4.x/modules/objdetect/include/opencv2/objdetect/aruco_detector.hpp), [tutorial](https://github.com/opencv/opencv/blob/4.x/doc/tutorials/objdetect/aruco_detection/aruco_detection.markdown)). A 1080p son 14 px de lado; a 4K, 29 px. Por eso a 4K hay que bajarlo.
- 4×4, 5×5 y 6×6 necesitan casi los mismos píxeles (±2 px). No hay premio por usar el 4×4.
- **No subir `polygonalApproxAccuracyRate`.** En la única combinación que lo llevaba a 0.05, un fotograma pasó de 0,14 s a 1,9 s y salió un ID falso. Los otros dos cambios de esa combinación, probados por separado, no lo provocan.

Datos de fuera, para contrastar:
- Simulación de AprilTag (cámara 640×480, focal 320 px, marcador de 1 m): primera lectura fallida a 30,1 m con 16h5 y a 23,4 m con 36h11 ([LFTag, tabla III](https://arxiv.org/abs/2006.00842)). Son 11-14 px de lado, sin ruido: el límite teórico.
- Prueba real a 1920×1080 con una Logitech C930: marcador de 10 cm seguido hasta 2,1 m y detectado hasta 4,8 m; 20 cm, 4,25 y 8,35 m. El alcance crece en línea con el tamaño ([tabla 3](https://arxiv.org/abs/2310.10290)). El campo de visión de esa cámara no lo da el artículo, así que no lo paso a píxeles.

**Tamaño de impresión.** `lado_cm = px × distancia_m × 100 / f`, con `f = (ancho_px / 2) / tan(HFOV / 2)`. Valores de `f`: 731 (0,5× a 1080p), 1461 (0,5× a 4K), 1442 (1× a 1080p), 2884 (1× a 4K), 961 (1× a 720p). Lado necesario para 24 px:

| Distancia | 0,5× a 1080p | 0,5× a 4K o 1× a 1080p | 1× a 4K |
|---|---|---|---|
| 1,5 m | 4,9 cm | 2,5 cm | 1,2 cm |
| 2 m | 6,6 cm | 3,3 cm | 1,7 cm |
| 3 m | 9,9 cm | 5 cm | 2,5 cm |
| 5 m | 16,4 cm | 8,2 cm | 4,2 cm |
| 8 m | 26,3 cm | 13,1 cm | 6,7 cm |
| 10 m | 32,8 cm | 16,4 cm | 8,3 cm |

Al revés, hasta dónde se lee cada soporte (24 px):

| Soporte | Lado negro | 0,5× a 1080p | 0,5× a 4K o 1× a 1080p | 1× a 4K |
|---|---|---|---|---|
| Pantalla de móvil | 6 cm | 1,8 m | 3,7 m | 7,2 m |
| Tarjeta A6 | 8,5 cm | 2,6 m | 5,2 m | 10,2 m |
| Tarjeta A5 | 12 cm | 3,7 m | 7,3 m | 14,4 m |
| Hoja A4 | 16 cm | 4,9 m | 9,7 m | 19,2 m |

**Qué diccionario.** `DICT_5X5_50`.
- OpenCV recomienda el diccionario más pequeño que cubra lo que necesitas ([tutorial](https://github.com/opencv/opencv/blob/4.x/doc/tutorials/objdetect/aruco_detection/aruco_detection.markdown)). 50 IDs cubren 50 personas.
- Frente a `4X4_50`: mismos píxeles en la prueba, y 20 veces menos probabilidad de dar por bueno un cuadrado cualquiera (3·10⁻³ frente a 1,5·10⁻⁴; cálculo propio con `maxCorrectionBits` 1 y 3, leídos del diccionario, y `errorCorrectionRate=0.6`). Un ID falso aquí es peor que una lectura perdida.
- AprilTag: OpenCV trae sus familias como diccionarios (`DICT_APRILTAG_36h11`), sin instalar nada. No aporta frente a 5×5. La librería propia no tiene rueda para Python 3.14 ([pupil-apriltags en PyPI](https://pypi.org/project/pupil-apriltags/#files)).
- Además: aceptar un ID solo si sale en 2-3 fotogramas seguidos, si está en la lista de invitados y si su centro cae dentro de la caja de una persona.

**Inclinación** (prueba sintética, % de aciertos):

| Lado visto de frente | 0° | 30° | 45° | 60° | 70° | 75° |
|---|---|---|---|---|---|---|
| 24 px | 100 | 100 | 100 | 80-95 | 5-32 | 0-8 |
| 40 px | 100 | 100 | 100 | 95-100 | 90-98 | 60-68 |

- Hasta 45° no se nota. A 60° hay que tener 40 px. Regla: el lado corto ya inclinado debe medir 12-14 px.
- Fuera: ArUco aguanta ángulos difíciles, y el alcance baja al crecer el ángulo ([STag](https://arxiv.org/abs/1707.06292), [iMarkers](https://arxiv.org/abs/2501.15505)).

**Movimiento** (prueba sintética, arrastre lineal en px, % de aciertos):

| Lado | 0 px | 2 | 4 | 6 | 8 | 10 | 14 |
|---|---|---|---|---|---|---|---|
| 24 px | 100 | 100 | 95-98 | 35-58 | 0-8 | 0 | 0 |
| 40 px | 100 | 100 | 100 | 100 | 72-98 | 35-48 | 0 |

- Regla: el arrastre no debe pasar del **15 % del lado** (más o menos una celda). Con el 25 % ya falla.
- Arrastre en metros = velocidad × tiempo de exposición. No depende de la cámara.
- Persona andando (1,2 m/s) con tarjeta de 10 cm: a 1/30 s, 4 cm de arrastre (40 %): no se lee. A 1/120 s, 1 cm: sí.
- Persona parada charlando (0,2 m/s o menos): se lee a cualquier exposición. **Otra razón para leer en el punto de registro.**
- El tiempo de exposición real del iPhone en esa sala está **sin comprobar**. DroidCam Pro deja fijar ISO y obturación ([ficha](https://apps.apple.com/us/app/droidcam-webcam-obs-camera/id1510258102)).
- Fuera: con desenfoque fuerte el detector de OpenCV cae al 0 % ([Deep ChArUco](https://arxiv.org/abs/1812.03247)).

**Coste en este portátil** (sin GPU, medido): 26-110 ms por fotograma a 1080p y 62-210 ms a 4K con los parámetros por defecto, según lo ocupada que esté la CPU. Con `0.01`, un 20-35 % más. No hace falta en cada fotograma: 2-5 veces por segundo, o solo en el recorte de la zona de registro.

```python
import cv2
A = cv2.aruco
dic = A.getPredefinedDictionary(A.DICT_5X5_50)
par = A.DetectorParameters()
par.minMarkerPerimeterRate = 0.01            # por defecto 0.03: a 4K no ve nada por debajo de ~29 px
det = A.ArucoDetector(dic, par)

esquinas, ids, _ = det.detectMarkers(gris)   # gris: el fotograma a resolución completa, sin reducir
if ids is not None:
    for c, i in zip(esquinas, ids.flatten()):
        cx, cy = c[0].mean(axis=0)           # centro en píxeles; unirlo a la caja de persona que lo contiene

# Imprimir: marcador + margen blanco de al menos una celda
img = A.generateImageMarker(dic, 7, 700)     # id 7
img = cv2.copyMakeBorder(img, 100, 100, 100, 100, cv2.BORDER_CONSTANT, value=255)
cv2.imwrite("marcador_07.png", img)
```

Ojo: YOLO trabaja a `imgsz=960`, pero el marcador hay que buscarlo en el fotograma **original**. Sin instalar nada también vale el generador en línea [chev.me/arucogen](https://chev.me/arucogen/).

### 1.2 Códigos QR a distancia

Un QR necesita muchos más píxeles que un ArUco: el más pequeño (versión 1) tiene 21 módulos de lado más 4 de margen por cada lado; un ArUco 5×5 tiene 7 celdas.

Datos:
- Estudio con ZXing, ZBar y OpenCV: «el módulo no debe medir menos de 3-3,5 píxeles»; por debajo de 2 px no se lee casi nada; OpenCV, el peor en uso práctico ([Sensors 2022](https://www.mdpi.com/1424-8220/22/19/7230)).
- ZBar: lo ideal son unos 3 px por módulo; por debajo de 2 se pierde ([documentación](https://zbar.sourceforge.net/iphone/sdkdoc/optimizing.html)).
- Sobre 536 fotos reales: WeChat 48,9 %, ZBar 39 %, ZXing 31,9 % ([Dynamsoft](https://www.dynamsoft.com/codepool/qr-code-reading-benchmark-and-comparison.html); es un vendedor que compite con ellas, y no mide distancia).
- **Prueba sintética** (30 intentos, % leído bien):

| Lector | 2 px/módulo | 2,5 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| `zxing-cpp` 3.1.1 (ya está en el `.venv`) | 93-97 | 100 | 100 | 100 | 100 | 100 |
| `cv2.QRCodeDetector` | 0 | 27-37 | 40-53 | 90-93 | 97 | 100 |
| `cv2.QRCodeDetectorAruco` | 0 | 17-50 | 40-70 | 80-100 | 97-100 | 100 |

| Lector | Qué es | En Python 3.14, Windows | Para leer de lejos |
|---|---|---|---|
| `cv2.QRCodeDetector` | Viene con OpenCV | Ya está | El peor: 4-5 px por módulo |
| WeChat QR | Detector CNN y modelo de superresolución para QR pequeños ([README](https://github.com/opencv/opencv_contrib/tree/4.x/modules/wechat_qrcode)) | Pide `opencv-contrib-python` y cuatro archivos de modelo; no está en el `.venv` | **Sin comprobar** |
| `pyzbar` | Envoltorio de ZBar | Rueda de 2022 para Windows ([PyPI](https://pypi.org/project/pyzbar/#files)); puede pedir el Visual C++ 2013 ([QReader lo avisa](https://github.com/Eric-Canas/QReader)) | Unos 3 px por módulo según las fuentes de arriba; **sin probar aquí** |
| `zxing-cpp` | ZXing en C++ | Ya está (3.1.1) | **El mejor de los probados: 2,5 px por módulo** |
| QReader | YOLOv8 para localizar + pyzbar para leer ([repo](https://github.com/Eric-Canas/QReader)) | Depende de torch (ya está) y pyzbar | Solo publica una prueba de giro; **sin comprobar** a distancia |

Alcance de un QR versión 1 (un ID corto, no una URL):

| Soporte | Con zxing-cpp, 0,5× a 1080p | 0,5× a 4K | Con OpenCV |
|---|---|---|---|
| A6 (código de 7,6 cm) | 1,1 m | 2,1 m | la mitad |
| A5 (código de 10,7 cm) | 1,5 m | 3 m | la mitad |

**Conclusión:** con el mismo papel, un ArUco se lee 2,5 veces más lejos que un QR con zxing-cpp y 5 veces más que con OpenCV. El QR sirve para que **el móvil de la persona** abra su enlace, no para que la cámara alta la identifique. Se pueden imprimir los dos en la misma tarjeta.

### 1.3 Dónde va el marcador

| Sitio | Techo mirando abajo | Esquina alta | Pega |
|---|---|---|---|
| Acreditación al pecho | No se ve | Se ve cuando mira a la cámara | Se gira y se tapa con los brazos; imprimir el mismo ID por las dos caras |
| Pegatina en el hombro (8 cm) | Se ve a 1,2-2,5 m: 23-49 px con la 0,5× a 1080p | Se ve a ratos | Inclinada 20-40°, la tapan el pelo y la cabeza; se arruga. **Sin probar** |
| Gorra con marcador arriba | Lo mejor para el techo | Mal | Nadie se pone una gorra en un evento profesional |
| Espalda | No | Cuando está de espaldas | Hay que pegarlo a la ropa |
| **Punto de registro** (marca en el suelo, enseña la tarjeta o el móvil) | Sí: la tarjeta hacia arriba queda a 1,3-1,9 m | Sí, a 2-3 m | Es un gesto de 2 segundos, una vez |

- La pantalla del móvil con un ArUco a toda pantalla mide unos 6 cm: se lee hasta 1,8 m (0,5× a 1080p) o 3,7 m (4K). Los reflejos de las luces del techo en el cristal están **sin comprobar**.
- Tarjeta: papel mate, sin plastificar en brillo, con cartón detrás para que no se doble.

### 1.4 Otras vías sin comprar nada

| Vía | Cómo | Veredicto |
|---|---|---|
| **Panel manual** | Clic en el punto y elegir nombre | Hacerlo lo primero. Es el plan B de todo |
| **Botón «Estoy aquí»** | La persona abre su enlace, pisa la marca y pulsa. El servidor une su nombre con el único punto dentro de la zona | Muy fiable y sin visión. Usa el móvil 5 segundos, una vez |
| **Lector de puerta** | La webcam del portátil lee la tarjeta de cerca (ahí vale hasta un QR) y la cámara alta dice qué punto está en la zona de la puerta | Fiable si el portátil está junto a la puerta |
| ArUco en la pantalla del móvil | Su enlace muestra su marcador a toda pantalla y lo enseña a la cámara | Vale de cerca; reflejos sin comprobar |
| Parpadeo de color en la pantalla | La pantalla emite una secuencia de colores y la cámara la descodifica en el tiempo | **No.** Depende de la exposición y el balance de blancos automáticos, y hay que sincronizar a 30 fps. Un ArUco en la misma pantalla da lo mismo en un fotograma. Sin comprobar |
| Orden de entrada | Asignar nombres por orden de llegada según una lista | Solo si entran de uno en uno; frágil |

**BLE desde una web en iOS: no.** Safari no implementa Web Bluetooth y WebKit lo cerró como «no se hará» ([bug 101034](https://bugs.webkit.org/show_bug.cgi?id=101034), [tabla de soporte](https://web-platform-dx.github.io/web-features-explorer/features/web-bluetooth)). Aunque existiera, BLE da cercanía aproximada, no qué punto del vídeo es cada uno.

**UWB: no.** No hay API web; en iOS solo se llega con una app nativa y el framework [Nearby Interaction](https://developer.apple.com/documentation/nearbyinteraction). Y pide anclas UWB, que es comprar hardware.

### 1.5 Fiabilidad, en orden

1. Panel manual.
2. Botón «Estoy aquí» en la zona.
3. Tarjeta ArUco en el punto de registro (parado, cerca, de frente).
4. Tarjeta ArUco colgada, leída al paso.
5. Pegatina en el hombro.
6. QR leído por la cámara alta.

Demo: 3 y 4, con 1 de red. Comida: 3 en la puerta, 2 como alternativa, 1 para arreglar.

---

## 2. Vídeo del iPhone a Python en Windows

Dato de partida: `medir_video.py` analiza 6 fotogramas por segundo. No hacen falta 30 fps; hacen falta resolución y que no se corte.

### 2.1 Comparativa

| Opción | ¿0,5×? | Resolución y fps | Gratis frente a pago | En Python |
|---|---|---|---|---|
| **Camo** | Solo de pago («cualquier lente»); gratis, solo la principal ([precios](https://camo.com/pricing)) | Gratis: 720p. Pago: hasta 4K y 120 fps | Sin marca de agua en la gratis. **Precio sin comprobar** (la página no lo da en texto) | Webcam virtual «Camo Camera»: `cv2.VideoCapture(i, cv2.CAP_DSHOW)`. USB o Wi-Fi con QR ([guía](https://camo.com/support/camo/camo-getting-started)) |
| **DroidCam** | Solo Pro («Ultrawide and Telephoto on iPhone 11+») ([ficha](https://apps.apple.com/us/app/droidcam-webcam-obs-camera/id1510258102)) | Gratis: 640×480 sin límite. HD con marca de agua hasta pagar. Máximo 1080p como webcam ([ayuda](https://droidcam.app/help/)) | Compras de 4,99 y 12,99 USD en la ficha; cuál es cuál, **sin comprobar** | Webcam virtual «DroidCam Video». También `http://IP:4747/video`, documentado; que funcione en iOS, **sin comprobar** |
| Iriun | **Sin comprobar**: la ficha no lo menciona | Hasta 4K según el móvil, dicho en un listado; en la ficha de iOS no consta | Pro 6,99 USD ([ficha](https://apps.apple.com/us/app/iriun-webcam-for-pc-and-mac/id1439303579)). Solo Wi-Fi según la ficha | Webcam virtual |
| EpocCam | — | — | **Descatalogada** por Elgato, sin actualizaciones ([AlternativeTo](https://alternativeto.net/software/epoccam/about)) | No usar |
| NDI HX Camera | Sí: «selección de dispositivos y lentes» ([ficha](https://apps.apple.com/us/app/ndi-hx-camera/id1477266080)) | De SD a UHD | 19,99 USD | Con [NDI Webcam Input](https://docs.ndi.video/all/using-ndi/ndi-tools/ndi-tools-for-windows/webcam-input) (gratis, 480p-1080p) pasa a webcam virtual. `ndi-python` tiene rueda para 3.14 ([PyPI](https://pypi.org/project/ndi-python/#files)), **sin probar** |
| Larix + MediaMTX | Multicámara sin marca de premium; el ultra gran angular no se nombra: **sin comprobar** ([Larix iOS](https://softvelum.com/larix/ios/)) | 4K en móviles recientes, H.264 | Gratis para RTMP, RTSP y SRT | [MediaMTX](https://github.com/bluenviron/mediamtx) es un ejecutable. `cv2.VideoCapture("rtsp://127.0.0.1:8554/iphone", cv2.CAP_FFMPEG)` |
| Apps con servidor RTSP propio (iRTSP, RTSP Stream, IP Camera Lite) | **Sin comprobar** | **Sin comprobar** | De gratis con marca de agua a pago | `cv2.VideoCapture("rtsp://IP:puerto/...")` |
| OBS + cámara virtual | Según lo que le entre | La del lienzo de OBS | Gratis | No captura el iPhone: hace de puente (NDI, RTMP, navegador) hacia [OBS Virtual Camera](https://obsproject.com/kb/virtual-camera-guide). Una capa más |
| **Navegador (Safari)** | Sí, eligiendo cámara (ver 2.3); nombres exactos **sin comprobar** | Pedir 1080p; máximo real **sin comprobar** | Gratis | WebSocket con JPEG a FastAPI, o WebRTC con `aiortc` |
| VDO.Ninja | **Sin comprobar** | **Sin comprobar** | Gratis, WebRTC entre pares ([docs](https://docs.vdo.ninja/)) | Solo llega a OBS y de ahí a cámara virtual |

Retardo: no lo he medido en ninguna. Se mide grabando un cronómetro de la pantalla del portátil y comparando con lo que pinta Python.

### 2.2 Cómo se abre en OpenCV

El OpenCV instalado tiene los backends `DSHOW`, `MSMF` y `FFMPEG` (comprobado).

```python
import cv2, threading

class Camara:                                   # guarda siempre el último fotograma; lo atrasado se tira
    def __init__(self, fuente, backend=cv2.CAP_ANY, ancho=1920, alto=1080):
        self.cap = cv2.VideoCapture(fuente, backend)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, ancho)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, alto)
        self.frame = None
        threading.Thread(target=self._leer, daemon=True).start()
    def _leer(self):
        while True:
            ok, f = self.cap.read()
            if ok:
                self.frame = f

cam = Camara(1, cv2.CAP_DSHOW)                                    # webcam virtual: Camo, DroidCam, NDI, OBS
# cam = Camara("rtsp://127.0.0.1:8554/iphone", cv2.CAP_FFMPEG)    # Larix -> MediaMTX
# cam = Camara("http://192.168.1.50:4747/video")                  # DroidCam por HTTP

for i in range(6):                              # para saber qué índice es cada cámara
    c = cv2.VideoCapture(i, cv2.CAP_DSHOW)
    if c.isOpened():
        print(i, c.get(cv2.CAP_PROP_FRAME_WIDTH), c.get(cv2.CAP_PROP_FRAME_HEIGHT))
    c.release()
```

Comprobar siempre el tamaño real del fotograma: una webcam virtual puede dar 720p aunque se pidan 1080p.

### 2.3 Solo navegador

- `getUserMedia` solo funciona en HTTPS o en `localhost`; en HTTP, `navigator.mediaDevices` no existe ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)). Desde el iPhone, la IP del portátil no es `localhost`: hace falta HTTPS.
- **Lente:** desde iOS 16.4 Safari lista las cámaras traseras por separado (7 dispositivos en un iPhone 14 Pro) y las etiquetas salen traducidas ([bug 253186](https://bugs.webkit.org/show_bug.cgi?id=253186)). Los `deviceId` cambian entre sesiones ([foro de Apple](https://developer.apple.com/forums/thread/771062)). Solución: un desplegable con todas y elegir a ojo. No usar la cámara «triple» o «dual»: cambia de lente sola ([caso en iOS 18](https://developer.apple.com/forums/thread/776460)).
- **Resolución máxima:** sin comprobar. Probarla con el [probador de AddPipe](https://addpipe.com/webcam-resolution-tester/) en el iPhone.
- La captura se corta si Safari pasa a segundo plano o se bloquea la pantalla ([bug 208516](https://bugs.webkit.org/show_bug.cgi?id=208516)). Safari en primer plano, bloqueo automático en «Nunca» y Wake Lock, que Safari admite desde iOS 16.4 ([caniuse](https://caniuse.com/wake-lock)).

Cómo salvar el HTTPS:

| Vía | Orden | Pega |
|---|---|---|
| Túnel rápido de Cloudflare | `cloudflared tunnel --url http://localhost:8000` da una URL `https://….trycloudflare.com`, sin cuenta ([docs](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/do-more-with-tunnels/trycloudflare/)) | El vídeo sale a internet y vuelve. Sin garantía de servicio. Que pasen los WebSocket, **sin comprobar** |
| `mkcert` | `mkcert 192.168.x.y` y arrancar uvicorn con ese certificado | Hay que instalar la CA en el iPhone: enviarla por AirDrop o correo, instalar el perfil y activar la confianza total ([README](https://github.com/FiloSottile/mkcert)). Todo queda en la red local |
| Tailscale Serve | `tailscale serve 8000` da `https://equipo.red.ts.net` ([docs](https://tailscale.com/kb/1312/serve)) | Pide la app de Tailscale en el iPhone |

Página mínima (sin probar en un iPhone):

```html
<button id="ir">Empezar</button> <select id="cam"></select>
<video id="v" autoplay playsinline muted style="width:100%"></video>
<script>
const v = document.getElementById('v'), sel = document.getElementById('cam'), lienzo = document.createElement('canvas');
let ws, flujo;
async function abrir(id) {
  if (flujo) flujo.getTracks().forEach(t => t.stop());
  const base = { width: { ideal: 1920 }, height: { ideal: 1080 } };
  flujo = await navigator.mediaDevices.getUserMedia({ audio: false,
    video: id ? { ...base, deviceId: { exact: id } } : { ...base, facingMode: { exact: 'environment' } } });
  v.srcObject = flujo;
  const camaras = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'videoinput');
  sel.innerHTML = camaras.map(d => `<option value="${d.deviceId}">${d.label}</option>`).join('');
  if (id) sel.value = id;
}
function enviar() {
  if (ws.readyState === 1 && ws.bufferedAmount < 1e6 && v.videoWidth) {
    lienzo.width = v.videoWidth; lienzo.height = v.videoHeight;
    lienzo.getContext('2d').drawImage(v, 0, 0);
    lienzo.toBlob(b => ws.send(b), 'image/jpeg', 0.8);
  }
  setTimeout(enviar, 100);                       // 10 por segundo
}
document.getElementById('ir').onclick = async () => {
  await abrir();
  ws = new WebSocket(`wss://${location.host}/ws`);
  if (navigator.wakeLock) navigator.wakeLock.request('screen').catch(() => {});
  enviar();
};
sel.onchange = () => abrir(sel.value);
</script>
```

```python
import cv2, numpy as np
from fastapi import FastAPI, WebSocket

app = FastAPI()
ultimo = None                                   # el bucle de YOLO lee de aquí

@app.websocket("/ws")
async def ws(sock: WebSocket):
    global ultimo
    await sock.accept()
    while True:
        datos = await sock.receive_bytes()
        ultimo = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
```

- `fastapi`, `uvicorn` y `websockets` ya están en el `.venv`. Arranque: `uvicorn servidor:app --host 0.0.0.0 --port 8000` (con `mkcert`, añadir `--ssl-keyfile` y `--ssl-certfile`).
- WebRTC con `aiortc`: hay ruedas que valen para 3.14 (`aiortc` 1.17.2 es Python puro; `av` 19.0.2 tiene rueda `abi3` para Windows; [PyPI](https://pypi.org/project/av/#files)) y un [ejemplo de servidor](https://github.com/aiortc/aiortc/tree/main/examples/server). **Sin probar.** WebRTC baja la resolución cuando la red va justa, y eso rompe la lectura de marcadores. Para 6-10 fotogramas por segundo, el JPEG por WebSocket es más simple.

### 2.4 La red del local

- Si el Wi-Fi aísla a los clientes entre sí, no funciona ninguna opción por Wi-Fi ni la IP local. **Sin comprobar** en la oficina de Nova.
- Salidas: cable USB (Camo, DroidCam); zona con cobertura inalámbrica móvil de Windows, con el iPhone conectado al portátil ([Microsoft](https://support.microsoft.com/en-us/windows/use-your-windows-pc-as-a-mobile-hotspot-c89b0fad-72d5-41e8-f7ea-406ad9036b85)); o el túnel, que solo necesita internet en los dos lados.
- USB en Windows pide los controladores de Apple: la app Dispositivos Apple o iTunes ([DroidCam](https://droidcam.app/help/), [Apple](https://support.apple.com/en-us/111785)). Es una instalación en el portátil: hacerla pronto.

### 2.5 Hardware alternativo

- **Webcam USB gran angular (UVC).** Se abre igual, `cv2.VideoCapture(i, cv2.CAP_DSHOW)`, sin apps ni Wi-Fi. Hay modelos de 1080p y 120° desde unos 15-20 USD ([Walmart](https://www.walmart.com/c/kp/wide-angle-webcam)) y una Logitech MeetUp 2 de 4K y 120° por unos 209 USD ([Target](https://www.target.com/s/ultra+wide+webcam)). Son listados de EE. UU.; modelos y precios en España, **sin comprobar**. Solo llega a tiempo de una tienda física.
- **GoPro como webcam.** HERO8 o posterior con la utilidad GoPro Webcam para Windows 10/11, por USB-C, con lente digital ancha, lineal o estrecha ([guía](https://maketecheasier.com/use-gopro-as-webcam-windows-mac)). Resolución de salida y estado de la versión de Windows, **sin comprobar** (la página oficial no cargó). En «ancha» es ojo de pez: calibrar con `cv2.fisheye` (3.4).

### 2.6 Sujetar el móvil en alto

De más a menos recomendable:
1. **Trípode alto o pie de foco** (2-2,8 m) con pinza de móvil, en una esquina, con las patas lastradas y pegado a la pared. Nadie debajo.
2. **Encima de un armario o estantería alta**, con un trípode flexible o una pinza de cuello de cisne.
3. **Barra extensible de suelo a techo** a presión en una esquina, con pinza.
4. **Falso techo de placas:** pinza para el perfil en T con rosca de 1/4" y **siempre** un cable de seguridad a la estructura ([ALZO](https://www.bhphotovideo.com/c/product/1237134-REG/alzo_1928_suspended_ceiling_upright_camera.html), [PanaVise](https://www.bhphotovideo.com/c/product/862032-REG/PANAVISE_863W_T_Bar_Clip_Base_White.html), [pinza de tijera](https://www.bhphotovideo.com/c/product/857311-REG/impact_srp_124_scissor_mount_for_drop.html): el propio vendedor dice que no se use sin cable). No llegan a tiempo; pedir permiso antes de tocar el techo.

Reglas:
- Nada de cinta, ventosas ni imán solo encima de la gente.
- Un segundo punto de sujeción: cordón de la funda a algo fijo.
- El cable de carga, sujeto con bridas para que no tire.
- «No molestar», bloqueo automático en «Nunca», brillo al mínimo, enchufado.

### 2.7 Recomendación

- **Principal: Camo por USB.** Empezar con la gratis (720p, lente 1×) para montar todo el circuito. Con eso, una tarjeta de 12 cm se lee hasta unos 4,8 m. Pagar solo si hace falta la 0,5× o más resolución. Si no convence el precio, DroidCam Pro.
- **Reserva: página en Safari + túnel.** Es además lo que mejor se cuenta en la demo: cualquier móvil viejo hace de cámara abriendo un enlace.
- **Último recurso: vídeo grabado.**

---

## 3. Geometría

### 3.1 Campo de visión real

| Cámara | Dato de Apple | Horizontal | Vertical en 16:9 | Vertical en 4:3 |
|---|---|---|---|---|
| Ultra gran angular (0,5×) | 13 mm, «120°» ([iPhone 17](https://www.apple.com/iphone-17/specs/), [17 Pro](https://support.apple.com/en-us/125090)) | **105°** | 73° | 89° |
| Principal (1×), iPhone 17 | 26 mm | **67°** | 41° | 53° |
| Principal (1×), iPhone 17 Pro | 24 mm | **72°** | 44° | 57° |

- Los 120° de Apple son la **diagonal**: un 13 mm equivalente da 118° de diagonal y 106° de horizontal (`2·atan(mitad_del_sensor / focal)`, con un sensor de 34,6 × 26 mm equivalentes).
- Medido: un iPhone 11 con la 0,5× a 1920×1080 declara 107,8° horizontales, y **105,4°** con la corrección de distorsión puesta ([foro de Apple](https://developer.apple.com/forums/thread/726566); `videoFieldOfView` es el ángulo horizontal según la [documentación](https://developer.apple.com/documentation/avfoundation/avcapturedevice/format/videofieldofview)). La principal de un 13 Pro Max declara 67,1° ([foro](https://developer.apple.com/forums/thread/714978)).
- **Sin comprobar:** el campo que entrega cada app. La estabilización de vídeo recorta en torno a un 10 % ([foro, dato informal](https://developer.apple.com/forums/thread/97353)) y no sé si Camo, DroidCam o Safari la aplican. Medirlo: `HFOV = 2·atan(ancho_visto / (2·distancia))`.

### 3.2 Suelo cubierto desde el techo, mirando abajo

Una cabeza se ve entera si está dentro del encuadre a la altura de la coronilla (1,7 m). Ancho y fondo a esa altura: `2·(techo − 1,7)·tan(FOV/2)`. Con la 0,5×:

| Techo | Cabezas enteras, 16:9 | Cabezas enteras, 4:3 | Suelo que se ve, 16:9 |
|---|---|---|---|
| 2,6 m | 2,4 × 1,3 m (3,1 m²) | 2,4 × 1,8 m (4,2 m²) | 6,8 × 3,8 m |
| 2,8 m | 2,9 × 1,6 m (4,7 m²) | 2,9 × 2,2 m (6,3 m²) | 7,4 × 4,1 m |
| 3,0 m | 3,4 × 1,9 m (6,6 m²) | 3,4 × 2,6 m (8,8 m²) | 7,9 × 4,4 m |
| 3,2 m | 3,9 × 2,2 m (8,7 m²) | 3,9 × 3,0 m (11,7 m²) | 8,4 × 4,7 m |

- Con la principal (1×, 16:9): de 1,2 × 0,7 m (2,6 m) a 2,0 × 1,1 m (3,2 m). No sirve.
- El soporte cuelga 5-15 cm: restarlos al techo. Con gente de 1,85 m, cada lado encoge un 10-17 %.
- De pie en un cóctel se cuentan 0,5-0,9 m² por persona ([guía de aforos](https://help.partyrentalltd.com/how-much-space-will-i-need-for-250-people)): 30-50 personas ocupan 15-45 m².
- **Conclusión:** el techo vale para 3-8 personas apretadas con techo de 3 m o más. Para la comida, no.
- Además, los detectores entrenados con fotos normales fallan con gente vista desde arriba ([RAPiD, CVPR-W 2020](https://openaccess.thecvf.com/content_CVPRW_2020/papers/w38/Duan_RAPiD_Rotation-Aware_People_Detection_in_Overhead_Fisheye_Images_CVPRW_2020_paper.pdf), con ojo de pez). Con YOLO11 y un iPhone, **sin comprobar**: medirlo con `medir_video.py`.

### 3.3 Desde una esquina alta

Cámara a 2,4 m, 0,5× en 16:9, inclinada 31° hacia abajo (el borde de arriba queda 5° por encima del horizonte):
- Ve el suelo desde 1 m de la pared y las cabezas desde 0,3 m. Los 105° horizontales cubren los 90° de la esquina.
- Tamaño en píxeles a distancia `D`: `f × tamaño / D`. Una persona de 1,7 m a 8 m mide 155 px de alto a 1080p (78 px tras reducir a 960).
- **Tapados:** la cabeza de quien está detrás se ve entera si su distancia es al menos `(H − 1,45) / (H − 1,7)` veces la del de delante. Con la cámara a 2,4 m, 1,36 veces; a 3 m, 1,19 veces. La coronilla se ve casi siempre: **seguir cabezas, no pies**.
- La cámara, cuanto más alta, mejor: menos tapados y menos error de posición.

### 3.4 Distorsión

- El iPhone corrige por defecto la distorsión de la 0,5× ([foro de Apple](https://developer.apple.com/forums/thread/741815)), así que la imagen llega casi recta. Que cada app respete esa corrección, **sin comprobar**.
- Prueba de 1 minuto: encuadrar el marco de una puerta pegado al borde de la imagen. Si sale recto, no hay que calibrar y basta la homografía.
- Si sale curvo, calibrar con un tablero de ajedrez (15-20 fotos por todo el encuadre) y corregir **solo los puntos** del tracker, no la imagen:

```python
import cv2, numpy as np
patron = (9, 6)                                              # esquinas interiores del tablero
obj = np.zeros((patron[0] * patron[1], 3), np.float32)
obj[:, :2] = np.mgrid[0:patron[0], 0:patron[1]].T.reshape(-1, 2)
objs, imgs = [], []
for g in grises:                                             # fotos del tablero en gris
    ok, esq = cv2.findChessboardCorners(g, patron)
    if ok:
        objs.append(obj); imgs.append(esq)
err, K, dist, _, _ = cv2.calibrateCamera(objs, imgs, grises[0].shape[::-1], None, None)
rectos = cv2.undistortPoints(puntos.reshape(-1, 1, 2), K, dist, P=K)   # puntos en px -> px sin distorsión
```

- Funciones: `cv2.calibrateCamera`, `cv2.undistortPoints`, y para la imagen entera `cv2.initUndistortRectifyMap` con `cv2.remap` ([calib3d.hpp](https://github.com/opencv/opencv/blob/4.x/modules/calib3d/include/opencv2/calib3d.hpp), [tutorial](https://github.com/opencv/opencv/blob/4.x/doc/py_tutorials/py_calib3d/py_calibration/py_calibration.markdown)).
- Con un ojo de pez de verdad (GoPro en ancho, webcam de 170-180°), usar el modelo `cv2.fisheye`: `cv2.fisheye.calibrate` y `cv2.fisheye.undistortPoints`.
- Todas existen en el OpenCV 5.1.0 instalado (comprobado).

### 3.5 De píxeles a metros con 4 puntos

Marcar 4 puntos en el suelo con cinta, medir sus posiciones en metros y pincharlos en la imagen.

```python
import cv2, numpy as np
px = np.float32([[412, 310], [1508, 298], [1790, 960], [130, 985]])   # los 4 puntos en la imagen
m  = np.float32([[0, 0], [4.0, 0], [4.0, 3.0], [0, 3.0]])             # los mismos en el suelo, en metros
H = cv2.getPerspectiveTransform(px, m)                                # con exactamente 4 puntos
# H, _ = cv2.findHomography(px, m)                                    # con 4 o más (mejor 6-8)

pts = np.float32([[960, 640]]).reshape(-1, 1, 2)
en_metros = cv2.perspectiveTransform(pts, H).reshape(-1, 2)           # -> [[1.99, 1.81]]
```

Ejecutado en el `.venv`: da el resultado de arriba. Funciones en [imgproc.hpp](https://github.com/opencv/opencv/blob/4.x/modules/imgproc/include/opencv2/imgproc.hpp), [calib3d.hpp](https://github.com/opencv/opencv/blob/4.x/modules/calib3d/include/opencv2/calib3d.hpp) y [core.hpp](https://github.com/opencv/opencv/blob/4.x/modules/core/include/opencv2/core.hpp); explicación en el [tutorial de homografía](https://github.com/opencv/opencv/blob/4.x/doc/tutorials/features2d/homography/homography.markdown).

Tres cosas que evitan errores gordos:
- **La homografía vale para el suelo, no para las cabezas.** Un punto a altura `h` aparece más lejos de lo que está. Corrección, con `C` = el punto del suelo bajo la cámara y `H_cam` = su altura:

```python
def suelo_desde_cabeza(xy, C, H_cam, h=1.7):       # xy: la cabeza pasada por la homografía del suelo
    return C + (xy - C) * (H_cam - h) / H_cam
```

- Sin corregir, con la cámara a 2,8 m una cabeza aparece 2,5 veces más lejos de `C` de lo que está.
- Error por no saber la altura de cada uno: `distancia × Δh / (H_cam − h)`. Con la cámara a 2,4 m, a 5 m y con 10 cm de diferencia de altura: 0,7 m. A 3 m de altura: 0,4 m. Para decir «estos dos están hablando» basta; para la zona de registro, ponerla cerca de la cámara.
- Con los pies no hay error, pero se tapan. Usar pies si la caja llega al suelo y cabeza si no.
- **Automático:** poner 4 marcadores ArUco en el suelo en sitios medidos y sacar `px` de `detectMarkers`. Si alguien mueve la cámara, se recalcula sola.
- Si hay que corregir distorsión, primero `undistortPoints` y después la homografía, tanto al calibrar como al usar.

---

## 4. Qué probar primero el sábado por la mañana

En este orden. Cada paso decide el siguiente.

1. **Red (10 min).** ¿El portátil y el iPhone se ven en el Wi-Fi de Nova? Si no, USB o la zona Wi-Fi del portátil. Instalar ya los controladores de Apple si se va por USB.
2. **Captura (20 min).** Camo gratis por USB y el bucle de `cv2.VideoCapture`. Apuntar resolución real, fotogramas por segundo y retardo (cronómetro en pantalla). Si va, probar la 0,5× a 1080p y a 4K.
3. **Dónde va la cámara (20 min).** Dos vídeos de 1 minuto con 5 personas: techo mirando abajo y esquina alta. Pasar `medir_video.py` a los dos. Los números de 3.2 dicen esquina; que lo confirme YOLO.
4. **Campo de visión y distorsión (10 min).** Cinta métrica en el suelo y el marco de una puerta en el borde.
5. **Marcadores (20 min).** Imprimir `DICT_5X5_50`, IDs 0-5, a 6, 8,5 y 12 cm. Grabar a 2, 3 y 5 m: quieto, inclinado 45° y andando. Contar en qué porcentaje de fotogramas sale el ID con `minMarkerPerimeterRate=0.01`. Elegir tamaño con eso, no con mi tabla.
6. **Homografía (15 min).** 4 marcas en el suelo. Poner a una persona en 3 sitios medidos y ver el error con y sin la corrección de altura.
7. **Zona de registro (30 min).** Primero con el panel manual; después, con la tarjeta.
8. **Red de seguridad (5 min).** Un vídeo de 2 minutos a 4K con la 0,5× y la app Cámara, guardado en el portátil, por si el directo falla en la demo.

---

## 5. Lo que queda sin comprobar

- Precio actual de Camo de pago y si su cámara virtual entrega 4K a OpenCV en Windows.
- Safari: nombre exacto de cada lente, resolución máxima y si el WebSocket pasa por el túnel rápido.
- Los umbrales en píxeles con vídeo de verdad. La prueba sintética es el caso bueno: contar con un 20-30 % más de tamaño.
- Cuánto aguanta YOLO11 + ByteTrack con 30-50 personas desde una esquina.
- Tiempo de exposición del iPhone en esa sala (decide si se lee al paso).
- Reflejos al leer un marcador en la pantalla de un móvil.
- Si el Wi-Fi de Nova aísla a los clientes.
- Lente en Larix e Iriun, DroidCam por HTTP en iOS, resolución de la GoPro como webcam, pyzbar y WeChat QR en este portátil.

---

## Anexo. La prueba sintética

- Python 3.14.2, `cv2` 5.1.0, `zxing-cpp` 3.1.1, del `.venv` del proyecto. Intel Core Ultra 7 155H, sin GPU. Guion pasado por la entrada estándar: no se ha creado ningún archivo.
- Imagen: fondo gris con textura suave; marcador con negro 30 y blanco 225, margen blanco de 1,5 celdas; pegado con posición y giro al azar, con sobremuestreo ×4. Después, desenfoque gaussiano de 0,6 px, ruido de desviación 4 y JPEG de calidad 75.
- Tamaños: lienzo de 960×540 con la tasa de perímetro escalada (0,06 equivale al valor por defecto a 1080p; 0,12, a 4K; 0,02, a 0,01 a 1080p). El filtro trabaja en píxeles absolutos, así que el resultado es el mismo que en el fotograma grande.
- Inclinación: giro fuera del plano con proyección en perspectiva. Movimiento: núcleo lineal de la longitud indicada, en dirección al azar.
- QR: generados con `cv2.QRCodeEncoder` (versión 1 con «P07» y versión 3 con una URL de 39 caracteres), margen de 4 módulos, giro de ±15°.
- Cero IDs falsos en todas las tandas, salvo el caso de `polygonalApproxAccuracyRate=0.05`.
- Disponibilidad de ruedas: consultada en la API JSON de PyPI el 12-dic-2026.

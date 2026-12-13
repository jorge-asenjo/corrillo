# Visión: notas

Pieza 2 de `docs/arquitectura.md`. De la Imou a puntos en metros sobre el plano de `app/web/casa.json`, que entran en el servidor por `ws://127.0.0.1:8000/ws/fuente` con el formato de posiciones.

## Cómo se arranca

Desde la raíz, con el portátil en la wifi de la sala (la cámara está en 192.168.68.65) y `IMOU_CODIGO=...` en `.env`:

```
.venv\Scripts\python app\web\servidor.py --camara         # 1. la web, esperando a la cámara
.venv\Scripts\python -m app.vision.vision                 # 2. la visión
```

En la web, **V** pasa a la vista de plano. Opciones de la visión:

- `--web`: lo que ve, en http://localhost:8001/ (la imagen con el plano encima, las cajas y las pistas). Gasta CPU: para la demo, sin él.
- `--registro`: escribe las pistas cada segundo, solo números.
- `--marcas puntos.json`: pinta puntos numerados en la vista, para decirle a alguien dónde ponerse.
- `--cpu`: detectar en la CPU aunque esté OpenVINO.
- `--sin-ws`: sin servidor.

Si el servidor no está, la visión sigue y reintenta cada 3 s. Si la cámara se corta, la vuelve a abrir.

## Qué hace

1. **Imagen** (`fuente.py`): RTSP a 2880×1620, decodificado con la gráfica (HEVC: 25 imágenes/s; sin ella, 9), en un proceso aparte que deja solo la última imagen en memoria compartida. En un hilo no vale: mientras YOLO trabaja el hilo apenas corre, los fotogramas se amontonan y el retraso llegó a 50 s.
2. **Personas** (`vision.py`): YOLO 11n, clase persona, sobre la imagen reducida a 1280 px. En la gráfica Intel con OpenVINO va en unos 50 ms; en la CPU, de 70 a 150. Desde esta esquina, a 2,6 m de altura, las personas se ven enteras, así que se detecta el cuerpo y no la cabeza.
3. **Al suelo** (`geometria.py`): el centro del borde de abajo de la caja (los pies) se lleva al suelo con el modelo de la cámara. Si los pies quedan fuera de la imagen o tapados, se usa lo alto de la cabeza con la altura que se le ha medido a esa pista. Se descarta lo que cae fuera de la zona (de x 0,3 a 11,4 y de y 0,2 a 6,8: sin las mesas de trabajo del fondo).
4. **Seguimiento** (`seguidor.py`): en metros, solo por posición y movimiento (sin apariencia, por lo legal). Una pista nueva sale tras verse 4 veces con confianza media de 0,45. Si alguien queda tapado (pilar, lámpara, otra persona), su pista sigue saliendo quieta donde se le vio hasta 6 s y la recupera si reaparece cerca. Si sale por un borde de la imagen, se borra en 1 s.

**Ritmo medido** (12-dic, 19:10): la cámara entra a 25 imágenes/s y se detecta a unas 20/s. Del fotograma al punto en la web pasan menos de 0,1 s; de la escena real a la web, 1-2 s (lo que tarda la propia cámara). Lo que se ve de más en la pantalla es la figura andando hasta el punto (`gente.js`).

No se guarda vídeo ni fotogramas. La vista de `--web` codifica en memoria y la sirve solo en localhost.

**Modelos** (en `pruebas/modelos/`, fuera del repo): `yolo11n.pt` y su versión para OpenVINO, que se saca una vez con

```
.venv\Scripts\pip install openvino
cd pruebas\modelos && ..\..\.venv\Scripts\python -c "from ultralytics import YOLO; YOLO('yolo11n.pt').export(format='openvino', imgsz=960, half=True)"
```

## Grabar para el montaje

Los `video_*.py` y `grabar.py` son herramientas para montar el vídeo de la presentación. No forman parte del producto, que no guarda vídeo.

`python -m app.vision.grabar` copia el vídeo de la cámara tal cual (HEVC 2880×1620 a 25/s y el audio), sin recomprimir, en trozos de 10 min en `Vídeos\corrillo`, fuera del repo. Unos 0,7 GB por hora. Va por su propia conexión: la visión en directo sigue a la vez. La organización dio permiso el 12-dic; lo que no se use para la presentación, se borra.

## La calibración

`calibracion.json` es el modelo de la cámara: posición, rumbo, picado, giro, focal y barril de la lente. Lo ajusta `python -m app.vision.calibrar` con lo que hay en `puntos.json`:

- Las esquinas de los dos pilares de hormigón, medidas el 12-dic con la app de medir del iPhone: el pilar 8 a 4,56 m de la pared de pavés y a 3,79 m de la de ladrillo; el del fondo, a 3,76 m del pilar 8, en la misma fila. Los pilares miden 40 cm.
- Sus aristas, que tienen que salir verticales.
- Jorge (1,74 m) andando 90 s por la sala: la cabeza tiene que caer encima de los pies a su altura. Esto es lo que fija la lente, que tiene bastante barril (k1 ≈ −0,4).

`python -m app.vision.calibrar andar 1.76 90` graba otra tanda (la caja llega al pelo: 2 cm más que la persona).

**Lo comprobado** (Jorge quieto en cinco sitios, el 12-dic a las 18:52): junto a los dos pilares y en la alfombra, de 20 a 30 cm de error; contra la pared de pavés, unos 40 cm. La altura sale entre 1,75 y 1,80 en toda la sala. La misma pista de punta a punta, pasando por detrás de la lámpara.

**Lo que no cuadra:** para casar con la medida del pilar a la pared de pavés, el ajuste pone la cámara a 1 m de esa pared, no a 15 cm. O esa medida de la app está desviada o la pared no es recta. Como los pilares sí cuadran, el plano se ha ajustado a ellos.

## Siguientes pasos

- Medir la entrada y la pared verde de `casa.json`, que siguen a ojo. Delante del sofá de la pared verde, la cámara pone a Jorge en (10,4 · 2,3), y el plano dibuja ahí la pared en diagonal de la entrada.
- Con mucha gente, los de delante tapan los pies de los de detrás: entonces se sitúan por la cabeza, con más error (unos 40 cm a 8 m).
- Unir las tarjetas (anclajes) a la visión: el servidor ya los acepta por el mismo WebSocket.

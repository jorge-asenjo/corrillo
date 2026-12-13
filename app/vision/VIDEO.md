# Clips de la presentación: estado y cómo seguir (12-dic, 21:45)

Todo lo generado está en `~/corrillo-video` (fuera del repo). El entorno es arm64: `~/corrillo-video/venv` (torch con MPS, ultralytics, av, cv2, scipy). El modelo está en `~/corrillo-video/modelos/yolo11x-pose.pt`.

## Tubería
1. `python -m app.vision.video_detectar VIDEOS ~/corrillo-video/det` (ya está en main). Pasa la imagen entera y dos trozos a resolución completa, a ~0,7 s por fotograma. **Sigue corriendo en segundo plano**: `~/corrillo-video/tmp/detectar_todo.sh`, con su registro en `~/corrillo-video/det/log.txt`, que escribe TODO_HECHO al acabar (hacia las 05:30). Hace primero las ventanas de los clips y después el resto.
2. `python -m app.vision.video_pistas ~/corrillo-video/det ~/corrillo-video/pistas --desde HH:MM:SS --hasta HH:MM:SS --nombre X` → `X.csv` (t, hora, pista, x, y, postura, visto) y `X.npz`.
3. `python -m app.vision.video_montar ~/corrillo-video/pistas/X.npz SALIDA.mp4 --desde .. --hasta .. --casa ~/corrillo-video/casa.json`. Opciones: `[--sin-difuminar] [--fotos HH:MM:SS,...] [--plano-encima] [--preset faster]`. Tarda unos 6 min por clip de 60 s.
4. Revisión: `~/corrillo-video/tmp/fotos_revision.sh CLIP.mp4 CARPETA` saca un fotograma cada 2 s para los revisores.

## Hecho
- Postura de pie / silla / suelo: ajuste por mínimos cuadrados de cabeza, hombros y cadera, con los altos de pie (0,85/0,52) y de sentado (0,70/0,39), medidos en gente real; los tobillos cuando se ven; Viterbi con pruebas amortiguadas.
- Enlace de tramos: húngaro en metros y en imagen. Quien está quieto se reengancha hasta 40 s si reaparece en el mismo sitio. Se quitan las cajas repetidas (misma cabeza) y se recupera a la gente cortada por el borde.
- Suavizado RTS. Sentados: fijos en su mediana. Quien cae fuera de la sala se mete por su rayo.
- `casa.json`: la entrada y la pared verde estaban mal. La versión corregida (pared verde en x = 11,5 desde y = 0,9; sofá, puf y alfombra donde los ve la cámara) está en `~/corrillo-video/casa.json`, generada con `~/corrillo-video/tmp/arreglar_casa.py`. **Falta subirla a casa.json en un commit aparte**: había cambios sin commit de otra persona en ese archivo.
- Clip A (19:46:31-19:47:31, la charla): `~/corrillo-video/clips/A_194631.mp4`, unas 32 personas.
- Clip B (19:52:55-19:53:55, cuando todos se levantan): se estaba renderizando en `clips/B_195255.mp4`.

## Pendiente
- Volver a renderizar A con el aro hueco de «sentado» (el dibujo cambió después del render).
- Revisar A y B fotograma a fotograma: personas sin punto, puntos sin persona, >0,5 m, postura, números cruzados.
- Otros 1-3 clips: 19:49:45-19:50:45 (la mejor cobertura) y la entrada (19:38-19:40) o la salida (19:54-19:56). La grabación pierde el 30-60 % de los fotogramas desde las 19:31 (huecos de 2-4 s): si un rato falla mucho, se cambia por otro. Puede que la tarjeta SD de la Imou tenga la grabación completa.
- Versión larga de los 34 min (`--preset faster`, unas 3 h) y CSV final de todo.
- Error estimado: unos 0,3-0,5 m de cerca y más de 1 m al fondo (x > 9). La calibración solo usa 2 pilares, así que los bordes de la imagen están extrapolados.
- Web como plano: descartada, porque sienta a la gente en el asiento libre más cercano y mueve sus posiciones.
- Al final, borrar lo que no se use de `~/corrillo-video` (avisando antes).

## Revisión del primer render de A (antes de quitar las cajas repetidas)
- El grupo sentado entre los pilares, junto a la silla de oficina, tenía 6-8 números para 3-4 personas. Debería arreglarlo `quitar_repetidas`, pero hay que comprobarlo.
- Un número fantasma que salta de persona en persona y llega a ponerse sobre la lámpara.
- La persona sentada en el suelo abajo a la izquierda (borde) salta 1-2 m y sale de pie.
- Hay 3 personas sin marcar abajo a la izquierda, junto a la cámara, y 2 sentadas contra el pavés a las que no se les ve la etiqueta (ya arreglado: ahora siempre se pone).
- Hay unas 27-28 personas reales y el sistema marcaba entre 31 y 33.

## Prioridad nueva (pedida el 13-dic)
El clip principal no debe ser de la gente sentada, sino de **casi el final, cuando todos se levantan y hablan entre ellos**: hay que ver cómo caminan y cómo se juntan en grupos. Las ventanas son 19:53:10-19:56:00 (detecciones `19-51-05_0120` y siguientes). El clip B (19:52:55) ya está en esa línea; conviene alargarlo o añadir otro de 19:54-19:56.

## Clips de la charla de pie (13-dic)
- `~/corrillo-video/clips/final1_195305.mp4` (19:53:05-19:54:05): todos se levantan, caminan y se juntan en corros.
- `~/corrillo-video/clips/final2_195405.mp4` (19:54:05-19:55:05): siguen los corros y empieza a irse gente.
- Suavizado más fuerte (q = 0,35) y rastro de 6 s: antes los rastros zigzagueaban.
- Falta revisarlos fotograma a fotograma. La detección de 19:55-19:57 está en marcha (`det/log2.txt`).

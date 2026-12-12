# Web de la demo: notas

Carril D de `arquitectura.md`: lo que ve el jurado. La sala en vivo, la pantalla del móvil al salir, la del organizador y el servidor que las alimenta.

## Cómo se arranca

Desde la raíz, con Python 3.12 o más nuevo (con 3.7 el simulador no arranca):

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip
.venv/bin/python app/web/servidor.py             # Windows: .venv\Scripts\python app\web\servidor.py
```

Si falta `posiciones.jsonl`, el servidor la genera al arrancar (menos de un minuto). Imprime las tres direcciones:

| Pantalla | Dirección | Tecla |
|---|---|---|
| Sala (proyector, 1920×1080) | `http://localhost:8000/` | 1 |
| Al salir, la de Ignacio dentro de un móvil | `/movil?p=R066&marco=1` | 2 |
| Organizador | `/organizador` | 3 |
| La del móvil de verdad (la abre el QR de la sala) | `http://<IP del portátil>:8000/movil?p=R066` | |

En la sala: **espacio** pausa, **R** vuelve a las 19:00, **+ / −** cambia la velocidad, **V** pasa al plano y **C** enseña la casa entera. Opciones del servidor: `--vel 50` (por defecto: la hora en 72 s), `--vel 1` (tiempo real), `--puerto 8000` y `--camara`.

Para seguir a otra pareja: `/?a=R066&b=R051`. Para el resumen de otra persona: `/movil?p=R004`.

## La vista de la sala

Por defecto, isométrica (`iso.js`, canvas 2D sin librerías ni imágenes). Es la Nova House, dibujada a partir del plano de `casa.json`. Se mira desde la esquina de la tele hacia la puerta, así que al fondo quedan la pared de pavés con su zócalo de ladrillo, la entrada (con la marca de Nova en el cristal) y la pared verde con su rótulo. Las paredes de delante (la de ladrillo de las ventanas negras y la de la tele) se cortan bajas para ver dentro. Están los pilares de hormigón con su número pintado, el pilar blanco, los conductos de chapa, las lámparas negras, los sofás, las sillas mariposa, la butaca de retales y la mesa de la comida con las paellas, que va donde el simulador pone la barra.

La tecla **C** cambia entre la zona de entrada y la casa entera (mesas de trabajo, patio, baños, comedor, cocina y salas); con `/?encuadre=casa` arranca con la casa entera. De la mitad del fondo solo hay fotos sueltas, así que su reparto es aproximado.

Cada persona con nombre es una figura cuyo aspecto sale del kit: `genero`, `edad_rango` (canas desde 45), `seniority` (chaqueta para mánager, dirección y C-level) y `area` (color de la ropa). Piel, pelo y pantalón salen de un sorteo fijo por persona. Quien no tiene nombre es una silueta gris sin cara ni etiqueta. Mira al centro de su corrillo, anda cuando se mueve y gesticula de vez en cuando. Ignacio y Andrés llevan nombre, puesto y empresa (la empresa no sale si la persona es «discreta»).

La tecla **V** cambia a la vista en plano (`plano.js`), que es más fría pero se lee mejor: el mismo plano visto desde arriba, con el origen, la cámara y lo que ve. Con `/?vista=plano` arranca en plano. Los datos de las figuras salen de `/api/figuras` y el plano, de `/api/sala`.

Cada mueble, pilar y trozo de pared se pinta una sola vez en su propio lienzo; en cada fotograma solo se copian, ordenados de atrás hacia delante junto con la gente.

## El plano de la Nova House

Todo está en `app/web/casa.json`, en metros. Es el único sitio con medidas: el servidor lo usa para colocar la noche simulada y la web para dibujar. La visión puede leer el mismo archivo.

- **Origen:** la esquina interior donde se juntan la pared de pavés y la pared de ladrillo de las ventanas negras (la del sofá gris), a ras de suelo.
- **Eje x:** a lo largo de la pared de pavés, hacia la puerta.
- **Eje y:** a lo largo de la pared de ladrillo, hacia la tele.
- **Eje z:** hacia arriba.

Un punto `{"x": 2.31, "y": 1.08}` está a 2,31 m de la pared de ladrillo y a 1,08 m de la de pavés. **La cámara tiene que mandar sus posiciones en este sistema.** El servidor no las toca.

Lo principal, tal como está ahora en el archivo:

| Qué | Dónde (m) |
|---|---|
| Pared de pavés | y = 0, de x = 0 a x = 8,1 |
| Ventanas de pavés | x de 1,97 a 2,97 (5 bloques) y de 5,41 a 6,61 (6 bloques); alféizar a 1,35 |
| Entrada (pared en diagonal) | de (8,1 · 0) a (11,5 · 2,8); la puerta, en sus primeros 2 m |
| Pared verde | x = 11,5, de y = 2,8 a y = 5,6 |
| Pared de ladrillo de las ventanas negras | x = 0, de y = 0 a y = 7,4 |
| Pared de la tele | y = 7,4, de x = 0 a x = 4,4 |
| Pilar 8 | centro en (4,4 · 3,7) |
| Pilar de hormigón de delante de la puerta | centro en (8,6 · 3,7) |
| Pilar blanco | centro en (8,6 · 7,4) |
| Pilares 19, 20, 21 y 24 | x = 8,6; y = 11,1, 14,8, 18,5 y 22,2 |
| Techo | 3,9 |

Los pilares miden 0,45 m de lado.

### Qué está medido y qué no

**Nada está medido con cinta todavía.** Las medidas salen de las fotos, usando los bloques de pavés (20 cm) como regla, y del plano a mano. La zona de entrada puede tener un error de medio metro; el fondo de la casa, más. Para corregir una medida se cambia el número en `casa.json` y se recarga la página; no hay que tocar código.

Lo que conviene medir, por orden:

1. Pared de pavés: de la esquina del origen al pilar de hormigón de junto a la puerta (ahora, 8 m).
2. Pared de ladrillo: de la esquina del origen a la pared de la tele (7,4 m).
3. De la pared de ladrillo a la pared verde, en línea recta pasando por el pilar 8 (11,5 m).
4. Del pilar 8 a la pared de ladrillo (4,4 m), a la de pavés (3,7 m) y al pilar de delante de la puerta (4,2 m).
5. Largo total, de la pared de pavés a la del fondo (24 m, a ojo).
6. Techo (3,9 m).

### La cámara

Propuesta, apuntada en `casa.json` → `camara` y dibujada en el plano (tecla V): en la pared blanca del cuadro eléctrico, 1,4 m a la izquierda de la pared verde según se mira, a 3,3 m de alto. Posición (11,36 · 7,0 · 3,3), mirando hacia la esquina del origen.

- `rumbo`: 214°, medido en el suelo desde el eje x hacia el eje y. `picado`: 28° hacia abajo. `fov`: 73° en horizontal (unos 45° en vertical con 2880×1620).
- Desde ahí ve la puerta de frente (a 6,5 m, dentro de los 8 m a los que se leen las tarjetas), la zona de sofás entera y la pared de la tele. No ve la franja pegada a la pared verde, que le queda debajo.
- Si se pone en otro sitio, se cambian esos números y el plano enseña lo que ve.

Para calibrar hacen falta puntos del suelo con coordenadas conocidas. En `casa.json` → `referencias` van siete, todos esquinas de la base de un pilar, que se ven desde la cámara y no se mueven. Dependen de las medidas de arriba: si cambia la posición de un pilar, cambian con él.

### La noche simulada dentro de la casa

La noche vive en su zona de 10 × 6 m. `casa.json` → `evento` dice dónde va: ocupa de x = 0,5 a 10,5 y de y = 1,2 a 7,2, es decir, toda la zona de sofás, que es donde se hace el networking.

```
x_casa = 10,5 − x_simulador
y_casa = 1,2 + y_simulador
```

Es un giro y un traslado, así que las distancias entre personas no cambian. La puerta del simulador cae en (10,15 · 4,2), delante de la pared verde, a unos 3,5 m de la puerta de verdad. La barra cae bajo la tele, y ahí está la mesa de la comida.

**La noche no se ha vuelto a generar.** El detector recibe las posiciones originales, así que los encuentros, las recomendaciones y el número son los mismos, e Ignacio y Andrés siguen sin coincidir. El cambio de coordenadas se hace al mandar los puntos a la web (`a_casa` en `servidor.py`) y solo con la noche simulada.

Solo para el dibujo, y solo con la noche simulada: a quien caería dentro de un pilar se le aparta a su alrededor, y nadie queda al otro lado de la pared de la entrada. Se mueve más de 2 cm el 10 % de las posiciones y más de 15 cm el 5 %; el máximo es medio metro. Con la cámara no se aparta a nadie.

Las fotos de la casa no están en el repo, porque sale gente. Todo lo que se ve está dibujado con código.

## La cámara

Todo pasa por `/ws/fuente`. Las posiciones van en metros sobre el plano de la casa (ver arriba). Cualquier programa puede abrir ese WebSocket y mandar un JSON por mensaje, con el formato de posiciones o de anclajes de `arquitectura.md`. En cuanto llega el primero, la reproducción se para y el detector arranca de cero con lo que llega. Con `--camara` el servidor no reproduce nada y espera. La web no cambia.

```python
import json, websockets   # en app/vision
async with websockets.connect("ws://localhost:8000/ws/fuente") as ws:
    await ws.send(json.dumps({"t": t, "fuente": "camara", "puntos": [...]}))
    await ws.send(json.dumps({"t": t, "pista": 17, "persona": "R066", "origen": "qr"}))
```

## Qué hace el servidor

- Lee `posiciones.jsonl` y `anclajes.jsonl`, los mezcla por tiempo y los pasa por `Detector` (modo «seguido») al ritmo elegido.
- 12 veces por segundo manda a la web los puntos, los corrillos del momento y los minutos que llevan juntos los dos que se siguen. La web interpola entre fotos, así que el movimiento es continuo.
- Nombre solo si la pista tiene anclaje (`det.nombre`); el resto va sin `persona` y se dibuja como un círculo vacío.
- Los textos y cifras del móvil y del organizador se leen de los JSON al pedirlos. Si el motor se vuelve a pasar, basta con recargar la página.

En `detector.py` he añadido solo lectura: `self.ultimo` (grupo de cada pista en el último paso) y `corrillos_ahora()`. Lo que ya hacía no cambia.

## Lo que hay que saber antes de la demo

- **La noche depende de la máquina.** Con numpy 2.5 y scipy 1.18 (este Mac), `ejecutar.py` con la semilla 7 da otra noche que la del repo: 415 encuentros en vez de 397, y el detector sí junta a Ignacio y Andrés (309 s al principio). En la noche del repo, no. **Para la demo, usar el `posiciones.jsonl` del portátil de Jorge**, el que corresponde a `encuentros.json` y a la pasada del motor. Así la sala y el móvil cuentan la misma historia.
- El servidor no guarda nada: ni trayectorias ni fotos.
- `requirements.txt`: añadidos `websockets` (para el WebSocket de uvicorn) y `qrcode` (el QR de la sala, en SVG, sin imágenes).
- Si el QR de la sala sale roto, falta `qrcode` en el entorno: `pip install -r requirements.txt`.
- El QR apunta a la IP de la wifi del portátil. Si la wifi de Nova aísla a los clientes, el iPhone no llega: se usa la zona con cobertura del portátil, como con la cámara.

## Lo que falta de otras carpetas

- **Motor:** `resumenes.json` trae `coincidiste` pero no el porqué de cada «ya os conocíais». No hace falta para la demo.
- **Motor:** el número de «nuevas» y «ya conocías» del móvil lo cuento con `coincidiste[].ya_os_conociais`. Si `personas_nuevas` y `personas_conocidas` dicen lo mismo, mejor leer esos campos.
- **Simulador:** dejar escrita la versión de numpy y scipy con la que se generó la noche del repo, o subir un `posiciones.jsonl.gz` (unos 5 MB), para que todos reproduzcan la misma.
- **Organizador:** las dos cifras de cómo es un corrillo (duración mediana y tamaño) salen de `cifras.json` → `evento`, que es la verdad del simulador. Con la cámara habría que sacarlas del detector.

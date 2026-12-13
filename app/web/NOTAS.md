# Web de la demo: notas

Pieza 6 de `docs/arquitectura.md`: la sala en vivo, la pantalla del móvil al salir, la del organizador y el servidor que las alimenta.

## Cómo se arranca

Desde la raíz, con Python 3.12 o más nuevo (con 3.7 el simulador no arranca):

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip
.venv/bin/python app/web/servidor.py             # Windows: .venv\Scripts\python app\web\servidor.py
```

Si falta `posiciones.jsonl`, el servidor la genera al arrancar (menos de un minuto). Antes de abrir el puerto prepara la noche (los saltos en el tiempo y el mapa de calor): «Preparando la noche…» y, a los 25-35 s, «Noche lista en N s». Hasta entonces no responde, así que el día de la demo se arranca unos minutos antes y no se reinicia. Imprime las tres direcciones:

| Pantalla | Dirección | Tecla |
|---|---|---|
| Sala (proyector, 1920×1080) | `http://localhost:8000/` | 1 |
| Al salir, la de Ignacio dentro de un móvil | `/movil?p=R066&marco=1` | 2 |
| Organizador | `/organizador` | 3 |
| La del móvil de verdad (la abre el QR de la sala) | `http://<IP del portátil>:8000/movil?p=R066` | |

En la sala: **D** convierte a las personas en datos (y otra vez D, al revés), **N** pasa a la vista real de la casa (y vuelve), **A** enciende o apaga la cámara de cine, **espacio** pausa, **R** vuelve a las 19:00, **+ / −** cambia la velocidad, **V** pasa al plano, **C** enseña la casa entera y **F** enseña el medidor de fluidez. **Con el ratón:** arrastrar mueve el mapa, la rueda (o pellizcar en el trackpad) acerca hacia donde está el ratón, arrastrar con el botón derecho (o con mayúsculas) gira la cámara y el doble clic vuelve al encuadre. V y C también lo devuelven todo a su sitio, y arrastrar para la cámara de cine. Con `/?estilo=real` la sala arranca en la vista real, con `/?cine=1` arranca con la cámara de cine, con `/?modo=datos` arranca ya en datos y con `/?gl=no`, sin WebGL. Opciones del servidor: `--vel 50` (por defecto: la hora en 72 s), `--vel 1` (tiempo real), `--puerto 8000` y `--camara`.

Para seguir a otra pareja: `/?a=R066&b=R051`. Para el resumen de otra persona: `/movil?p=R004`.

**Aviso en directo** (`app/aviso/NOTAS.md`): **S** lo enciende o lo apaga (al encenderlo, la noche vuelve a las 19:00) y **L** pregunta a Claude ahora mismo, con la sala de ese instante (necesita red). Encendido, abajo a la izquierda sale lo que le llega al móvil a quien lleva un rato solo, por qué, lo que costó y si sale de lo grabado. A las 19:36 le llega a Andrés el aviso de Ignacio. Apagado, la sala queda como estaba. También `servidor.py --avisos`.

## La vista de la sala

### En la demo, en este orden

0. **Antes de empezar,** con la sala en el proyector: **N** (vista real) y **A** (cámara de cine). Mientras se presenta el problema, la sala gira sola, despacio.
1. **Abrir la sala** (`/`). La gente sale como personas: piel, pelo y ropa (de color según su área en el kit, con chaqueta si es mánager o más). Arriba a la izquierda: «Lo que ve la cámara». Dejar que se vea un momento cómo se mueven y se juntan.
2. **D.** (Si la cámara de cine está en marcha, se puede dejar: el escaneo se ve igual. Para C y V conviene pararla con **A**.) La cámara de la esquina se enciende, abre sus cuatro rayos y una onda sale de ella y recorre la sala. A cada persona que toca, una franja de luz la recorre de la cabeza a los pies y la deja en lo que se guarda: una figura de luz, un punto en el suelo y, un momento, sus coordenadas («x 4,21 · y 3,80»). El rótulo cambia a «Lo que se guarda: un punto por persona… Ni caras ni imágenes». Después aparecen los corrillos y las líneas entre quienes coinciden. Unos 6 s en total.
3. **Contar a Ignacio y Andrés** (siempre marcados, Ignacio en blanco y Andrés en rojo, el rojo de «lo que faltó») mientras la noche avanza.
4. **C.** La cámara se aleja hasta la casa entera en un plano de 2,4 s. **C** otra vez para volver.
5. **V.** Vista desde arriba (1,7 s). Otra **V** para volver.
6. **2** (pantalla de Ignacio al salir) y **3** (organizador).

Si hace falta repetirlo, otra **D** devuelve la piel a todos con la misma onda, y **R** vuelve a las 19:00.

### Lo que se ve

Es el panel de un sistema de visión: la Nova House en líneas de luz sobre el azul de Prusia de la marca Vision Network, dibujada a partir de `casa.json` (`escena.js`, la casa en WebGL con `casa3d.js` y lo demás en canvas 2D, sin librerías ni imágenes). Se mira desde la esquina de la tele hacia la puerta, así que al fondo quedan la pared de pavés, la entrada (con la marca de Nova) y la pared verde. Las paredes que quedarían delante se bajan para ver dentro.

Cada efecto dice algo:

- **Figura blanca:** persona con nombre. **Gris tenue:** pista sin nombre, sin etiqueta. **Blanco intenso (Ignacio) y rojo (Andrés):** los dos que se siguen, con nombre, puesto y empresa (la empresa no sale si la persona es «discreta»), un aro en el suelo y su recorrido de los últimos 7 minutos de la noche.
- **Disco en el suelo y marca corta:** dónde está cada uno y hacia dónde mira.
- **Estela corta:** está andando (dura 1,1 s).
- **Mancha blanca:** un corrillo. **Línea entre dos:** están en el mismo corrillo. Va de puntos hasta que llevan 60 s, que es cuando el detector lo cuenta como encuentro; después es continua, y más viva y gruesa hasta los 8 minutos.

Los nombres salen de `/api/figuras` y el plano, de `/api/sala`.

### El movimiento (`gente.js`)

Los datos llegan 12 veces por segundo y a ×50 van a saltos. La pantalla no pinta el dato: cada persona anda hasta él. Solo cambia el dibujo; el detector y las cifras no se enteran.

- Paso real: de 1 a 1,4 m/s según la persona, acelera a 1,3 m/s² y frena a 1,9. Gira como mucho 3,8 rad/s y mira hacia donde va; parada en un corrillo, mira a su centro.
- Rodea paredes, pilares y muebles (ruta por una malla de 20 cm sacada de `casa.json`, que respeta las puertas) y esquiva a los demás. Si aun así se queda atascada 6 s, se apaga y aparece en su sitio.
- El dato tiembla 10 cm; el sitio al que va es su media, así que parada no vibra. Tampoco se congela: cambia el peso de pierna, respira y gesticula de vez en cuando.
- A ×50 la gente va por detrás del dato (1,3 m de media) y anda más de la mitad del tiempo, porque en un segundo de pantalla pasan 50 de la noche. Con **−** se baja la velocidad y se ve más natural. Por encima de ×60 andan más deprisa, en proporción.
- Con la cámara funciona igual, a velocidad real; quien va con retraso aprieta el paso, hasta 1,8 veces.

Comprobado con la noche entera a ×50: nadie pasa de 1,4 m/s, ningún salto de posición y nadie dentro de un mueble o un pilar.

### La cámara de la escena

Es una sola escena en 3D con una cámara que se mueve. **V** la sube y la gira hasta quedar cenital mientras la perspectiva se aplana, en 1,3 s; al volver, lo contrario. **C** la aleja hasta la casa entera (mesas de trabajo, patio, baños, comedor, cocina y salas) o la acerca a la zona de entrada, igual de seguido. Nunca hay corte. Con `/?vista=plano` arranca en plano y con `/?encuadre=casa`, con la casa entera. En plano salen además los rótulos y el origen. De la mitad del fondo solo hay fotos sueltas, así que su reparto es aproximado.

### La vista real (tecla N)

La misma casa, con sus colores, en vez del panel de líneas de luz. En 1,4 s pasan a sus colores:
- **Paredes:** opacas y del color de su material en `casa.json` (blanco, ladrillo, verde, azulejo), con rodapié y algo más oscuras según hacia dónde miran.
- **Ventanas y pavés:** de cristal.
- **La tele, en negro, y la puerta de Nova:** con su marca.
- **Suelos:** hormigón con juntas, el damero de baldosas y el patio, con la luz de las lámparas en el suelo.
- **Alfombras:** de color.
- **Muebles:** macizos y con su sombra (los sofás de tela, la madera de mesas y bancos, los pilares de hormigón).

Además:
- **La luz sigue la hora de la noche.** A las 19:00 entra el atardecer por las ventanas y el pavés, en naranja. A las 20:00 el cristal es azul de noche, la sala está más oscura y las lámparas del techo están encendidas, con su luz en el suelo.
- **Sombras.** Cada mueble y cada pilar echa una sombra en diagonal, más larga cuanto más alto es, y donde la pared toca el suelo hay menos luz.
- **Puestos de trabajo.** En los bancos, cada silla tiene delante su monitor (con pie, base y pantalla encendida de un color distinto), su teclado y su ratón. En las mesas de reuniones, algunos portátiles abiertos.
- **La gente se sienta.** Quien se queda quieto más de un segundo junto a un asiento libre (sofá, sillón, silla, puf, silla mariposa o silla de escritorio) se sienta en él: caderas en el asiento, rodillas delante y pies en el suelo. En un escritorio, con las manos en el teclado; en un sofá, algo echado hacia atrás y con las manos en las piernas. Si echa a andar, se levanta. Así nadie queda dibujado encima de un sofá. Es solo el dibujo: el punto de cada persona, los corrillos y las cifras siguen saliendo de su posición real.
- **Cocina, comedor y baños, sacados de 6 fotos y 4 vídeos del sitio** (12-dic):
  - **Cocina.** Suelo de hormigón pulido y dos lámparas industriales negras. Al fondo, una L de muebles blancos de cajones con encimera de madera y azulejo blanco de metro hasta 1,6 m. Encima, dos microondas, la cafetera negra con pantalla, la vinoteca, el hervidor y el fregadero con su grifo. Después vienen las dos neveras de acero y la puerta del pasillo de los baños, abierta y con el cartel verde de SALIDA. Contra el tabique, el bidón azul, el cubo de pedal y las bolsas. En la pared de enfrente, la barra de madera con cuatro taburetes de metal, la tira de bombillas de filamento encima y el extintor.
  - **Comedor.** La pared de ladrillo visto y el conducto de chapa por el techo, que sigue hasta la cocina. Una mesa larga de fresno (dos juntas) con ocho sillas amarillas, la estantería metálica con libros y botiquín, y la cristalera de perfil negro sobre un murete blanco, que da al pasillo.
  - **Pasillo de los baños.** Baldosa pequeña de cemento en damero gris claro y gris pardo, y paredes blancas hasta el techo. Va de la puerta de la cocina a la corredera blanca entreabierta del almacén (dentro, una estantería con cajas). A un lado, las puertas de los dos aseos; al otro, el arco del cartel de «sin salida», que da a las mesas y a la cabina de fieltro gris.
  - **Aseos.** Inodoro blanco cuadrado con cisterna, encimera de madera con lavabo y, en uno, el carrito blanco de cajones.
  - **Distribución.** Es la de las fotos, salvo un punto. En el sitio, el pasillo sale de lado desde la cocina y el ladrillo y la barra quedan del lado contrario a como están en `casa.json`. Para no mover la pared este ni las mesas de trabajo, aquí el pasillo baja junto al comedor hasta los aseos. Si alguien lo mide, basta con cambiar `casa.json`.
  - **Dibujo.** Las paredes interiores van de forma que en la vista de siempre se bajen, porque los muebles se pintan encima de las paredes. Los pasos abiertos (`paso`) ya no se rellenan de pared. Las cristaleras llevan sus montantes negros y, con `base`, el murete. Los conductos con `"real": true` se ven en la vista real.
  - Las paredes de la vista real tienen grosor, así que desde arriba se leen como en un plano.
- **Detalle.** Sillas con asiento y respaldo, cojines en los sofás, las paelleras con arroz en la mesa de la comida, la mesa redonda, el puf y las sillas mariposa. La pared verde es un jardín vertical con hojas, y el ladrillo lleva juntas.

Funciona con C y con V, y se puede combinar con D: la gente sigue igual. Las paredes y los muebles se pintan de atrás hacia delante, con las caras que dan a la cámara, en la misma capa WebGL. La casa se repinta cuando se mueve la cámara y 30 veces a lo largo de la noche, para seguir la luz.

### La cámara de cine (tecla A)

La cámara se balancea sola alrededor de la vista, unos 40° a cada lado y algo arriba y abajo, con una vuelta cada 46 s. Arranca y para poco a poco (2,5 s). Se suma a la cámara de siempre, así que C, V y D siguen funcionando con ella en marcha. En la vista desde arriba se queda quieta.

**Medido** en un Mac con pantalla de 120 Hz, a 1920×1080, con la vista real, la gente sentada y los puestos de trabajo:
- Con la cámara quieta: 120 fps, 0 saltos en 360 fotogramas y 0,5 ms de JavaScript por fotograma.
- Con la cámara de cine, y durante C con ella en marcha: 120 fps, con 0-2 saltos en 360 fotogramas y unos 3 ms de JavaScript por fotograma.

Con la cocina, el comedor y los baños nuevos (12-dic) se midió en Chrome sin ventana, a 1920×1080 y 60 Hz, contra la versión anterior servida aparte. JavaScript por fotograma, en mediana, con la vista real:

| | Antes | Ahora |
|---|---|---|
| Durante C | 3,3-3,6 ms | 3,0-3,3 ms |
| Con la cámara de cine | 3,1-3,4 ms | 3,1-3,3 ms |
| Con la cámara quieta | 0,3-0,6 ms | 0,3-0,6 ms |

En los dos casos, 60 fps y sin saltos durante C y V. No ha subido porque:
- Las caras de cuatro lados se triangulan directamente (`casa3d.js`).
- El damero va en un solo relleno, y de lejos o fuera de la pantalla no se dibuja baldosa a baldosa.
- Lo que no toca el suelo y lo muy fino (patas, postes, libros, lo de encima de las mesas) no echa sombra.

En el portátil de la demo y con el proyector, sin medir todavía (se mide con **F**).

### De personas a datos (tecla D)

- Las personas no salen de ninguna imagen ni foto: el aspecto lo ponen el kit (género, edad, área y cargo, de `/api/figuras`) y un sorteo fijo por persona. Sin cara. Quien no tiene nombre también sale como persona, porque la cámara lo ve, y después como figura gris sin etiqueta.
- La cámara es la de `casa.json` → `camara`: posición, rumbo, picado y ángulos de visión. De ahí salen los cuatro rayos de las esquinas de la imagen y el suelo que ve (del borde de abajo de la imagen hacia fuera; el de arriba queda sobre el horizonte, así que los lados siguen hasta 14 m). Ese suelo queda marcado siempre, a media luz. El cuerpo de la cámara se dibuja en su sitio, apuntando adonde apunta.
- La onda avanza a 4,4 m/s desde la cámara. El escaneo de cada uno dura 0,8 s. Mientras dura la onda, la tecla D no hace nada (no se puede cortar a medias).
- Antes del escaneo no se ve nada de lo que calcula el sistema (corrillos, líneas, marcas en el suelo, nombres pequeños): aparece en cada persona cuando ya es dato. Los dos que se siguen llevan su nombre y su aro siempre.
- Solo cambia el dibujo: el servidor, el detector y las cifras no se enteran.

### Rendimiento

**La casa va en WebGL** (`casa3d.js`). En canvas 2D, cada línea es una orden de dibujo y la casa tiene miles: con la cámara quieta se copiaba de una imagen, pero en cada fotograma de una transición había que trazarla entera, y en el portátil de la demo eso la bajaba a unos 60 fps (los tirones de C). Ahora se dibuja con el mismo código sobre un «grabador» con la interfaz de un contexto 2D: cada línea son dos triángulos, cada relleno los suyos, y todo va a la tarjeta gráfica de una vez. Los textos de la casa se repintan en el lienzo 2D. Con la cámara quieta no se repinta. Si el navegador no tiene WebGL, se usa el camino de antes (canvas 2D con `#brillo`), y lo mismo con `/?gl=no`.

**Además, el encuadre ya no da saltos.** Al alejarse, las paredes entraban o salían de golpe de la cuenta del encuadre y la escala saltaba. Ahora lo que queda fuera cuenta menos cuanto más fuera está. Las transiciones van con una curva de quinto grado (sin acelerones al empezar ni al acabar) y al ritmo del reloj de `requestAnimationFrame`.

**Medido** en un Mac con pantalla de 120 Hz, a 1920×1080 y con las 48 personas. JavaScript tarda por fotograma 0,4-1 ms de mediana y menos de 3,5 ms en el peor caso, también durante C, V y D. La mediana entre fotogramas es de 8,3 ms (120 fps) en todos los casos. Con la casa entera quieta, el medidor marca 120 fps, con un percentil 95 de 9,3 ms y 1 salto de 360 fotogramas. En esta máquina la versión anterior también iba a 120 fps; la diferencia de la de WebGL está en los equipos con menos tarjeta gráfica, como el portátil de la demo. **En el portátil de la demo y con el proyector, sin medir todavía.** Para medirlo, pulsar **F** y lanzar C, V y D. Se ven los fps, el percentil 95 del tiempo entre fotogramas y los saltos (fotogramas que tardan más de 1,5 veces lo normal) de los últimos 3 s.

Lo que sigue valiendo para lo que se pinta en 2D (la gente, los corrillos y el efecto):

- Cada línea va en su propio trazo (`linea()`). Un camino con cientos de tramos largos baja a 8 fps.
- Lo que se mueve se pinta con líneas rectas, círculos y rectángulos, que cuestan 1 µs cada uno. Un polígono relleno o un extremo redondeado cuestan 8.
- Sin WebGL, la casa se pinta una vez en un lienzo aparte y se copia mientras la cámara está quieta, y el resplandor de la sala es un segundo lienzo a un cuarto de tamaño, que el CSS desenfoca y suma encima (`#brillo`). Se pinta una vez, con la cámara quieta, y se apaga durante las transiciones. Pintarlo en cada fotograma, o copiar un lienzo en otro, cuesta más que la escena entera. El de la gente son trazos anchos y tenues debajo de cada figura.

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

Puesta el 12-dic, apuntada en `casa.json` → `camara` y dibujada en el plano (tecla V): en la esquina del origen, la del pavés con el ladrillo de las ventanas negras, colgada del tubo de la esquina a unos 2,62 m. Posición (0,15 · 0,15 · 2,62), mirando hacia la pared verde.

- `rumbo`: 30° y `picado`: 18°, sacados de la imagen real con los pilares 8 y de la puerta (dan 16-20°: las medidas del plano son a ojo). `fov`: 73° en horizontal y unos 45° en vertical, a 2880×1620.
- Ve el suelo central entero, la entrada y la pared verde. La lámpara negra que cuelga delante tapa la zona del sofá de NOVA, y el pilar 8 lo que queda justo detrás de él. A 2,62 m, con mucha gente, los de delante tapan a los de detrás.
- No se mueve desde el portátil: acepta las órdenes de ONVIF y no hace nada. Se apunta con la app Imou Life. `pruebas/camara.py` la encuentra en la red y enseña la imagen.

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

Todo pasa por `/ws/fuente`. Las posiciones van en metros sobre el plano de la casa (ver arriba). Cualquier programa puede abrir ese WebSocket y mandar un JSON por mensaje, con el formato de posiciones o de anclajes de `docs/arquitectura.md`. En cuanto llega el primero, la reproducción se para y el detector arranca de cero con lo que llega. Con `--camara` el servidor no reproduce nada y espera. La web no cambia.

```python
import json, websockets   # en app/vision
async with websockets.connect("ws://localhost:8000/ws/fuente") as ws:
    await ws.send(json.dumps({"t": t, "fuente": "camara", "puntos": [...]}))
    await ws.send(json.dumps({"t": t, "pista": 17, "persona": "R066", "origen": "qr"}))
```

### Los encuentros de la cámara, para el motor

Con la cámara, el servidor guarda cada 10 s, y al pararlo con Ctrl+C, los encuentros de lo que lleva visto en `app/web/salida/encuentros_camara.json`, con el mismo formato que `app/simulador/salida/encuentros.json`. Para sacar el «te faltó conocer» de lo que ha pasado en directo:

```
python -m app.motor todo --encuentros app/web/salida/encuentros_camara.json
```

- Solo salen parejas de personas que han enseñado su tarjeta, con sus segundos juntos, las veces y el tamaño del corrillo. Ni posiciones ni trayectorias.
- Los ratos que siguen abiertos se cuentan sin cerrarlos, así que guardar a mitad de la noche no cambia lo que sale al final.
- Comprobado mandando por `/ws/fuente` los primeros 20 minutos de la noche simulada: los 157 encuentros guardados son idénticos a los de `detectar()` sobre los mismos mensajes.
- `app/web/salida/` no va a git: lleva datos de gente de verdad.
- El motor solo recomienda entre personas que tiene en `perfiles.json`. La gente de la prueba en directo necesita su perfil.

## Qué hace el servidor

- Lee `posiciones.jsonl` y `anclajes.jsonl`, los mezcla por tiempo y los pasa por `Detector` (modo «seguido») al ritmo elegido.
- 12 veces por segundo manda a la web los puntos, los corrillos del momento y los minutos que llevan juntos los dos que se siguen. La web no pinta esas fotos tal cual: cada persona anda hasta su sitio (ver «El movimiento»).
- Nombre solo si la pista tiene anclaje (`det.nombre`); el resto va sin `persona` y se dibuja como una figura gris sin etiqueta.
- Los textos y cifras del móvil y del organizador se leen de los JSON al pedirlos. Si el motor se vuelve a pasar, basta con recargar la página.

En `detector.py` he añadido solo lectura: `self.ultimo` (grupo de cada pista en el último paso) y `corrillos_ahora()`. Lo que ya hacía no cambia.

## Lo que hay que saber antes de la demo

- **La noche depende de la máquina.** Con numpy 2.5 y scipy 1.18 (este Mac), `ejecutar.py` con la semilla 7 da otra noche que la del repo: 415 encuentros en vez de 397, y el detector sí junta a Ignacio y Andrés (309 s al principio). En la noche del repo, no. **Para la demo, usar el `posiciones.jsonl` del portátil de la demo**, el que corresponde a `encuentros.json` y a la pasada del motor. Así la sala y el móvil cuentan la misma historia.
- El servidor no guarda nada: ni trayectorias ni fotos.
- `requirements.txt`: añadidos `websockets` (para el WebSocket de uvicorn) y `qrcode` (el QR de la sala, en SVG, sin imágenes).
- Si el QR de la sala sale roto, falta `qrcode` en el entorno: `pip install -r requirements.txt`.
- El QR apunta a la IP de la wifi del portátil. Si la wifi de Nova aísla a los clientes, el iPhone no llega: se usa la zona con cobertura del portátil, como con la cámara.

## La pantalla del organizador

Arriba, el número del pitch: de las conversaciones que valían la pena, cuántas pasaron (coincidieron en un corrillo), en total y por motivo. Sale de `app/simulador/salida/valor.json` (`/api/organizador` → `valor`); si se regenera, basta con recargar. Una conversación puede valer por dos motivos, así que la suma por motivo pasa del total. Un motivo con menos de 5 conversaciones sale como «menos de 5». Debajo, las cifras de `informe.json` del motor.

A la derecha, la sala como red (`estatico/red.js`, con [force-graph](https://github.com/vasturiano/force-graph), MIT, copiado en `estatico/vendor/` para que funcione sin internet). Cada punto es una persona sin nombre: `/api/organizador` → `valor.red` manda números barajados, no ids. Cada línea es una conversación que valía la pena. Al abrir la pantalla, todas salen apagadas; en unos 3 s se encienden en ámbar las que pasaron (22 de 65 desde el 13-dic, con la lista de Claude), y al final salen en rojo los que se fueron sin ninguna (21) (unos 9 s en total). Teclas: **R** repite la secuencia y **T** cambia la red por las tablas de antes («A qué venían» y las cifras del motor). Los puntos se pueden arrastrar; no hay zoom ni etiquetas.

## Lo que falta de otras carpetas

- **Motor:** `resumenes.json` trae `coincidiste` pero no el porqué de cada «ya os conocíais». No hace falta para la demo.
- **Motor:** el número de «nuevas» y «ya conocías» del móvil lo cuento con `coincidiste[].ya_os_conociais`. Si `personas_nuevas` y `personas_conocidas` dicen lo mismo, mejor leer esos campos.
- **Simulador:** dejar escrita la versión de numpy y scipy con la que se generó la noche del repo, o subir un `posiciones.jsonl.gz` (unos 5 MB), para que todos reproduzcan la misma.
- **Organizador:** las dos cifras de cómo es un corrillo (duración mediana y tamaño) salen de `cifras.json` → `evento`, que es la verdad del simulador. Con la cámara habría que sacarlas del detector.

## Con el dominio público (demo.vision-network.space)

Para que el QR del móvil funcione desde cualquier red, no solo desde la wifi del portátil. Dos terminales:

```
.venv\Scripts\python app\web\servidor.py --publica https://demo.vision-network.space
"C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel run vision-network-demo
```

El túnel (`vision-network-demo`) está en nuestra cuenta de Cloudflare; su configuración y credenciales están en el portátil de la demo, fuera del repo. Solo funciona ahí.

Si la red bloquea Cloudflare (en España pasa durante los partidos de LaLiga), arrancar sin `--publica`: el QR vuelve a la IP del portátil y hay que estar en la misma wifi.

La web de la marca (`web-marca/`) está en https://vision-network.space. Se publica con `npx wrangler deploy` desde esa carpeta.

## Lo que no estaba en la sala (Nova Recruiter)

En el móvil, debajo de «Te faltó conocer»: lo que la persona vino a buscar y no había en la sala, buscado en Nova Recruiter.

1. Claude lee lo que buscaba (P11) y con quién coincidió, y escribe la búsqueda («Psychiatrists, family doctors or pediatricians in Madrid») y la frase de lo que faltó.
2. El servidor se la pasa al MCP de Nova (`agent_search_criteria`, `search_update` y `search_execute`; deja solo puestos y ciudad).
3. Claude elige los 3 que mejor encajan de los 15 primeros y dice por qué.

Tarda ~1 min, así que se guarda en `app/motor/salida/nova_<id>.json` y el móvil enseña lo guardado. Para buscar otra vez: `.venv\Scripts\python -m app.nova.buscar R066`, o abrir el móvil con `&nova=nueva`. Ya están R066 (Ignacio) y R051 (Andrés).

Solo se usan herramientas de búsqueda: nada de listas, campañas ni mensajes. El acceso a Nova se da una vez con `.venv\Scripts\python -m app.nova.conectar` (con una cuenta de staging de Nova Recruiter) y se guarda en `.env`, que no se sube. Solo funciona en el portátil de la demo.

## Marca

Desde el 13-dic la demo lleva la marca Vision Network (`marca/manual.html`): fondo azul de Prusia, línea blanca, rojo solo para lo que faltó, Archivo como única letra (estrecha para títulos, cifras y notas) y esquinas rectas. Los valores están en `estatico/base.css`, que mantiene los nombres de variable de antes (`--fondo`, `--texto`, `--acento`…) con los valores nuevos. Los logos son copia de `marca/logo/` en `estatico/logo/` y están en trazos, así que se ven igual sin la letra. Archivo se carga de Google Fonts: sin internet, la web sale con la letra del sistema y lo demás igual.

## Lo nuevo del rediseño (dic 2026)

- **Logs** (`/logs`, tecla 4): todo lo que registra el servidor (`registro.py`) en directo por `/ws/logs`: peticiones HTTP con su tiempo, conexiones, órdenes, corrillos que duran 30 s o más, quién enseña su tarjeta, la pareja que se sigue, avisos al anfitrión, presentaciones, valoraciones, el chat y los errores de Python. Arriba, cómo va el servidor (vueltas del bucle por segundo, la vuelta más lenta, pistas, pantallas abiertas, hilos). Filtros por nivel y fuente (alt + clic: solo esa fuente), búsqueda (`/`), pausa (espacio), exportar a JSONL (`E`) y «Borrar datos de la demo» (presentaciones y valoraciones; dos pulsaciones).
- **Saltar en la noche:** pulsar o arrastrar la línea de tiempo de la sala, o ← →. Al arrancar, antes de abrir el puerto, el servidor recorre la noche (unos 25 s) y guarda el estado del detector cada minuto. Antes lo hacía un hilo, que se repartía el GIL con el bucle de la sala: la sala iba a 1-2 fotos por segundo durante más de un minuto. Ahora va a 12 desde la primera; hasta entonces la línea está bloqueada. Con la cámara no se puede.
- **Avisos al anfitrión:** quien lleva `--solo-min` minutos sin corrillo (3 por defecto, porque en la noche simulada nadie pasa de 4; en un evento real, unos 15).
- **Presentaciones con doble sí** (móvil): se piden, le llegan a la otra persona en «Quieren conocerte» y solo si acepta se hace. Un «no» nunca se ve: queda como pendiente. En `salida/presentaciones.json`.
- **Valorar la noche** (móvil), de 1 a 5. El organizador solo ve la media, el reparto y los comentarios con 5 o más. En `salida/valoraciones.json`.
- **Organizador:** mapa de calor (dónde se habló y dónde se estuvo sin hablar, por celdas de medio metro y sin pistas), valoraciones y presentaciones, y comparar ediciones (se guardan en `salida/ediciones.json`).

## Lo nuevo del 13 de diciembre

- **La huella de la noche que se reproduce.** Cuando la noche está preparada, el servidor pasa el detector por las posiciones que va a reproducir (en otro proceso, unos 30 s) y compara la huella con la de la demo (`2767177f19db`). Si cuadra, lo dice en los logs. Si no, avisa en la consola y en los logs de qué archivo borrar: pasa cuando en la máquina queda un `posiciones.jsonl` generado con otras versiones de numpy.
- **El chat cuesta lo que apunta.** Cada respuesta del chat del organizador va a `salida/llamadas.jsonl` con sus tokens (también los de caché), el modelo que respondió y los dólares.
- **Logs sin ruido.** Lo que las pantallas piden cada pocos segundos (`/api/vivo`, `/api/avisos/`, `/api/presentaciones/` y `/api/organizador`) no se apunta si va bien. `/api/logs` trae también el ritmo del bucle.
- **Escrituras con cerrojo.** Presentaciones, valoraciones, ediciones y el coste del chat se leen, cambian y escriben con un cerrojo, para que dos peticiones a la vez no se pisen.

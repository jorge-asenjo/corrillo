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

En la sala: **espacio** pausa, **R** vuelve a las 19:00, **+ / −** cambia la velocidad. Opciones del servidor: `--vel 50` (por defecto: la hora en 72 s), `--vel 1` (tiempo real), `--puerto 8000` y `--camara`.

Para seguir a otra pareja: `/?a=R066&b=R051`. Para el resumen de otra persona: `/movil?p=R004`.

## La vista de la sala

Por defecto, isométrica (`iso.js`, canvas 2D sin librerías), con la zona de entrada de la Nova House: hormigón pulido, ladrillo visto, ventanas de pavés y de marco negro, pilares, conducto de chapa, lámparas de campana, la pared verde, los sofás y la mesa de comida con sillas amarillas (la «barra» del simulador). La zona de la cámara (los 10 × 6 m del simulador) va marcada en el suelo y los muebles quedan fuera de ella. Sin el logo de Nova. Cada persona con nombre es una figura cuyo aspecto sale del kit: `genero`, `edad_rango` (canas desde 45), `seniority` (chaqueta para mánager, dirección y C-level) y `area` (color de la ropa). Piel, pelo y pantalón salen de un sorteo fijo por persona. Quien no tiene nombre es una silueta gris sin cara ni etiqueta. Mira al centro de su corrillo, anda cuando se mueve y gesticula de vez en cuando. Ignacio y Andrés llevan nombre, puesto y empresa (la empresa no sale si la persona es «discreta»).

La tecla **V** cambia a la vista en plano, que es más fría pero se lee mejor; con `/?vista=plano` arranca en plano. Los datos de las figuras salen de `/api/figuras`.

## La cámara

Todo pasa por `/ws/fuente`. Cualquier programa puede abrir ese WebSocket y mandar un JSON por mensaje, con el formato de posiciones o de anclajes de `arquitectura.md`. En cuanto llega el primero, la reproducción se para y el detector arranca de cero con lo que llega. Con `--camara` el servidor no reproduce nada y espera. La web no cambia.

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
- El QR apunta a la IP de la wifi del portátil. Si la wifi de Nova aísla a los clientes, el iPhone no llega: se usa la zona con cobertura del portátil, como con la cámara.

## Lo que falta de otras carpetas

- **Motor:** `resumenes.json` trae `coincidiste` pero no el porqué de cada «ya os conocíais». No hace falta para la demo.
- **Motor:** el número de «nuevas» y «ya conocías» del móvil lo cuento con `coincidiste[].ya_os_conociais`. Si `personas_nuevas` y `personas_conocidas` dicen lo mismo, mejor leer esos campos.
- **Simulador:** dejar escrita la versión de numpy y scipy con la que se generó la noche del repo, o subir un `posiciones.jsonl.gz` (unos 5 MB), para que todos reproduzcan la misma.
- **Organizador:** las dos cifras de cómo es un corrillo (duración mediana y tamaño) salen de `cifras.json` → `evento`, que es la verdad del simulador. Con la cámara habría que sacarlas del detector.

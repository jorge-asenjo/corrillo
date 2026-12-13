# Vision Network

Quien organiza un evento paga por juntar a la gente en una sala y no sabe si se ha conocido. Vision Network se lo dice: una cámara ve corrillos, no caras, y Claude cruza lo que cada asistente vino a buscar con lo que pasó. Al organizador le da el número (de las conversaciones que valían la pena, cuántas pasaron) y a cada asistente, a quién le faltó conocer.

Hackathon Claude Community × Nova, «Reinventing Networking» (Nova House, Madrid, 11-13 dic 2026).

## Cómo se arranca

Hace falta Python 3.12 o más nuevo. Desde la raíz:

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip install -r requirements.txt
.venv/bin/python app/web/servidor.py             # Windows: .venv\Scripts\python app\web\servidor.py
```

La primera vez el servidor genera la noche simulada (menos de un minuto) y después imprime las direcciones:

| Pantalla | Dirección |
|---|---|
| La sala, para el proyector | `http://localhost:8000/` |
| El móvil de Ignacio al salir | `http://localhost:8000/movil?p=R066&marco=1` |
| El organizador | `http://localhost:8000/organizador` |

Así arrancada, la demo no necesita claves ni red: lo que decidió Claude está guardado en `app/motor/salida/` y `app/simulador/salida/`. Las teclas de la sala y el orden de la demo están en `app/web/NOTAS.md`.

### Para volver a preguntar a Claude

Con `ANTHROPIC_API_KEY` en un archivo `.env` en la raíz (no se sube al repo):

```
.venv/bin/python -m app.motor.valor      # antes del evento: qué conversaciones valen la pena
.venv/bin/python -m app.motor todo       # al acabar: a quién le faltó conocer a cada uno y el informe del organizador
.venv/bin/python -m app.motor demo R066  # una llamada en directo, para Ignacio
```

### Con la cámara de verdad

Es opcional. Pide instalar `ultralytics` (unos 2 GB con torch) y el código de la cámara en el `.env`. Los pasos están en `app/vision/NOTAS.md`; el servidor se arranca con `--camara`.

## Dónde está cada cosa

- `app/web/`: lo que se ve. La sala, el móvil, el organizador y el servidor.
- `app/simulador/`: la noche simulada con las 48 personas de Madrid del kit, y la cuenta de lo que valía la pena y pasó.
- `app/motor/`: lo que hace Claude. Antes del evento decide qué conversaciones valen la pena; al acabar, escribe a quién le faltó conocer a cada uno y el informe del organizador.
- `app/vision/`: la cámara. Detecta personas y corrillos y manda un punto por persona, en metros. No guarda caras, audio ni vídeo.
- `app/tarjetas/`: las tarjetas con las que cada asistente dice quién es, solo si quiere.
- `app/nova/`: la conexión con Nova Recruiter, para buscar fuera de la sala lo que no había dentro.
- `kit/`: los datos de la organización.
- `pitch/`: las diapositivas (`diapositivas.html` y `diapositivas.pdf`), el guion y las preguntas probables. En inglés: `slides-en.html`, `slides-en.pdf`, `script-en.md` y `questions-en.md`.
- `marca/`: la marca. El manual con los colores y la tipografía (`manual.html`), los estilos (`marca.css`) y los logos. También en [vision-network.space](https://vision-network.space).
- `arquitectura.md`: cómo encaja todo y los formatos de datos que comparten las piezas.
- `ideas.md` e `investigacion/`: cómo llegamos a la idea y lo que miramos antes.

Cada pieza de `app/` tiene su `NOTAS.md` con el detalle. Los pesos de los modelos y los vídeos no están en el repo; los comandos para bajarlos están en `investigacion/herramientas-vision.md`.

## Qué es real y qué es simulado

Simulada, la noche: las 48 personas de Madrid del kit moviéndose por la Nova House durante una hora. Reales, los perfiles y lo que busca cada uno (el kit), lo que decide y escribe Claude, el detector de corrillos, la web y la cámara de la esquina, que manda posiciones en metros por el mismo servidor.

## Equipo

Jorge, Keneth, Leticia e Ignacio.

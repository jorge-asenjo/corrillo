<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/logo/logo-blanco.svg">
    <img alt="Vision Network" src="marca/logo/logo-azul.svg" width="380">
  </picture>
</p>

<p align="center"><b>Una cámara ve corrillos, no caras. Claude cruza lo que cada asistente vino a buscar con lo que pasó.</b></p>

<p align="center">
  <a href="https://github.com/jorge-asenjo/vision-network/actions/workflows/pruebas.yml"><img alt="Pruebas" src="https://github.com/jorge-asenjo/vision-network/actions/workflows/pruebas.yml/badge.svg"></a>
  <img alt="Python 3.14" src="https://img.shields.io/badge/python-3.14-1D4E89">
  <img alt="Claude Opus 5.5" src="https://img.shields.io/badge/Claude-Opus%205.5-1D4E89">
  <a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/licencia-MIT-1D4E89"></a>
</p>

<p align="center">
  <a href="https://vision-network.space">Web</a> ·
  <a href="https://vision-network.space/demo/">Demo en el navegador</a> ·
  <a href="pitch/diapositivas.pdf">Diapositivas</a> (<a href="pitch/slides-en.pdf">EN</a>) ·
  <a href="docs/arquitectura.md">Arquitectura</a> ·
  <a href="#en-english">English</a>
</p>

---

Quien organiza un evento paga por juntar a la gente en una sala y no sabe si se ha conocido. Cuenta inscritos y encuestas, no lo que pasa dentro.

**Vision Network se lo dice.** Una cámara wifi doméstica, en una esquina, saca un punto por persona y ve quién coincide con quién: sin caras, sin audio y sin vídeo guardado. Antes del evento, Claude lee lo que cada asistente escribió al inscribirse y decide qué parejas valen la pena. Al acabar:

- **al organizador** le da el número que le falta: de las parejas que valían la pena, cuántas coincidieron en un corrillo 60 s o más;
- **a cada asistente**, a quién le faltó conocer, por qué y quién puede presentarlos;
- **durante el evento**, a quien lleva un rato solo le puede llegar un aviso con alguien de la sala que le interesa.

Hecho en 48 horas para el hackathon **[Claude Community](https://claude.com/community) × [Nova](https://novatalent.com), «Reinventing Networking»** (Nova House, Madrid, 11-13 de diciembre de 2026).

## Índice

- [El resultado, en una noche](#el-resultado-en-una-noche)
- [Cómo funciona](#cómo-funciona)
- [Qué hace el código y qué hace Claude](#qué-hace-el-código-y-qué-hace-claude)
- [Privacidad por diseño](#privacidad-por-diseño)
- [Quién paga](#quién-paga)
- [Arranque rápido](#arranque-rápido)
- [Comprobaciones](#comprobaciones)
- [Con claves: Claude, Nova y la cámara](#con-claves-claude-nova-y-la-cámara)
- [Lo medido](#lo-medido)
- [Qué es real y qué es simulado](#qué-es-real-y-qué-es-simulado)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Documentación](#documentación)
- [Cómo lo construimos](#cómo-lo-construimos)
- [Gracias](#gracias)
- [Equipo y licencia](#equipo-y-licencia)

## El resultado, en una noche

Con las 48 personas de Madrid del kit de Nova, una hora en la Nova House:

| | |
|---|---|
| **22 de 65** | parejas que valían la pena y coincidieron en un corrillo 60 s o más (34 %). Las 65 las eligió Claude antes del evento, con lo que cada asistente escribió al inscribirse, de 984 parejas que no se conocían |
| **21 de 48** | personas no coincidieron con ninguna de sus parejas que valían la pena (6 de ellas no tenían ninguna) |
| **40 de 43** | parejas que valían la pena y no coincidieron están en el «te faltó conocer» de alguno de los dos |
| **91 %** | de acierto cuando el detector dice «no coincidisteis», que es en lo que se apoya «te faltó conocer» |

La historia de la demo: **Ignacio**, psicólogo, viene a buscar médicos de familia que le deriven pacientes. **Andrés** es médico de familia. Tienen cuatro conocidos en común, pasan la noche cada uno con sus amigos y, según la cámara, no coinciden en toda la noche. A las 19:36 a Andrés le llega un aviso con Ignacio; al salir, Andrés es el primero de la lista de Ignacio.

## Cómo funciona

Una sola tubería con dos fuentes: la cámara y el simulador emiten lo mismo (puntos en metros con su hora), así que todo lo de detrás no sabe de dónde vienen. Si la cámara falla en la demo, el producto sigue.

```mermaid
flowchart LR
    CAM["Cámara Imou<br/>(app/vision)"] --> POS
    SIM["Noche simulada<br/>(app/simulador)"] --> POS
    POS["Posiciones<br/>un punto por persona, en metros"] --> DET
    TAR["Tarjeta con marcador<br/>(app/tarjetas)"] -->|nombre, solo si quiere| DET
    DET["Detector de corrillos"] --> ENC["Encuentros<br/>parejas y segundos"]
    KIT["Inscripción<br/>(kit de Nova)"] --> VAL["Claude, antes del evento<br/>qué conversaciones valen la pena"]
    ENC --> MOT["Motor<br/>reglas en código + Claude"]
    VAL --> MOT
    DET --> AVI["Aviso en directo<br/>vigía + Claude"]
    MOT --> MOV["Móvil del asistente<br/>te faltó conocer"]
    MOT --> ORG["Organizador<br/>solo cifras de 5 o más"]
    MOT --> NOV["Nova Recruiter (MCP)<br/>lo que no había en la sala"]
    NOV --> MOV
    AVI --> MOV
    DET --> SALA["La sala, en directo"]
```

| Pantalla | Qué enseña |
|---|---|
| **La sala** (proyector) | La Nova House en 3D con la gente moviéndose, los corrillos, las líneas entre quienes coinciden y el aviso en directo. La tecla **D** convierte a las personas en lo que de verdad se guarda: un punto en el suelo |
| **El móvil del asistente** | Con quién coincidió y a quién le faltó conocer: por qué, qué le aporta y cómo empezar. Debajo, lo que buscaba y no había en la sala, buscado en Nova Recruiter. Presentaciones con doble sí y valoración de la noche |
| **El organizador** | El número, la sala como red anónima, las cifras de la noche contadas por Claude, el mapa de calor, comparar ediciones y un chat para preguntarle a los datos |

## Qué hace el código y qué hace Claude

**Lo exacto, en código. Claude lee el texto libre, decide y explica.**

| En código, sin IA | Con Claude |
|---|---|
| Quién queda fuera: los que ya se conocen, los que ya coincidieron y, si alguien busca cambio en secreto, su empresa actual (`app/motor/reglas.py`) | Antes del evento, qué conversaciones valen la pena, leyendo la inscripción de toda la sala con su texto libre (`app/motor/valor.py`) |
| Los hechos de cada pareja: empresa objetivo, etapas a la vez en la misma empresa y conocidos en común | Al acabar, a quién le faltó conocer a cada uno, ordenado y explicado, y la frase de su resumen (`app/motor/`) |
| El tope: nadie sale recomendado a más de 6 personas | Durante el evento, si avisar a quien lleva un rato solo, de quién y quién puede presentarlos (`app/aviso/decidir.py`) |
| Las cifras de personas del informe del organizador, con un mínimo de 5 | Qué buscar en Nova Recruiter y a quién elegir de lo que devuelve (`app/nova/buscar.py`) |
| Cuándo salta un aviso y los topes para no dar la lata (`app/aviso/vigia.py`) | El informe del organizador en diez líneas y el chat sobre los datos de la noche |

Cómo se hace fiable:

- **Salida estructurada y validada.** Todo lo que devuelve Claude pasa por un esquema (pydantic) y por comprobaciones propias: ids dentro de los candidatos, sin repetidos, cifras solo las que se le dieron y nada que delate a quien busca cambio. Si falla, se reintenta explicándole el fallo; si sigue fallando, se marca y el hueco queda vacío. **Nunca se rellena a mano.**
- **Grabado por huella.** Cada respuesta se guarda con la huella (un hash) de lo que vio. La demo se reproduce sin red y sin claves. La tecla **L** hace una llamada real a Claude, con clave y red.
- **Repetible.** Se pidió dos veces la lista entera de parejas que valen la pena: las dos pasadas dan el mismo veredicto en 1.959 de 1.968 (99,5 %). Mide la repetibilidad, no el acierto.
- **Coste a la vista.** Cada llamada apunta sus tokens y sus dólares en el `llamadas.jsonl` de su pieza.

Modelos: `claude-opus-5-5` en el motor, el aviso y Nova; `claude-fable-5-2` en el chat del organizador.

## Privacidad por diseño

Son reglas del código, no promesas del pitch. Salen de `docs/investigacion/legal.md`.

- **Sin caras, sin audio y sin vídeo guardado.** La visión corre en el portátil y solo emite puntos en metros. En la app de la Imou se apagan el audio, la grabación y la nube.
- **Seguimiento solo por posición y movimiento.** Sin reconocimiento por apariencia (ReID), que el Comité Europeo de Protección de Datos trata como biometría.
- **Nombre, solo de quien enseña su tarjeta.** Quien no la enseña es un número: no tiene trayectoria guardada ni sale en la lista de nadie.
- **Al organizador, sin nombres ni ids.** En su informe, una cifra de menos de 5 personas sale como «menos de 5». La red de la sala va con números barajados.
- **Claude nunca envía nada.** Propone; decide la persona. Las presentaciones piden el sí de los dos, y un «no» nunca se ve.
- **Quien busca cambio en secreto** no recibe a nadie de su empresa actual ni se le recomienda a nadie de ella, y la validación rechaza un texto que lo insinúe.

## Quién paga

- **Usuario: el asistente.** Al salir recibe con quién coincidió y de 3 a 5 personas que le faltó conocer. No paga.
- **Cliente: el organizador que vende stands.** Primero, los foros de empleo de universidad; después, ferias y congresos. Propuesta: **150 € por stand**, un 5 % sobre un stand de 3.000 €, con la cámara incluida.
- **Nova, socio del piloto:** eventos que se repiten en más de 30 ciudades, con gente que puede decir que sí.
- **Lo que cuesta Claude: 0,16 $ por asistente**: las dos pasadas del motor (qué vale la pena, 3,65 $, y «te faltó conocer», 4,03 $) con los 48 asistentes de Madrid.

Las cuentas, los precios de la competencia y las fuentes están en [`pitch/negocio.md`](pitch/negocio.md) y [`pitch/pizarra.md`](pitch/pizarra.md).

## Arranque rápido

La demo funciona **sin claves y sin red**: lo que decidió Claude está grabado en el repo. Solo la tecla **L**, que llama a Claude en ese momento, necesita clave y red.

Hace falta Python 3.14 (el de la máquina de la demo y el de CI). Las versiones de `requirements.txt` están fijadas a propósito: con otro numpy, la noche simulada sale distinta y lo grabado de Claude deja de encontrarse.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\pip install -r requirements.txt
.venv/bin/python app/web/servidor.py          # Windows: .venv\Scripts\python app\web\servidor.py
```

La primera vez genera la noche simulada. Después prepara la noche e imprime las direcciones:

| Pantalla | Dirección | Tecla |
|---|---|---|
| La sala, para el proyector (1920×1080) | `http://localhost:8000/` | 1 |
| El móvil de Ignacio al salir | `http://localhost:8000/movil?p=R066&marco=1` | 2 |
| El organizador | `http://localhost:8000/organizador` | 3 |
| Los logs del servidor | `http://localhost:8000/logs` | 4 |

Teclas de la sala: **D** personas ↔ datos, **N** vista real, **A** cámara de cine, **S** aviso, **L** llamada a Claude en ese momento (necesita clave y red), **espacio** pausa, **R** vuelve a las 19:00, **← →** salta en la noche. Las demás teclas y el orden de la demo, en [`app/web/NOTAS.md`](app/web/NOTAS.md).

Opciones del servidor: `--avisos` (arranca con el aviso encendido), `--vel 50` (la hora en 72 s), `--puerto 8000` y `--camara` (espera a la cámara en vez de la noche simulada).

## Comprobaciones

Las mismas que pasa CI en cada push (Windows y Linux), sin claves:

```bash
python -m pytest                  # pruebas de todas las piezas (app/**/probar_*.py)
python -m app.motor comprobar     # las reglas del motor sobre lo guardado: «todo en orden»
python -m app.aviso comprobar     # cada aviso de la noche tiene su decisión grabada: «0 sin grabar»
```

En Windows, CI además rehace la noche simulada con la semilla 7 y comprueba que sale idéntica a la guardada. En Linux, pasa la noche guardada (`posiciones.jsonl.gz`) por el detector y comprueba que da los mismos encuentros.

## Con claves: Claude, Nova y la cámara

Copia `.env.example` como `.env` en la raíz (no se sube al repo) y rellena lo que uses.

**Claude** (`ANTHROPIC_API_KEY`):

```bash
python -m app.motor.valor          # antes del evento: qué conversaciones valen la pena
python -m app.motor todo           # al acabar: perfiles, «te faltó conocer», resúmenes e informe
python -m app.motor demo R066      # una sola llamada en directo, para Ignacio
python -m app.aviso noche          # pasa la noche con el vigía y graba lo que decide Claude
python -m app.aviso directo R051 37  # un aviso de verdad: la sala del minuto 37, para Andrés
python -m app.motor coste          # lo gastado, por pasada
```

Lo ya calculado se reutiliza por huella; `--rehacer` lo pide todo otra vez.

**Nova Recruiter**, por su MCP. Solo herramientas de búsqueda: nada de listas, campañas ni mensajes.

```bash
python -m app.nova.conectar        # una vez: inicia sesión y guarda el acceso en .env
python -m app.nova.buscar R066     # lo que Ignacio buscaba y no había en la sala
```

**La cámara de verdad** (opcional y pesado: unos 2 GB con torch). Instala `requirements-vision.txt`, pon `IMOU_CODIGO` en `.env` y sigue [`app/vision/NOTAS.md`](app/vision/NOTAS.md):

```bash
python app/web/servidor.py --camara    # 1. la web, esperando a la cámara
python -m app.vision.vision            # 2. de la cámara a puntos en metros
```

## Lo medido

| Qué | Cifra | Detalle |
|---|---|---|
| Detector de corrillos | F1 0,62 | En la sala simulada, con 48 personas en 60 m². En ConfLab, el mejor conjunto público (48 personas, 10 cámaras), el acierto medio es 0,51 |
| «No coincidisteis» | acierta el 91 % | De cada 10 personas que el detector da como no vistas, 9 de verdad no lo fueron |
| Visión | < 0,1 s | Del fotograma al punto en la web. Detecta unas 20 imágenes por segundo con YOLO 11n en la gráfica Intel (OpenVINO) |
| Calibración | 20-30 cm | Error de posición junto a los pilares y en la alfombra (unos 40 cm contra la pared del fondo) |
| Tarjetas | hasta 8 m | Distancia de lectura del marcador ArUco de 12 cm con la Imou (simulado) |
| Qué vale la pena | 3,65 $ | La lista de las 48 personas, una vez antes del evento (49 llamadas, pruebas incluidas) |
| «Te faltó conocer» | 4,03 $ | La pasada entera: 149 llamadas en unos 5 minutos y medio |
| Aviso en directo | 0,03 $ por consulta | 0,99 $ la noche entera para 48 personas. Mediana de 7,4 s por decisión |
| Llamada de la demo | 0,04 $ | Unos 12 s con la caché caliente |

Las fuentes y lo que no se ha podido medir están en el `NOTAS.md` de cada pieza.

## Qué es real y qué es simulado

| Real | Simulado |
|---|---|
| Lo que decide y escribe Claude | La noche: las 48 personas de Madrid moviéndose por la Nova House durante una hora |
| El detector de corrillos, medido contra la verdad del simulador | Los perfiles: el kit de la organización, 200 perfiles con nombres y empresas inventados y respuestas simuladas |
| La cámara de la esquina, que manda posiciones en metros por el mismo servidor | |
| La búsqueda en Nova Recruiter | |

La noche simulada sabe quién estuvo de verdad con quién, y eso es lo que permite medir cuánto acierta el detector.

<p align="center">
  <img alt="Subiendo la cámara Imou a la esquina de la Nova House" src="docs/fotos/subiendo-la-camara.jpg" height="320">
  <img alt="Un portátil con la imagen de la Imou y la calibración de la sala encima" src="docs/fotos/noche.jpg" height="320">
</p>
<p align="center"><sub>La cámara de verdad: subiéndola a la esquina de la Nova House y, ya de noche, su imagen en el portátil con la calibración encima (la rejilla del suelo y los pilares)</sub></p>

## Estructura del repositorio

```
app/
├── simulador/   la noche simulada y el detector de corrillos, medido contra la verdad
├── vision/      de la cámara Imou a puntos en metros: detección, seguimiento y calibración
├── motor/       qué conversaciones valían la pena y a quién le faltó conocer a cada uno
├── aviso/       el aviso en directo: el vigía (código) y la decisión (Claude)
├── nova/        la búsqueda en Nova Recruiter por su MCP
├── web/         el servidor (FastAPI y WebSocket) y las pantallas, sin compilación
└── tarjetas/    las tarjetas con marcador ArUco para que la cámara ponga nombre a quien quiere
docs/            arquitectura, cómo llegamos a la idea, investigación previa y fotos del hackathon
kit/             los datos del hackathon (200 respuestas a la encuesta de Nova)
pitch/           diapositivas, guion, negocio y preguntas probables (también en inglés)
marca/           manual de marca, estilos y logos
web-marca/       la web pública (vision-network.space) y la demo en el navegador
pruebas/         las pruebas de visión de antes de llegar a la sala
```

Los pesos de los modelos de visión y los vídeos no están en el repo. Cómo bajarlos está en [`docs/investigacion/herramientas-vision.md`](docs/investigacion/herramientas-vision.md).

## Documentación

| Documento | Qué cuenta |
|---|---|
| [`docs/arquitectura.md`](docs/arquitectura.md) | Cómo encajan las piezas, los formatos que se pasan y las decisiones tomadas |
| [`app/simulador/NOTAS.md`](app/simulador/NOTAS.md) | Cómo se mueve la gente simulada y cuánto acierta el detector |
| [`app/vision/NOTAS.md`](app/vision/NOTAS.md) | La cámara: detección, seguimiento, calibración y lo medido |
| [`app/motor/NOTAS.md`](app/motor/NOTAS.md) | Las reglas, los prompts, la validación y el coste |
| [`app/aviso/NOTAS.md`](app/aviso/NOTAS.md) | El vigía, los topes, lo grabado y el coste del aviso en directo |
| [`app/web/NOTAS.md`](app/web/NOTAS.md) | El servidor, las pantallas, las teclas y el orden de la demo |
| [`app/tarjetas/NOTAS.md`](app/tarjetas/NOTAS.md) | A qué distancia se lee cada tarjeta |
| [`docs/ideas.md`](docs/ideas.md) y [`docs/investigacion/`](docs/investigacion/) | Cómo llegamos a la idea: competencia, legal, foros y herramientas |
| [`pitch/`](pitch/) | Diapositivas, guion de 5 minutos, negocio y preguntas probables. En inglés: `slides-en.html`, `slides-en.pdf`, `script-en.md` y `questions-en.md` |

## Cómo lo construimos

En 48 horas, con varias sesiones de Claude Code en paralelo, una por pieza, cada una en su rama. Las reglas comunes están en [`CLAUDE.md`](CLAUDE.md), y el `NOTAS.md` de cada pieza hace de relevo entre sesiones: cómo se ejecuta, qué se decidió y por qué, qué está medido y qué falta. Cada cambio entra por pull request con una sección «Comprobado», y lo revisan sesiones nuevas, sin el contexto de quien lo hizo, puntuando con la rúbrica del jurado.

<p align="center">
  <img alt="La mesa de trabajo con cuatro portátiles" src="docs/fotos/mesa.jpg" height="320">
  <img alt="Comprando cinta en un bazar para sujetar la cámara" src="docs/fotos/comprando-cinta.jpg" height="320">
</p>
<p align="center"><sub>Cuatro portátiles y varias sesiones de Claude Code en paralelo · y lo que no hace el código: ir a por cinta para sujetar la cámara</sub></p>

## Gracias

<p align="center">
  <img alt="El equipo colocando la cámara en la Nova House" src="docs/fotos/selfie-camara.jpg" width="640">
</p>

Gracias a **[Nova](https://novatalent.com)** ([@Nova-Talent](https://github.com/Nova-Talent)), a **[Claude Community](https://claude.com/community)** ([@anthropics](https://github.com/anthropics)) y a **[Karumi](https://karumi.ai)** ([@karumi-inc](https://github.com/karumi-inc)) por esta oportunidad: un fin de semana en la Nova House para construir algo de verdad, con datos reales, créditos de Claude, buena comida y la paciencia de dejarnos subir una cámara a la pared.

Y gracias al jurado, Javier Vadillo (Karumi), Ramón y Cristian (Nova) y Eduardo (Claude Community Madrid), por su tiempo.

## Equipo y licencia

<div align="center">
<table>
  <tr>
    <td align="center"><a href="https://github.com/jorge-asenjo"><img src="https://github.com/jorge-asenjo.png?size=160" width="80" alt=""><br><b>Jorge</b></a><br><sub>@jorge-asenjo</sub></td>
    <td align="center"><a href="https://github.com/kenethruizbg"><img src="https://github.com/kenethruizbg.png?size=160" width="80" alt=""><br><b>Keneth</b></a><br><sub>@kenethruizbg</sub></td>
    <td align="center"><a href="https://github.com/letiletsgo"><img src="https://github.com/letiletsgo.png?size=160" width="80" alt=""><br><b>Leticia</b></a><br><sub>@letiletsgo</sub></td>
    <td align="center"><a href="https://github.com/ignaciojc020-cmd"><img src="https://github.com/ignaciojc020-cmd.png?size=160" width="80" alt=""><br><b>Ignacio</b></a><br><sub>@ignaciojc020-cmd</sub></td>
  </tr>
</table>
</div>

Código con licencia [MIT](LICENSE). Los datos de `kit/` son del hackathon (Nova). La sala usa [force-graph](https://github.com/vasturiano/force-graph) (MIT), copiado en `app/web/estatico/vendor/` para que funcione sin internet.

---

## In English

**Vision Network** tells event organisers whether their event actually connected people. A home wifi camera in a corner turns each person into a point on the floor (no faces, no audio, no stored video) and detects who spent time with whom. Before the event, Claude reads what every attendee came looking for and decides which conversations were worth having. Afterwards, the organiser gets the number they are missing (of the conversations worth having, how many happened: 22 of 65 in our simulated night with the 48 Madrid attendees from the Nova kit), and each attendee gets who they missed, why, and who can introduce them. During the event, someone who has been alone for a while can get a nudge about someone in the room.

Exact rules live in code (`app/motor/reglas.py`); Claude reads free text, decides and explains, always through validated structured output. Every Claude response is stored by a hash of what it saw, so the demo runs offline with no keys: `pip install -r requirements.txt` and `python app/web/servidor.py`, then open `http://localhost:8000/`. Built in 48 hours for the Claude Community × Nova hackathon (Madrid, December 2026). The pitch in English: [`pitch/slides-en.pdf`](pitch/slides-en.pdf), [`pitch/script-en.md`](pitch/script-en.md) and [`pitch/questions-en.md`](pitch/questions-en.md).

Thank you to [Nova](https://novatalent.com) ([@Nova-Talent](https://github.com/Nova-Talent)), [Claude Community](https://claude.com/community) ([@anthropics](https://github.com/anthropics)) and [Karumi](https://karumi.ai) ([@karumi-inc](https://github.com/karumi-inc)) for the opportunity, and to the jury for their time. Photos of the weekend: [the camera going up](#qué-es-real-y-qué-es-simulado), [the table](#cómo-lo-construimos) and [the team](#gracias).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/logo/logo-blanco.svg">
    <img alt="Vision Network" src="marca/logo/logo-azul.svg" width="380">
  </picture>
</p>

<p align="center"><b>A camera sees huddles, not faces. Claude cross-checks what each attendee came looking for against what happened.</b></p>

<p align="center">
  <a href="https://github.com/jorge-asenjo/vision-network/actions/workflows/pruebas.yml"><img alt="Tests" src="https://github.com/jorge-asenjo/vision-network/actions/workflows/pruebas.yml/badge.svg"></a>
  <img alt="Python 3.14" src="https://img.shields.io/badge/python-3.14-1D4E89">
  <img alt="Claude Opus 5.5" src="https://img.shields.io/badge/Claude-Opus%205.5-1D4E89">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-1D4E89"></a>
</p>

<p align="center">
  <a href="https://jorge-asenjo.github.io/vision-network/">Website</a> ·
  <a href="https://jorge-asenjo.github.io/vision-network/demo/">Browser demo</a> ·
  <a href="pitch/slides-en.pdf">Slides</a> (<a href="pitch/diapositivas.pdf">ES</a>) ·
  <a href="docs/arquitectura.md">Architecture</a> ·
  <a href="EVALUATION.md">Evaluation: rubric → evidence</a> ·
  <a href="README.es.md">Español</a>
</p>

---

Event organisers pay to bring people together in a room, but they don't know whether those people met. They count sign-ups and surveys, not what happens inside.

**Vision Network tells them.** A home wifi camera in a corner turns each person into a point and sees who spends time with whom: no faces, no audio and no stored video. Before the event, Claude reads what each attendee wrote when signing up and decides which pairs are worth meeting. Afterwards:

- **the organiser** gets the number they are missing: of the pairs worth meeting, how many were together in a huddle for 60 s or more;
- **each attendee** gets who they missed, why, and who can introduce them;
- **during the event**, someone who has been alone for a while can get a nudge about someone in the room they are interested in.

Built in 48 hours for the **[Claude Community](https://claude.com/community) × [Nova](https://novatalent.com) "Reinventing Networking"** hackathon (Nova House, Madrid, 11-13 December 2026).

## Contents

- [The result, in one night](#the-result-in-one-night)
- [How it works](#how-it-works)
- [What the code does and what Claude does](#what-the-code-does-and-what-claude-does)
- [Privacy by design](#privacy-by-design)
- [Who pays](#who-pays)
- [Quick start](#quick-start)
- [Checks](#checks)
- [With keys: Claude, Nova and the camera](#with-keys-claude-nova-and-the-camera)
- [What we measured](#what-we-measured)
- [What is real and what is simulated](#what-is-real-and-what-is-simulated)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [How we built it](#how-we-built-it)
- [Thanks](#thanks)
- [Team and license](#team-and-license)

## The result, in one night

With the 48 Madrid people from the Nova kit, one hour at the Nova House:

| | |
|---|---|
| **22 of 65** | pairs worth meeting that were together in a huddle for 60 s or more (34 %). Claude chose the 65 before the event, from what each attendee wrote when signing up, out of 984 pairs who didn't know each other |
| **21 of 48** | people were not together with any of their pairs worth meeting (6 of them had none) |
| **40 of 43** | pairs worth meeting that were not together appear in the "you missed meeting" list of at least one of the two |
| **91 %** | accuracy when the detector says "you weren't together", which is what "you missed meeting" relies on |

The demo story: **Ignacio**, a psychologist, is looking for family doctors who can refer patients to him. **Andrés** is a family doctor. They have four acquaintances in common, each spends the night with their own friends and, according to the camera, they are never together all night. At 19:36 Andrés gets a nudge about Ignacio; on the way out, Andrés is first on Ignacio's list.

## How it works

One single pipeline with two sources: the camera and the simulator emit the same thing (points in metres with their timestamp), so nothing downstream knows where they come from. If the camera fails during the demo, the product keeps working.

```mermaid
flowchart LR
    CAM["Imou camera<br/>(app/vision)"] --> POS
    SIM["Simulated night<br/>(app/simulador)"] --> POS
    POS["Positions<br/>one point per person, in metres"] --> DET
    TAR["Card with marker<br/>(app/tarjetas)"] -->|name, only if they want| DET
    DET["Huddle detector"] --> ENC["Encounters<br/>pairs and seconds"]
    KIT["Sign-up<br/>(Nova kit)"] --> VAL["Claude, before the event<br/>which conversations are worth having"]
    ENC --> MOT["Engine<br/>rules in code + Claude"]
    VAL --> MOT
    DET --> AVI["Live nudge<br/>watcher + Claude"]
    MOT --> MOV["Attendee's phone<br/>you missed meeting"]
    MOT --> ORG["Organiser<br/>only figures of 5 or more"]
    MOT --> NOV["Nova Recruiter (MCP)<br/>what wasn't in the room"]
    NOV --> MOV
    AVI --> MOV
    DET --> SALA["The room, live"]
```

| Screen | What it shows |
|---|---|
| **The room** (projector) | The Nova House in 3D with people moving around, the huddles, the lines between people who are together and the live nudge. The **D** key turns the people into what is actually stored: a point on the floor |
| **The attendee's phone** | Who they were together with and who they missed meeting: why, what that person offers them and how to start. Below, what they were looking for and wasn't in the room, searched in Nova Recruiter. Double-opt-in introductions and a rating of the night |
| **The organiser** | The number, the room as an anonymous network, the figures of the night told by Claude, the heat map, comparing editions and a chat to ask questions about the data |

## What the code does and what Claude does

**The exact parts, in code. Claude reads the free text, decides and explains.**

| In code, no AI | With Claude |
|---|---|
| Who is left out: people who already know each other, people who were already together and, if someone is secretly looking for a job change, their current company (`app/motor/reglas.py`) | Before the event, which conversations are worth having, reading the whole room's sign-ups with their free text (`app/motor/valor.py`) |
| The facts about each pair: target company, overlapping periods at the same company and acquaintances in common | Afterwards, who each person missed meeting, ranked and explained, and the sentence of their summary (`app/motor/`) |
| The cap: nobody is recommended to more than 6 people | During the event, whether to nudge someone who has been alone for a while, about whom, and who can introduce them (`app/aviso/decidir.py`) |
| The people counts in the organiser's report, with a minimum of 5 | What to search for in Nova Recruiter and whom to pick from the results (`app/nova/buscar.py`) |
| When a nudge fires and the caps so it doesn't nag (`app/aviso/vigia.py`) | The organiser's report in ten lines and the chat about the night's data |

How we make it reliable:

- **Structured, validated output.** Everything Claude returns goes through a schema (pydantic) and our own checks: ids within the candidates, no duplicates, only the figures it was given, and nothing that gives away someone looking for a job change. If a check fails, it retries and tells Claude what failed; if it still fails, it is flagged and the slot is left empty. **It is never filled in by hand.**
- **Recorded by fingerprint.** Each response is stored with the fingerprint (a hash) of what it saw. The demo replays with no network and no keys. The **L** key makes a real call to Claude, with a key and network.
- **Repeatable.** We asked twice for the whole list of pairs worth meeting: both runs give the same verdict on 1,959 of 1,968 (99.5 %). This measures repeatability, not accuracy.
- **Cost in plain sight.** Every call logs its tokens and dollars in the `llamadas.jsonl` of its component.

Models: `claude-opus-5-5` in the engine, the nudge and Nova; `claude-fable-5-2` in the organiser's chat.

## Privacy by design

These are rules in the code, not promises in the pitch. They come from `docs/investigacion/legal.md`.

- **No faces, no audio and no stored video.** Vision runs on the laptop and only emits points in metres. In the Imou app, audio, recording and cloud are turned off.
- **Tracking by position and movement only.** No appearance-based recognition (ReID), which the European Data Protection Board treats as biometrics.
- **A name only for those who show their card.** Anyone who doesn't is a number: no stored trajectory and they don't appear on anyone's list.
- **For the organiser, no names or ids.** In their report, any figure under 5 people shows as "fewer than 5". The room network uses shuffled numbers.
- **Claude never sends anything.** It proposes; the person decides. Introductions need a yes from both sides, and a "no" is never shown.
- **Someone secretly looking for a job change** gets no one from their current company and is not recommended to anyone there, and validation rejects any text that hints at it.

## Who pays

- **User: the attendee.** On the way out they get who they were together with and 3 to 5 people they missed meeting. They don't pay.
- **Customer: the organiser who sells stands.** First, university job fairs; then, trade fairs and conferences. Proposal: **€150 per stand**, 5 % on a €3,000 stand, camera included.
- **Nova, pilot partner:** recurring events in more than 30 cities, with people who can say yes.
- **What Claude costs: $0.16 per attendee**: the two engine passes (what is worth it, $3.65, and "you missed meeting", $4.03) with the 48 Madrid attendees.

The numbers, competitor prices and sources are in [`pitch/negocio.md`](pitch/negocio.md).

## Quick start

The demo works **with no keys and no network**: what Claude decided is recorded in the repo. Only the **L** key, which calls Claude at that moment, needs a key and network.

You need Python 3.14 (the one on the demo machine and in CI). The versions in `requirements.txt` are pinned on purpose: with a different numpy, the simulated night comes out different and Claude's recorded responses can no longer be found.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\pip install -r requirements.txt
.venv/bin/python app/web/servidor.py          # Windows: .venv\Scripts\python app\web\servidor.py
```

The first time, it generates the simulated night. Then it prepares the night and prints the addresses:

| Screen | Address | Key |
|---|---|---|
| The room, for the projector (1920×1080) | `http://localhost:8000/` | 1 |
| Ignacio's phone on the way out | `http://localhost:8000/movil?p=R066&marco=1` | 2 |
| The organiser | `http://localhost:8000/organizador` | 3 |
| The server logs | `http://localhost:8000/logs` | 4 |

Room keys: **D** people ↔ data, **N** real view, **A** cinema camera, **S** nudge, **L** call Claude at that moment (needs a key and network), **space** pause, **R** back to 19:00, **← →** jump through the night. The other keys and the order of the demo are in [`app/web/NOTAS.md`](app/web/NOTAS.md).

Server options: `--avisos` (starts with the nudge on), `--vel 50` (the hour in 72 s), `--puerto 8000` and `--camara` (waits for the camera instead of the simulated night).

## Checks

The same ones CI runs on every push (Windows and Linux), with no keys:

```bash
python -m pytest                  # tests for every component (app/**/probar_*.py)
python -m app.motor comprobar     # the engine rules on the stored data: "all in order" («todo en orden»)
python -m app.aviso comprobar     # every nudge of the night has its decision recorded: "0 unrecorded" («0 sin grabar»)
```

On Windows, CI also regenerates the simulated night with seed 7 and checks that it is identical to the stored one. On Linux, it runs the stored night (`posiciones.jsonl.gz`) through the detector and checks that it gives the same encounters.

## With keys: Claude, Nova and the camera

Copy `.env.example` to `.env` in the root (it is not committed) and fill in what you use.

**Claude** (`ANTHROPIC_API_KEY`):

```bash
python -m app.motor.valor          # before the event: which conversations are worth having
python -m app.motor todo           # afterwards: profiles, "you missed meeting", summaries and report
python -m app.motor demo R066      # a single live call, for Ignacio
python -m app.aviso noche          # runs the night through the watcher and records what Claude decides
python -m app.aviso directo R051 37  # a real nudge: the room at minute 37, for Andrés
python -m app.motor coste          # what was spent, per pass
```

Anything already computed is reused by fingerprint; `--rehacer` requests everything again.

**Nova Recruiter**, through its MCP. Search tools only: no lists, campaigns or messages.

```bash
python -m app.nova.conectar        # once: signs in and saves the access in .env
python -m app.nova.buscar R066     # what Ignacio was looking for and wasn't in the room
```

**The real camera** (optional and heavy: about 2 GB with torch). Install `requirements-vision.txt`, set `IMOU_CODIGO` in `.env` and follow [`app/vision/NOTAS.md`](app/vision/NOTAS.md):

```bash
python app/web/servidor.py --camara    # 1. the web app, waiting for the camera
python -m app.vision.vision            # 2. from the camera to points in metres
```

## What we measured

| What | Figure | Detail |
|---|---|---|
| Huddle detector | F1 0.62 | In the simulated room, with 48 people in 60 m². On ConfLab, the best public dataset (48 people, 10 cameras), the average accuracy is 0.51 |
| "You weren't together" | 91 % correct | Of every 10 people the detector reports as not seen together, 9 really weren't |
| Vision | < 0.1 s | From frame to point on the web app. It detects about 20 frames per second with YOLO 11n on the Intel GPU (OpenVINO) |
| Calibration | 20-30 cm | Position error next to the pillars and on the carpet (about 40 cm against the back wall) |
| Cards | up to 8 m | Reading distance of the 12 cm ArUco marker with the Imou (simulated) |
| What is worth it | $3.65 | The list for the 48 people, once before the event (49 calls, tests included) |
| "You missed meeting" | $4.03 | The whole pass: 149 calls in about 5 and a half minutes |
| Live nudge | $0.03 per query | $0.99 for the whole night for 48 people. Median of 7.4 s per decision |
| Demo call | $0.04 | About 12 s with a warm cache |

The sources, and what we could not measure, are in each component's `NOTAS.md`.

## What is real and what is simulated

| Real | Simulated |
|---|---|
| What Claude decides and writes | The night: the 48 Madrid people moving around the Nova House for one hour |
| The huddle detector, measured against the simulator's ground truth | The profiles: the organisers' kit, 200 profiles with made-up names and companies and simulated answers |
| The camera in the corner, which sends positions in metres through the same server | |
| The search in Nova Recruiter | |

The simulated night knows who was really with whom, and that is what lets us measure how accurate the detector is.

<p align="center">
  <img alt="Putting the Imou camera up in the corner of the Nova House" src="docs/fotos/subiendo-la-camara.jpg" height="320">
  <img alt="A laptop showing the Imou image with the room calibration on top" src="docs/fotos/noche.jpg" height="320">
</p>
<p align="center"><sub>The real camera: putting it up in the corner of the Nova House and, later that night, its image on the laptop with the calibration on top (the floor grid and the pillars)</sub></p>

## Repository layout

```
app/
├── simulador/   the simulated night and the huddle detector, measured against the ground truth
├── vision/      from the Imou camera to points in metres: detection, tracking and calibration
├── motor/       which conversations were worth having and whom each person missed meeting
├── aviso/       the live nudge: the watcher (code) and the decision (Claude)
├── nova/        the search in Nova Recruiter through its MCP
├── web/         the server (FastAPI and WebSocket) and the screens, no build step
└── tarjetas/    the cards with an ArUco marker so the camera can name those who want it
docs/            architecture, how we got to the idea, prior research and photos from the hackathon
kit/             the hackathon data (200 answers to the Nova survey)
pitch/           slides, script, business and likely questions (also in English)
marca/           brand guide, styles and logos
web-marca/       the public website (on GitHub Pages) and the browser demo
pruebas/         the vision tests from before we got to the room
```

The vision model weights and the videos are not in the repo. How to download them is in [`docs/investigacion/herramientas-vision.md`](docs/investigacion/herramientas-vision.md).

## Documentation

| Document | What it covers |
|---|---|
| [`docs/arquitectura.md`](docs/arquitectura.md) | How the pieces fit together, the formats they pass and the decisions taken |
| [`app/simulador/NOTAS.md`](app/simulador/NOTAS.md) | How the simulated people move and how accurate the detector is |
| [`app/vision/NOTAS.md`](app/vision/NOTAS.md) | The camera: detection, tracking, calibration and what was measured |
| [`app/motor/NOTAS.md`](app/motor/NOTAS.md) | The rules, the prompts, the validation and the cost |
| [`app/aviso/NOTAS.md`](app/aviso/NOTAS.md) | The watcher, the caps, what is recorded and the cost of the live nudge |
| [`app/web/NOTAS.md`](app/web/NOTAS.md) | The server, the screens, the keys and the order of the demo |
| [`app/tarjetas/NOTAS.md`](app/tarjetas/NOTAS.md) | At what distance each card can be read |
| [`docs/ideas.md`](docs/ideas.md) and [`docs/investigacion/`](docs/investigacion/) | How we got to the idea: competition, legal, forums and tools |
| [`pitch/`](pitch/) | Slides, 5-minute script, business and likely questions. In English: `slides-en.html`, `slides-en.pdf`, `script-en.md` and `questions-en.md` |

## How we built it

In 48 hours, with several Claude Code sessions in parallel, one per component, each on its own branch. The shared rules are in [`CLAUDE.md`](CLAUDE.md), and each component's `NOTAS.md` works as the handover between sessions: how to run it, what was decided and why, what is measured and what is missing. Every change goes in through a pull request with a "Verified" («Comprobado») section, and is reviewed by new sessions, without the context of whoever made it, scoring it against the hackathon rubric.

<p align="center">
  <img alt="The work table with four laptops" src="docs/fotos/mesa.jpg" height="320">
  <img alt="Buying tape at a corner shop to hold the camera" src="docs/fotos/comprando-cinta.jpg" height="320">
</p>
<p align="center"><sub>Four laptops and several Claude Code sessions in parallel · and what the code doesn't do: going out for tape to hold the camera up</sub></p>

## Thanks

<p align="center">
  <img alt="The team setting up the camera at the Nova House" src="docs/fotos/selfie-camara.jpg" width="640">
</p>

Thank you to **[Nova](https://novatalent.com)** ([@Nova-Talent](https://github.com/Nova-Talent)), **[Claude Community](https://claude.com/community)** ([@anthropics](https://github.com/anthropics)) and **[Karumi](https://karumi.ai)** ([@karumi-inc](https://github.com/karumi-inc)) for this opportunity: a weekend at the Nova House to build something real, with Claude credits, good food and the patience to let us put a camera up on the wall.

## Team and license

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

Code under the [MIT](LICENSE) license. The data in `kit/` belongs to the hackathon (Nova). The room uses [force-graph](https://github.com/vasturiano/force-graph) (MIT), copied into `app/web/estatico/vendor/` so it works offline.

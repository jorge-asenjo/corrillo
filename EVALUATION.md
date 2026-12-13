# Evaluation guide: rubric → evidence

Verify everything: `python -m app.comprobar` (no API keys, no network; `--rapido` skips the alerts check).

Output of that command on this branch (Windows, Python 3.14):

```
Summary
PASS  pytest: 212 tests passed  (37.3 s)
PASS  engine rules (app.motor comprobar): 'todo en orden', no broken rule  (17.1 s)
PASS  stored night (posiciones.jsonl.gz) -> detector: 397 items, identical to encuentros.json  (54.3 s)
PASS  alerts (app.aviso comprobar): every alert of the night has its recorded decision, 0 unrecorded  (48.3 s)
SKIP  night regeneration (simulador.py): not run, it rewrites app/simulador/salida; the CI runs it on Windows
All checks passed.
```

## Works live

| What | Where | How to check |
|---|---|---|
| Browser demo of the night, with the decisions Claude recorded, no keys needed | [README.md#L19](README.md#L19) | https://jorge-asenjo.github.io/vision-network/demo/ |
| 212 pytest tests pass | [pytest.ini](pytest.ini) (tests live next to the code as `app/**/probar_*.py`) | `python -m pytest -q` |
| CI runs on Windows (regenerates the night with seed 7 and checks it with `git diff --exit-code`) and on Linux (reads the stored night) | [.github/workflows/pruebas.yml#L24-L37](.github/workflows/pruebas.yml#L24-L37), [#L51-L57](.github/workflows/pruebas.yml#L51-L57) | https://github.com/jorge-asenjo/vision-network/actions/workflows/pruebas.yml |
| The stored night (`posiciones.jsonl.gz`) run through the detector gives the stored `encuentros.json` exactly (397 pairs) | [.github/workflows/pruebas.yml#L69-L76](.github/workflows/pruebas.yml#L69-L76), [app/comprobar.py](app/comprobar.py) | `python -m app.comprobar --rapido` |
| Key L calls Claude live during the demo; everything else runs from recorded output | [app/aviso/en_sala.py#L84-L97](app/aviso/en_sala.py#L84-L97), [README.md#L138-L140](README.md#L138-L140) | `python -m app.aviso comprobar` (recorded); key L needs `ANTHROPIC_API_KEY` |

## Technical depth

| What | Where | How to check |
|---|---|---|
| Group detector measured against the simulated ground truth: F1 0.62 (210 hits, 187 invented, 68 missed, of 278 true pairs of 60 s or more) | [app/simulador/NOTAS.md#L70-L76](app/simulador/NOTAS.md#L70-L76) | `python -m app.comprobar --rapido` |
| Worthwhile pairs that met: the camera says 22 of 65, the simulator's ground truth says 17 of 65 | [README.md#L61](README.md#L61), [pitch/preguntas.md#L41-L47](pitch/preguntas.md#L41-L47) | `python -m app.motor comprobar` |
| "You did not meet" is right 663 of 731 times (91 %); always saying "no" would be right 850 of 1,128 (75 %) | [pitch/preguntas.md#L43](pitch/preguntas.md#L43), [app/simulador/NOTAS.md#L86](app/simulador/NOTAS.md#L86) | read the linked lines |
| Engine rules checked offline (`todo en orden`, no `ROTA`) | [.github/workflows/pruebas.yml#L62-L67](.github/workflows/pruebas.yml#L62-L67) | `python -m app.motor comprobar` |

## Use of Claude

| What | Where | How to check |
|---|---|---|
| Model `claude-opus-5-5` for the engine and the live alerts; `claude-fable-5-2` for the web chat | [app/motor/llm.py#L19](app/motor/llm.py#L19), [app/aviso/decidir.py#L31](app/aviso/decidir.py#L31), [app/web/servidor.py#L1193](app/web/servidor.py#L1193) | `grep -rn "claude-" app --include=*.py` |
| Structured output with a JSON schema built from the Pydantic model | [app/motor/llm.py#L101-L102](app/motor/llm.py#L101-L102), [app/motor/esquemas.py](app/motor/esquemas.py) | `python -m pytest -q app/motor` |
| Own validation after the schema, and up to 2 retries that tell Claude why the previous answer failed | [app/motor/llm.py#L20](app/motor/llm.py#L20), [app/motor/llm.py#L112-L180](app/motor/llm.py#L112-L180) | `python -m pytest -q app/motor/probar_llm.py` |
| Refusals (`stop_reason == "refusal"`) are not retried | [app/motor/llm.py#L161-L162](app/motor/llm.py#L161-L162) | `python -m pytest -q app/motor/probar_llm.py` |
| Prompt caching on the system block and cost per call (input, output, cache write, cache read) | [app/motor/llm.py#L21-L22](app/motor/llm.py#L21-L22), [#L56-L96](app/motor/llm.py#L56-L96), [#L105-L108](app/motor/llm.py#L105-L108) | `python -m pytest -q app/motor/probar_llm.py` |
| Every alert of the night has its decision recorded (0 unrecorded) | [app/aviso/decidir.py](app/aviso/decidir.py), [app/aviso/salida/](app/aviso/salida/) | `python -m app.aviso comprobar` |

## Use of Nova data: kit and MCP

| What | Where | How to check |
|---|---|---|
| The 200-person kit is in the repo; the night uses the 48 whose city is Madrid, because the event is one hour at the Nova House in Madrid | [kit/LEEME.md#L5](kit/LEEME.md#L5), [app/motor/kit.py#L65-L66](app/motor/kit.py#L65-L66), [README.md#L57](README.md#L57) | `python -c "import csv;r=list(csv.DictReader(open('kit/csv/respuestas.csv',encoding='utf-8')));print(len(r),sum(x['ciudad']=='Madrid' for x in r))"` → `200 48` |
| Real calls to the Nova Recruiter MCP: `agent_search_criteria`, then `search_execute` | [app/nova/buscar.py#L148-L169](app/nova/buscar.py#L148-L169), [app/nova/conectar.py#L35](app/nova/conectar.py#L35) | `python -m pytest -q app/nova` |
| One recorded Nova search per attendee: 48 files | [app/motor/salida/](app/motor/salida/) | `ls app/motor/salida/nova_*.json \| wc -l` → `48` |

## Business

| What | Where | How to check |
|---|---|---|
| User: the attendee (free). Customer: the organizer who sells stands | [README.md#L129-L132](README.md#L129-L132), [pitch/negocio.md#L24-L28](pitch/negocio.md#L24-L28) | read the linked lines |
| Price proposal: 150 € per stand (5 % of a 3,000 € stand) | [pitch/negocio.md#L38-L45](pitch/negocio.md#L38-L45) | read the linked lines |
| Example: Forempleo (UC3M), 158 stands × 150 € = 23,700 € per edition | [pitch/negocio.md#L28](pitch/negocio.md#L28), [#L48](pitch/negocio.md#L48) | read the linked lines |
| Claude cost: 0.16 $ per attendee (3.65 $ + 4.03 $ for 48 attendees); live alert 0.03 $ per query | [README.md#L134](README.md#L134), [README.md#L215-L218](README.md#L215-L218), [app/motor/NOTAS.md#L70-L74](app/motor/NOTAS.md#L70-L74) | read the linked lines |

## Pitch

| What | Where | How to check |
|---|---|---|
| Slides (Spanish and English, PDF) | [pitch/diapositivas.pdf](pitch/diapositivas.pdf), [pitch/slides-en.pdf](pitch/slides-en.pdf) | open the PDFs |
| Script in English | [pitch/script-en.md](pitch/script-en.md) | open the file |
| Expected questions and answers in English | [pitch/questions-en.md](pitch/questions-en.md) | open the file |

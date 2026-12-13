# Motor de «te faltó conocer»: notas

## Cómo se ejecuta

Desde la raíz del proyecto, con el `.venv`:

```
.venv\Scripts\python -m app.motor todo            # perfiles, recomendaciones, resúmenes e informe
.venv\Scripts\python -m app.motor demo R066       # la llamada en directo de la demo
.venv\Scripts\python -m app.motor comprobar       # repasa las reglas sobre lo guardado, sin llamar a Claude
.venv\Scripts\python -m app.motor coste           # lo gastado, por pasada
.venv\Scripts\python -m app.motor.valor           # qué conversaciones valen la pena, antes del evento
.venv\Scripts\python -m app.motor.valor --comprobar   # repasa esos veredictos, sin llamar a Claude
```

Credenciales: `ant auth login` (ya instalado en `~\.local\bin`) o `ANTHROPIC_API_KEY` en el `.env` de la raíz.

Lo ya calculado se reutiliza. Si cambia `encuentros.json`, se recalculan solas las recomendaciones y las frases. `--rehacer` lo recalcula todo.

## Qué entra y qué sale

Entra `app/simulador/salida/encuentros.json` si existe. Si no, `datos/encuentros_falso.json` (de prueba). Con `--encuentros RUTA` se elige otro.

En `salida/`:

| Archivo | Qué es |
|---|---|
| `perfiles.json` | Un perfil por persona, formato de docs/arquitectura.md |
| `candidatos.json` | Lo que devolvió Claude: hasta 8 por persona, con el porqué de cada regla, `mutuo` y `fuerza` |
| `recomendaciones.json` | Lista plana con el formato de docs/arquitectura.md, después del tope |
| `resumenes.json` | Por persona: `frase`, `coincidiste`, `te_falto`, `personas_conocidas`, `personas_nuevas` |
| `informe.json` | `cifras` (etiqueta → valor ya redactado) y `lineas` (el texto de Claude) |
| `marcas.json` | Lo que no pasó la validación, por paso. Vacío si todo fue bien |
| `coste.json`, `llamadas.jsonl` | Tokens y dólares de la última pasada, y el registro de cada llamada |

## Quién hace qué

- **Código (`reglas.py`):** quién queda fuera (ya se conocen, ya coincidieron, discreción), los hechos de cada pareja (empresa de P26, etapas a la vez en la misma empresa, conocidos en común), el tope, `en_comun`, las cifras del informe y la validación.
- **Claude (`prompts.py`, `llm.py`):** resume P11 y P25, lee el texto libre de toda la sala, ordena a los candidatos y explica cada regla, escribe la frase del resumen y cuenta las cifras del informe.
- **Validación:** todo lo que devuelve Claude pasa por el esquema y por comprobaciones propias (ids dentro de los candidatos posibles, sin repetidos, sin ids en los textos, cifras del informe solo las que se dieron, sin nombres en el informe, sin «hablar»). Si falla, se reintenta dos veces diciéndole por qué. Si sigue fallando, se marca y ese hueco queda vacío.

## Decisiones que conviene saber

- **Discreción en los dos sentidos.** Quien busca cambio no recibe a nadie de su empresa actual y tampoco le sale a nadie de su empresa actual. Además, a quien es discreto no se le propone como puente un compañero de empresa (`en_comun` lo quita).
- **De una persona discreta no se cuenta que busca cambio.** El prompt lo pide y el código lo comprueba con una lista de expresiones. Es una red de seguridad, no una garantía.
- **Tope: 6.** Nadie sale recomendado a más de 6 personas y cada una recibe 5 como mucho. Se reparte por rondas: primero el primer candidato de todos, luego el segundo. Están en `reglas.py` (`TOPE`, `POR_PERSONA`).
- **Las de fuerza «baja» no se enseñan.** Por eso alguien puede recibir menos de 4.
- **Un solo modelo.** `claude-opus-5-5`, sin modelo de reserva. Si Claude se niega a contestar, se marca.
- **La caché dura 5 minutos.** La sala entera va delante de cada petición. Antes de la demo, lanzar `demo` una vez para dejarla caliente: la segunda sale más rápida y más barata.
- **La demo no toca lo guardado.** Escribe `salida/demo_R066.json` y no aplica el tope, porque es una sola persona.

## Para quien toque los formatos

- El perfil lleva `ofrece_texto` y `contrata`, que están en la tabla de docs/arquitectura.md pero no en su ejemplo.
- `resumenes.json` e `informe.json` no estaban definidos en docs/arquitectura.md. Su forma está en `esquemas.py` (`Resumen`, `Informe`).
- El motor cree lo que diga `encuentros.json`: cualquier pareja que aparezca cuenta como «ya coincidieron» y queda fuera. Si el detector saca parejas de más, quedan menos candidatos por persona.

## Qué conversaciones valían la pena (`valor.py`)

El número del organizador («de las que valían la pena, cuántas coincidieron en un corrillo 60 s o más») necesita una lista de parejas que valen. La hace Claude antes del evento; antes la hacían cinco reglas fijas sobre las casillas (siguen en `app/simulador/valor.py --reglas`).

- **Qué ve Claude:** las fichas de toda la sala (las mismas de «te faltó conocer», con el texto libre) y, por cada persona lectora, la lista de las que no conoce, con el hecho de la P26 ya calculado. No ve los encuentros.
- **Qué devuelve:** un veredicto por candidato (`persona`, `porque`, `motivos`, `nivel` alta, media o no). 48 llamadas, unas 41 personas por llamada, 1.968 veredictos. Cada pareja se juzga desde los dos lados; vale si vale para uno.
- **Lo exacto, en código:** quién queda fuera (ya se conocen, discreción), el hecho de la P26 y la validación: un veredicto por candidato, sin repetidos ni ids de fuera, «no» sin motivos y «vale» con alguno, «empresa objetivo» solo con el hecho comprobado y textos de 240 caracteres como mucho y sin ids. Si falla, se reintenta diciéndole por qué; si vuelve a fallar, la persona queda marcada y `app/simulador/valor.py` se niega a contar (no se rellena a mano).
- **Caché:** cada persona guarda la huella de lo que vio (sala, prompt, modelo, esfuerzo y esquema). Si nada cambia, no se vuelve a pedir; `--rehacer` lo pide todo.
- **Modelo:** `claude-opus-5-5`, esfuerzo medio, con la sala en la caché de la API (la primera llamada va sola para escribirla).
- **Lo guardado:** `salida/valor_claude.json`. `app/simulador/valor.py` lo lee y escribe `valor.json` sin llamar a la API; la demo no llama a Claude.
- **Comparación con las reglas:** `app/simulador/valor_comparar.py` → `app/simulador/salida/valor_comparacion.md`. Pruebas: `app/simulador/probar_valor.py`.

Lo que salió con las 48 de Madrid: valen 65 de las 984 parejas que no se conocían (las reglas daban 135) y coincidieron en un corrillo 60 s o más 22 (34 %). Ignacio y Andrés valen («alta», para Ignacio: busca médicos de familia que le deriven pacientes) y no coincidieron. Costó 3,65 $ en 49 llamadas, pruebas incluidas, sin ningún reintento por validación. La primera pasada se cortó a mitad; al relanzarla, por las huellas, solo se pidieron las 29 personas que quedaban.

**¿Sale lo mismo si se le pide otra vez?** Se pidió otra pasada entera igual (`--repeticion`, guardada en `salida/valor_claude_repeticion.json`, no cuenta para el número). Las dos pasadas dan el mismo veredicto en 1.959 de 1.968 (99,5 %); esto mide la repetibilidad, no el acierto: 65 parejas en la primera y 62 en la segunda, 61 en las dos, y las 15 de nivel alto en las dos. Ignacio y Andrés valen en las dos.

## Coste (pasada del 12-dic, 10:46 a 10:52, con las 48 de Madrid)

| Paso | Llamadas | Dólares |
|---|---|---|
| Perfiles | 48 | 0,28 |
| Recomendaciones | 52 (4 reintentos por validación) | 3,28 |
| Frases de los resúmenes | 48 | 0,43 |
| Informe | 1 | 0,04 |
| **Pasada entera** | 149 | **4,03** |

Unos 5 minutos y medio. Casi todo el coste de las recomendaciones es la salida de Claude (115.000 tokens, 2,29 $); la sala entera se lee de la caché (2,1 millones de tokens, 0,43 $). La llamada de la demo cuesta 0,04 $ con la caché caliente y 0,24 $ en frío, y tarda unos 12 segundos.

## Lo que se vio en esa pasada

- **Salen pocas recomendaciones: 86 para 46 personas, y solo 4 personas reciben 4.** La causa principal está fuera del motor: el `encuentros.json` de ese momento traía 676 parejas, cuando la verdad del simulador eran 251. Como toda pareja que aparece queda fuera, a cada persona le quedaban entre 9 y 31 candidatos (con la verdad serían entre 26 y 40). Subir el umbral de segundos no lo arregla: las parejas de más no son las más cortas.
- **Claude es exigente.** De 121 candidatos devueltos, 33 son de fuerza «baja» y no se enseñan. Andrés (R051) y Noelia (R067) se quedan sin ninguna por eso.
- **El tope casi no actúa.** Solo dejó fuera 2 recomendaciones (las dos, a Diego F., CTO, que ya salía 6 veces).
- **El razonamiento que se ve en la demo viene en inglés.** Es el resumen que da la API y no obedece a pedirlo en español. Los textos para el asistente sí salen en español.
- **Ojo con el caso de Ignacio.** Andrés le sale porque en ese archivo no coinciden. Si en una simulación nueva coinciden un minuto o más, el código lo quita de su lista. El simulador dice que pasa en 2 de 10 semillas.
- Algún texto trae una falta («propónle»). No se corrige a mano: si molesta, se relanza esa persona con `--rehacer`.

## El informe del organizador y el lazo (13-dic, rama s3-organizador)

**Qué ha cambiado en el informe (`reglas.cifras_informe`).**
- Empieza por el número de la pantalla, contado con los encuentros de la noche: 22 de 65 conversaciones que valían la pena coincidieron en un corrillo 60 s o más, 21 de 48 personas se fueron sin ninguna (6 de ellas no tenían ninguna) y 40 de 43 de las que no coincidieron están en el «te faltó conocer» de alguno de los dos (`cifras_valor`, con `lazo.py`).
- El tiempo con conocidos sigue, porque lo leen «Comparar ediciones» y las ideas del organizador (`/tiempo de coincidencia.*conocidos/i`). Es el de los encuentros que detectó la cámara (35 %, igual que `detector.pct_tiempo_con_conocidos` de `app/simulador/salida/cifras.json`), y la etiqueta lo dice y avisa de que se queda corto. La verdad del simulador es el 54 %: lo que el detector se inventa es casi siempre un desconocido del corrillo de al lado.
- Fuera «Personas que coincidieron con 3 o más personas nuevas» (48 de 48): decía que la mezcla fue mejor de lo que fue.
- «Parejas que ya se conocían antes del evento» pasa a «… y coincidieron: 92 de 144». Es la cifra que menos se desvía de la verdad (105).
- Las líneas del informe se ven en el organizador, en el panel «La noche, en frases».

**El lazo (`lazo.py`, `/api/lazo`).** Cruza la lista de antes del evento (`valor.json`) con `recomendaciones.json`, sin llamar a Claude. De las 43 que no pasaron, 40 están en algún «te faltó conocer». De las 3 que no: 2 las quitó el tope y 1 quedó en fuerza «baja». De las 103 recomendaciones, 52 estaban en la lista (43 por la persona que la recibe). En el móvil van primero y marcadas; Andrés sigue el primero de Ignacio.

**Pruebas.** `probar_reglas.py` (27: discreción, tope, `_DELATA`, «menos de 5» y lo guardado) y `probar_lazo.py` (12).

**Llamadas.** Solo `python -m app.motor informe`, tres veces. Van aquí y no en `llamadas.jsonl` ni en `coste.json`, que no se subieron para no chocar con otras sesiones.

| Pasada | Llamadas | Dólares | Por qué |
|---|---|---|---|
| 20261213-124033 | 1 | 0,038 | Cifras nuevas del informe |
| 20261213-124810 | 2 (1 reintento por validación) | unos 0,06 | La etiqueta del número, sin nombrar a la IA |
| 20261213-125320 | 1 | 0,028 | Vuelve el tiempo con conocidos, con la etiqueta de la cámara |
| **Total** | 4 | **unos 0,13** | |

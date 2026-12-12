# Motor de «te faltó conocer»: notas

## Cómo se ejecuta

Desde la raíz del proyecto, con el `.venv`:

```
.venv\Scripts\python -m app.motor todo            # perfiles, recomendaciones, resúmenes e informe
.venv\Scripts\python -m app.motor demo R066       # la llamada en directo de la demo
.venv\Scripts\python -m app.motor comprobar       # repasa las reglas sobre lo guardado, sin llamar a Claude
.venv\Scripts\python -m app.motor coste           # lo gastado, por pasada
```

Credenciales: `ant auth login` (ya instalado en `~\.local\bin`) o `ANTHROPIC_API_KEY` en el `.env` de la raíz.

Lo ya calculado se reutiliza. Si cambia `encuentros.json`, se recalculan solas las recomendaciones y las frases. `--rehacer` lo recalcula todo.

## Qué entra y qué sale

Entra `app/simulador/salida/encuentros.json` si existe. Si no, `datos/encuentros_falso.json` (de prueba). Con `--encuentros RUTA` se elige otro.

En `salida/`:

| Archivo | Qué es |
|---|---|
| `perfiles.json` | Un perfil por persona, formato de arquitectura.md |
| `candidatos.json` | Lo que devolvió Claude: hasta 8 por persona, con el porqué de cada regla, `mutuo` y `fuerza` |
| `recomendaciones.json` | Lista plana con el formato de arquitectura.md, después del tope |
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

- El perfil lleva `ofrece_texto` y `contrata`, que están en la tabla de arquitectura.md pero no en su ejemplo.
- `resumenes.json` e `informe.json` no estaban definidos en arquitectura.md. Su forma está en `esquemas.py` (`Resumen`, `Informe`).
- El motor cree lo que diga `encuentros.json`: cualquier pareja que aparezca cuenta como «ya coincidieron» y queda fuera. Si el detector saca parejas de más, quedan menos candidatos por persona.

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

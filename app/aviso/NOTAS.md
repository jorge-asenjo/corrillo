# Aviso en directo: notas

Hoy Claude trabaja al acabar la noche: a cada asistente le dice a quién le faltó conocer. Esto es la parte en directo. Cuando alguien lleva un rato solo, Claude mira la sala en ese momento y decide si le avisa, de quién y con qué frase. También puede decidir no avisar.

## Cómo se usa

En la sala (`app/web/servidor.py`):

| Tecla | Qué hace |
|---|---|
| **S** | Enciende o apaga el aviso. Al encenderlo, la noche simulada vuelve a las 19:00 (el vigía tiene que verla entera para dar con lo grabado). Apagado, la sala queda exactamente como estaba |
| **L** | Llamada de verdad a Claude, ahora mismo, con la sala de ese instante, por quien recibió el aviso que se ve (o por Andrés). Necesita red. No cuenta para los topes |

También `servidor.py --avisos` (arranca encendido). El móvil de cada uno (`/movil?p=R051`) enseña arriba su último aviso. Con el aviso apagado, no sale nada.

Desde la raíz:

```
python -m app.aviso ver                 # los disparos de la noche simulada, sin llamar a Claude
python -m app.aviso noche               # pasa la noche con Claude y graba lo que decide (salida/noche.json)
python -m app.aviso comprobar           # reproduce la noche con lo grabado: todo disparo tiene su decisión
python -m app.aviso directo R051 37     # una llamada de verdad: la sala del minuto 37, para Andrés
python -m unittest app.aviso.probar_aviso -v
```

## Quién hace qué

**Código (`vigia.py`), lo exacto:**
- **Quién está y dónde:** lo que dice el detector en ese instante. Solo pistas con nombre (las que han enseñado su tarjeta). El sitio se dice con los muebles de `casa.json` («en el sofá azul de la pared de ladrillo»).
- **El disparador:** 4 minutos solo, o en pareja con alguien que ya conocía. Un corrillo de tres o más, aunque sean conocidos, es un grupo y no se le molesta.
- **A quién conoces:** las relaciones del kit y quien ya lleva 60 s contigo esta noche (lo mismo que cuenta el detector como encuentro). Esa gente no sale como candidata.
- **Los topes, para no dar la lata:** a cada persona, 2 avisos por noche y 15 minutos entre uno y otro. Si Claude decide no avisar, no se vuelve a mirar a esa persona en 8 minutos, y como mucho se pregunta 3 veces por noche por ella. A nadie se le propone dos veces la misma persona. A nadie se le manda gente más de 3 veces por noche ni más de una vez cada 10 minutos. Y 4 consultas por minuto en toda la sala.
- **Discreción:** la misma regla que el motor (`reglas.motivo_fuera`). Además, la frase no puede insinuar que una persona discreta busca cambio.
- **Permisos:** solo recibe avisos quien los ha pedido, y solo sale como candidato (o como puente) quien ha dicho que sí a que se diga dónde está. En la demo están simulados en `datos/permisos.json` (el kit no los trae); Ignacio y Andrés han dicho que sí.

**Claude (`decidir.py`), el juicio:** recibe la foto del momento (quién es la lectora, cuánto lleva así, los candidatos con su sitio, a qué distancia, si están solos o en un corrillo de cuántos y desde hace cuánto, conocidos en común en la sala) y las fichas de toda la sala. Decide si avisa, de quién, quién puede presentarlos y la frase que llega al móvil.

**Validación:** esquema fijo (`Decision`) y comprobaciones propias. La persona tiene que estar entre los candidatos y el puente entre sus conocidos comunes en la sala. La frase lleva el nombre del candidato, tiene 220 caracteres como mucho, sin ids, sin «hablar» y sin nombrar a nadie más. Si dice un sitio, tiene que ser el del candidato o el del puente. Si falla, se reintenta dos veces diciéndole por qué; si sigue fallando, no se avisa. Nunca se rellena a mano.

## Grabado y en directo

- **En el proyector no depende de la red.** La noche simulada siempre da los mismos disparos (las horas son las de la noche, no las del reloj del portátil). Cada decisión de Claude se guarda con la clave de la foto que vio (`vigia.clave`, un hash). Al reproducir la noche, la misma foto da la misma clave y se enseña lo grabado. La tarjeta dice «reproducido de lo grabado», con lo que tardó y costó la llamada original.
- **Si un disparo no está grabado** (otra noche o la cámara), se pregunta a Claude en directo, en un hilo aparte, y el aviso sale cuando llega. Sin red, ese disparo se queda sin aviso. Nada de esto puede parar la sala: si el aviso falla, se apaga solo y la noche sigue.
- **La noche no se ha regenerado.** `posiciones.jsonl` y `encuentros.json` siguen igual.
- Si se cambia el prompt, `comprobar` avisa y hay que volver a pasar `noche`.

## Coste y tiempo (medidos, noche del kit)

`claude-opus-5-5`, esfuerzo `low`, con el prompt de sistema (instrucciones y las 48 fichas, unos 41.000 tokens) en caché. Cada consulta manda solo la foto del momento, unos 2.500-3.200 tokens.

- 31 consultas en la noche: 17 avisos y 14 veces sin aviso. Ninguna se quedó sin decisión. Una necesitó un reintento.
- **0,032 $ por consulta y unos 0,06 $ por aviso enviado** (contando las consultas que acaban en «no»). 0,99 $ la noche entera, para 48 personas.
- La primera consulta escribe la caché: 0,23 $. Las demás la leen.
- Tiempo: mediana de 7,4 s (entre 1,9 y 13,8 s). Para un aviso a quien lleva cuatro minutos solo, sobra.
- Cada llamada queda apuntada en `salida/llamadas.jsonl` (tokens y dólares).

## Ignacio y Andrés

El detector no los junta en toda la noche. Andrés pasa de 19:32 a 19:36 en pareja con Gonzalo (se conocían de antes), así que a las 19:36 le salta el aviso. Claude elige a Ignacio entre 19 candidatos: «Ignacio busca médicos de familia que le deriven pacientes. Está cerca de la barra, bajo la tele, en un corrillo de cinco desde hace seis minutos. Gonzalo, que está contigo, le conoce.» De 19:38 a 19:46 Andrés está en el sofá azul de la pared de ladrillo e Ignacio a 2 o 3 metros, en la alfombra gris, y no coinciden.

Cómo contarlo sin contradecir la historia: **la noche se grabó antes de que existiera el aviso**. La gente simulada no lo recibió, así que no reacciona. La tarjeta enseña lo que le habría llegado a Andrés a las 19:36 (entonces, a 5,3 m) y, debajo, la distancia de ahora y los minutos juntos (cero). Se ve cómo se quedan a dos metros sin conocerse.

## Privacidad

- Sin caras, sin audio, sin vídeo guardado: el aviso solo usa lo que ya guarda el detector (puntos y tiempos de quien ha enseñado su tarjeta).
- La foto de la tarjeta es la de la inscripción, nunca de la cámara. El kit no trae fotos: en la demo, iniciales.
- Decir dónde está alguien con nombre pide su sí (`no_ubicable`). Sin ese sí, no sale como candidato ni como puente, y la validación rechaza una frase que lo nombre.
- Claude no envía nada a terceros. El aviso solo le llega a quien lo pidió; al otro no se le dice nada. Decide la persona.
- El organizador no ve los avisos con nombres.

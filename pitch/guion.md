# Guion del pitch (5 minutos)

En inglés: `pitch/script-en.md`, `pitch/slides-en.html` y `pitch/questions-en.md`. Si se consigue la frase de un organizador de verdad, va en la línea `const CITA = '', QUIEN = '';` de las dos diapositivas (vacía, no sale).

Diapositivas: `pitch/diapositivas.html`, 5 hojas (problema, usuario, producto, negocio y siguientes pasos). Es un solo archivo que funciona sin internet; el PDF de la entrega es `pitch/diapositivas.pdf`. La demo va en directo sobre la sala (`http://localhost:8000/`), no en vídeo, y lleva una llamada a Claude en directo (tecla **L**). Teclas de la sala: `app/web/NOTAS.md`.

Las cifras salen de `app/simulador/salida/valor.json`, `cifras.json`, `comparacion.json`, `valor_comparacion.json` y `app/motor/salida/informe.json`. Las diapositivas leen `valor.json` al montarse: si se vuelve a pasar el motor o el simulador, hay que volver a montarlas y repasar las cifras de este guion antes de ensayar.

## Antes de empezar

- Servidor arrancado con `python app/web/servidor.py --avisos` (y `--publica …` si va el QR), con el `posiciones.jsonl` del portátil de la demo (el de `encuentros.json`). Con otra noche, Ignacio y Andrés sí coinciden y la historia no cuadra.
- **En los 3 minutos antes de salir**, en otra terminal: `python -m app.aviso directo R051 37`. Calienta la caché de Claude y comprueba la red. Si escribe una decisión, hay red: la llamada en directo va. Si falla, plan B (abajo). Si se calienta antes de tiempo no pasa nada: la llamada tarda lo mismo y cuesta 0,23 $ en vez de 0,03 $.
- Dos pestañas y nada más: las diapositivas y la sala en `/?estilo=real&cine=1` (vista real y cámara de cine). Las teclas 2 y 3 abren el móvil y el organizador desde la sala.
- Pantalla completa con **F11**, que vale para las dos pestañas. Se cambia de una a otra con **Ctrl+Tab**.
- Proyector a 1920×1080. Pulsar F en la sala una vez en el ensayo para ver los fps y volver a quitarlo.
- Plan B, si la sala no arranca: el vídeo de 1 minuto. Decirlo en voz alta.

**En la sala, tres teclas prohibidas durante el pitch:**
- **S** apaga el aviso en directo (y, al volver a encenderlo, la noche vuelve a las 19:00).
- **←** y **→** saltan 5 minutos y el aviso empieza de cero: la tarjeta de Andrés ya no sale de lo grabado.
- El botón de avanzar del mando manda **→**. En la sala, el mando no se toca.

## Teclas de las diapositivas

- **→**, espacio, Enter o el botón de avanzar del mando: siguiente paso. **←**: el anterior.
- En todo el pitch son 6 pulsaciones. La 2 y la 4 tienen un paso dentro (Andrés y «Pagan las ferias»).
- **1** a **5**: salta a esa hoja. Para las preguntas, **4** deja el número en pantalla.
- No hay nada que pulsar con el ratón, y el cursor no se ve.

## Por bloques

| Tiempo | Diapositiva o pantalla | Qué se dice | Tecla |
|---|---|---|---|
| 0:00–0:28 | 1 · El problema | Quien organiza un evento paga por juntar a la gente en una sala, y no sabe si se ha conocido. Cuenta inscritos y encuestas, no lo que pasa dentro. Le dedica el 20 % del presupuesto al networking y solo uno de cada tres paga por medir si funciona. Y cada año se le va entre un 25 y un 35 % de los expositores, que no saben medir lo que se llevan. | Ya está en pantalla |
| 0:28–0:42 | 2 · El usuario | Os presento a Ignacio. Es psicólogo y viene a buscar médicos que le deriven pacientes. | **→** (el plano se acerca y sale Ignacio) |
| | | Y este es Andrés, médico de familia. Están en la misma sala. | **→** (sale Andrés y, después, el titular) |
| 0:42–1:10 | 3 · El producto | Vision Network le da al organizador el número que le falta. Una cámara ve corrillos, no caras: saca un punto por persona y detecta quién coincide con quién. Sin caras, sin audio y sin vídeo guardado. Con nombre, solo quien enseña su tarjeta. Antes del evento, Claude lee lo que cada uno vino a buscar y decide qué conversaciones valen la pena. Al acabar, le dice a cada uno a quién le faltó conocer. Vamos a verla. | **→** y, al acabar, **Ctrl+Tab** a la sala |
| 1:10–1:25 | Sala, con personas | Esta es la Nova House, esta noche, con las 48 personas de Madrid del kit de Nova. La noche es simulada; la cámara de esa esquina es real. Así la ve la cámara. | **R** nada más llegar (la noche vuelve a las 19:00). La sala gira sola (cámara de cine) |
| 1:25–1:40 | Sala, escaneo | Pero esto no es lo que guardamos. | **D** (6 s; no pulsar nada mientras dura la onda). Al acabar, **A** para parar el giro |
| 1:40–1:54 | Sala, en datos | Lo que se guarda es un punto por persona. Ni caras ni imágenes. Las manchas son corrillos; las líneas, quién coincide. Ignacio, en ámbar, y Andrés, en verde, tienen cuatro conocidos en común y, según la cámara, no coinciden en toda la noche. | |
| 1:54–2:20 | Sala, el aviso y la llamada en directo | A las 19:36, Andrés lleva cuatro minutos con Gonzalo, que ya conocía, y le llega esto: Ignacio busca médicos de familia, y Gonzalo los conoce a los dos. Esto lo decidió Claude el sábado. Vamos a preguntárselo ahora, en directo, con la sala de este momento. *(espacio y L)* Claude ve quién está, dónde y con quién, y lo que busca cada uno. Decide si interrumpe a Andrés, con quién y quién los presenta. *(sale la respuesta)* Aquí está, en directo. Abajo, lo que ha tardado y lo que ha costado. | En cuanto salga la tarjeta de Andrés abajo a la izquierda (44 s después de la R): **espacio** (pausa) y **L**, aunque sea a mitad de frase. Esperar a que ponga «en directo» |
| 2:20–2:45 | Móvil de Ignacio | Ignacio sale del evento y le llega esto. Con quién coincidió y, primero de la lista, Andrés: por qué, qué le aporta él y cómo empezar. Claude propone que se lo presente Noelia, que es psicóloga y conoce a los dos. Claude no envía nada: decide Ignacio. Si queréis, el QR de la sala os abre el vuestro. | **2** |
| 2:45–3:10 | Organizador | Y esto es lo que paga el organizador. De las conversaciones que valían la pena en esta sala, cuántas pasaron. La cámara dice 22 de 65, y cuenta de más: en la noche simulada sabemos la verdad, y fueron 17. Al menos veintiuna personas se fueron sin ninguna. Hoy esa cifra nadie la tiene. | **3** |
| 3:10–3:30 | 4 · El negocio | Ese es el número. De las conversaciones que valían la pena, pasó como mucho una de cada tres. En blanco, las que pasaron; en rojo, las que faltaron. A cada asistente le quedan unas dos pendientes, y esa lista es la que tiene que hacer subir el número en el siguiente evento. | **Ctrl+Tab** a las diapositivas y **→** (el número sube solo) |
| 3:30–4:05 | 4 · El negocio, quién paga | Pagan las ferias. En una feria, el 60 % de lo que ingresa sale de los stands, y cada año no vuelve entre un cuarto y un tercio de los expositores, porque no saben medir lo que se llevan. Hoy el stand del año siguiente se vende a ojo. Le damos al organizador la prueba: en un foro de empleo, las conversaciones que valen la pena son un candidato y la empresa que contrata lo que él es. El mismo motor. Empezamos por los foros de empleo de universidad: Forempleo, en la UC3M, tiene 158 stands a 3.000 euros. Cobramos 150 euros por stand, un 5 % sobre lo que ya cuesta. El expositor ya paga hasta 685 dólares por feria solo por escanear acreditaciones. Y Claude nos cuesta menos de veinte centavos de dólar por asistente, medido. ¿Por qué ahora? Porque lo escrito se ha vuelto ruido de IA y lo presencial vuelve a ser la señal. | **→** (sale «Pagan las ferias») |
| 4:05–4:45 | 5 · Siguientes pasos | Según la cámara, Ignacio y Andrés no coincidieron en toda la noche. Y no prometemos lo que no sabemos: no decimos «hablasteis», decimos «coincidisteis». Al organizador, solo cifras de cinco personas o más. El siguiente paso es un evento de Nova de verdad, solo con quien diga que sí. Convertimos el networking de una promesa en algo que se mide. Somos Jorge, Keneth, Leticia e Ignacio. Gracias. | **→** |

La privacidad ya no tiene diapositiva propia. Va en la 3 (sin caras, sin audio y sin vídeo guardado), en la sala con la tecla D (lo que se guarda es un punto) y en la 5 (coincidisteis, no hablasteis; solo con quien diga que sí).

## La llamada en directo (tecla L)

Es lo único del pitch que pasa en ese momento: la noche es simulada, las listas de Claude se calcularon el sábado y Nova está guardado. Un jurado estricto lo va a preguntar, así que se enseña.

- **Cuándo sale la tarjeta.** A ×50, la R pone la noche a las 19:00 y la tarjeta de Andrés sale a las 19:36, 44 s después (medido el 13-dic). Abajo a la izquierda: «Aviso en directo · 19:36 · para Andrés V.» y, debajo, «reproducido de lo grabado».
- **Por qué espacio antes de L.** La L pregunta con la sala de ese instante. Si la noche sigue corriendo, en 10 s pasan 8 minutos y Andrés ya está en otro corrillo. Con la pausa, Claude ve el mismo momento que la tarjeta grabada.
- **Qué se ve.** «Mirando la sala… N s» y, al llegar, la tarjeta nueva con «en directo», los segundos y los dólares en la última línea.
- **Medido el 13-dic, en el servidor, con espacio y L:** 5,3 s desde la tecla hasta la tarjeta, con la caché fría (0,23 $). Claude eligió a Ignacio, con Gonzalo de puente. En la noche grabada, la mediana es de 7,4 s (entre 1,9 y 13,8) y 0,03 $ por consulta.
- **Si Claude elige a otra persona o no avisa:** «Hoy ha decidido otra cosa: lo decide Claude con la sala de este momento, no un guion». Y seguir.
- **Si a los 15 s sigue «Mirando la sala…»:** «Sin red no sale ningún aviso: la sala sigue y no se inventa nada». Pulsar **2** y seguir. La llamada acaba sola por detrás.
- **Plan B, sin red** (falló el comando de calentar): no pulsar espacio ni L. Decir: «Esto lo decidió Claude el sábado. En directo tarda unos siete segundos y cuesta tres céntimos; si queréis, lo lanzamos en las preguntas». Y pasar al móvil.

## Si vamos justos de tiempo

- Saltar la frase de las cinco personas en la 5 (gana 4 s).
- La llamada no se salta: es la respuesta a «¿qué ha pasado ahora mismo?». Si hace falta, se corta lo que se dice mientras Claude piensa.
- **C** y **V** (la casa entera y el plano) ya no van en el pitch. Si sobra tiempo o las piden, en las preguntas.

## En las preguntas

Dejar en pantalla la 4 (tecla **4**): el número y quién paga. Si preguntan por otra hoja, su número. Si piden ver a Claude en directo otra vez: **Ctrl+Tab** a la sala y **L** (otra llamada, 0,03 $). Respuestas preparadas en `pitch/preguntas.md`; las cinco duras, arriba del todo.

## Si la cámara real está montada en la sala del jurado

Arrancar el servidor con `--camara` cambia la noche simulada por lo que ve la cámara. Para el pitch es más seguro enseñar la noche simulada y, en las preguntas, ofrecer la cámara en directo con dos o tres del equipo. La cámara todavía no lee las tarjetas: sin ellas salen puntos sin nombre, y el aviso y la lista de Claude no tienen a quién nombrar.

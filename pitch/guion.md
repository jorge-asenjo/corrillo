# Guion del pitch (5 minutos)

Deck: [Corrillo · pitch](https://claude.ai/artifact/TQC4Ncnn7ujpGoismaYKNH), 7 diapositivas. La demo va en directo sobre la sala (`http://localhost:8000/`), no en vídeo. Teclas y orden: `app/web/NOTAS.md`.

Las cifras salen de `app/simulador/salida/valor.json`, `cifras.json` y `app/motor/salida/informe.json` (pasada del 12-dic, 11:13). Si se vuelve a pasar el motor o el simulador, revisar las cifras del deck y de este guion antes de ensayar.

## Antes de empezar

- Servidor arrancado con el `posiciones.jsonl` del portátil de Jorge (el de `encuentros.json`). Con otra noche, Ignacio y Andrés sí coinciden y la historia no cuadra.
- Tres pestañas: el deck, la sala en `/?estilo=real&cine=1` (vista real y cámara de cine, con R para volver a las 19:00) y nada más. Las teclas 2 y 3 abren el móvil y el organizador desde la sala.
- Proyector a 1920×1080. Pulsar F una vez en el ensayo para ver los fps y volver a quitarlo.
- Plan B, si la sala no arranca: el vídeo de 1 minuto. Decirlo en voz alta.

## Por bloques

| Tiempo | Diapositiva o pantalla | Qué se dice | Tecla |
|---|---|---|---|
| 0:00–0:30 | 1 · Portada | Quien organiza un evento paga por juntar a la gente en una sala, y no sabe si se ha conocido. Cuenta inscritos y encuestas, no lo que pasa dentro. Le dedica el 20 % del presupuesto al networking y solo uno de cada tres paga por medir si funciona. Y cada año se le va entre un 25 y un 35 % de los expositores, que no saben medir lo que se llevan. | |
| 0:30–1:00 | 2 · Qué hace | Corrillo le da el número que le falta. Una cámara ve corrillos, no caras: saca puntos con posición y hora y detecta quién coincide con quién. Claude cruza lo que cada asistente vino a buscar con lo que pasó. Al organizador le llega cuántas de las conversaciones que valían la pena pasaron. Y a cada asistente, a quién le faltó conocer, que es lo que hace subir el número del siguiente evento. | |
| 1:00–1:10 | 3 · Demo | Os presento a Ignacio, psicólogo, que viene a buscar médicos que le deriven pacientes. Y a Andrés, médico de familia. Están en la misma sala. Vamos a verla. | Cambiar a la sala |
| 1:10–1:25 | Sala, con personas | Esta es la Nova House, esta noche, con las 48 personas de Madrid del kit de Nova. La noche es simulada; la cámara de esa esquina es real. Así la ve la cámara. | La sala ya gira sola (cámara de cine) |
| 1:25–1:40 | Sala, escaneo | Pero esto no es lo que guardamos. | **D** (6 s; no pulsar nada mientras dura la onda). Al acabar, **A** para parar el giro |
| 1:40–2:05 | Sala, en datos | Lo que se guarda es un punto por persona. Ni caras ni imágenes. Las manchas son corrillos; las líneas, quién coincide. Ignacio, en ámbar, pasa la noche con perfiles comerciales y de selección. Andrés, en verde, pasa buena parte con sus conocidos. Tienen cuatro conocidos en común y, según la cámara, no coinciden en toda la noche. | |
| 2:05–2:15 | Sala, casa entera | La cámara cubre esta zona de la casa. | **C**, y otra **C** para volver |
| 2:15–2:25 | Sala, desde arriba | Desde arriba, el mismo plano en metros que usa la cámara. | **V**, y otra **V** para volver |
| 2:25–2:50 | Móvil de Ignacio | Ignacio sale del evento y le llega esto. Con quién coincidió y, primero de la lista, Andrés: por qué, qué le aporta él y cómo empezar. Claude propone que se lo presente Noelia, que es psicóloga y conoce a los dos. Claude no envía nada: decide Ignacio. Si queréis, el QR de la sala os abre el vuestro. | **2** |
| 2:50–3:15 | Organizador | Y esto es lo que paga el organizador. De las conversaciones que valían la pena en esta sala, cuántas pasaron: 41 de 135. Seis personas se fueron sin ninguna. Hoy esa cifra nadie la tiene. | **3** |
| 3:15–3:25 | 4 · El número | (Volver al deck.) 41 de 135, el 30 %, y por qué motivo: empresa objetivo, mentoría, negocio. A cada asistente le quedan casi cuatro pendientes. Esa lista es lo que hace subir el número del siguiente evento. | Cambiar al deck |
| 3:25–4:05 | 5 · Negocio | Paga el organizador. Empezamos por comunidades que repiten eventos, como Nova o los foros de empleo, de 50 a 300 personas. Tres euros por asistente; la app del evento ya cuesta 4,50. Claude nos cuesta ocho céntimos por persona, medido. Y con el informe de su stand, el organizador tiene con qué retener a los expositores, que cada año se van entre un 25 y un 35 %. ¿Por qué ahora? Porque lo escrito ya no es señal y lo presencial vuelve a pesar. | |
| 4:05–4:35 | 6 · Privacidad | Sin caras, sin audio y sin vídeo guardado. La imagen se procesa en el portátil y se tira. Con nombre, solo quien enseña su tarjeta. Al organizador, solo cifras de cinco personas o más. Y no prometemos lo que no sabemos: no decimos «hablasteis», decimos «coincidisteis». Cuando la cámara dice que no coincidisteis, acierta el 91 %. | |
| 4:35–5:00 | 7 · Cierre | Convertimos el networking de una promesa en algo que se mide. El siguiente paso es un evento de Nova de verdad, solo con quien diga que sí. Somos Jorge, Keneth, [nombre] y [nombre]. Gracias. | |

## Si vamos justos de tiempo

- Saltar **C** y **V** (ganan 20 s). La historia no las necesita.
- Saltar la diapositiva 4: el número ya se ha visto en la pantalla del organizador.

## Si la cámara real está montada en la sala del jurado

Arrancar el servidor con `--camara` cambia la noche simulada por lo que ve la cámara. Para el pitch es más seguro enseñar la noche simulada y, en las preguntas, ofrecer la cámara en directo con dos o tres del equipo y sus tarjetas.

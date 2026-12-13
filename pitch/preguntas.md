# Preguntas probables del jurado

Respuestas de 20 a 30 segundos. Primero la frase corta; los datos, solo si repreguntan. Más detalle y fuentes en `docs/investigacion/competencia.md` (apartado 6), `docs/investigacion/legal.md` y `docs/investigacion/parecidos-que-funcionan.md`.

## Las cinco más duras

Las que haría un juez estricto. Cada cifra está comprobada en el repo el 13-dic (fuente entre paréntesis). Primero se le da la razón en lo que la tiene.

### D1. «Vuestro caso estrella es un falso negativo. Ignacio y Andrés pasaron 305 s en el mismo corrillo, el detector no lo vio y a Ignacio le inventa a Álvaro (23 min) y a Pilar (19 min). ¿Por qué me fío de la lista?»

Los dos datos son ciertos. En la verdad del simulador, Ignacio y Andrés pasaron 5 minutos en un corrillo de cinco nada más llegar, y el detector no lo cuenta. Álvaro y Pilar son dos de las parejas que se inventa. Por eso el móvil dice «coincidiste», nunca «hablaste».

- **El «te faltó conocer» no sale de la cámara.** Quién vale la pena para quién lo decide Claude antes del evento, con lo que escribió cada uno: Ignacio y Andrés, nivel «alta». La cámara solo quita a quien ya viste.
- **Los dos errores cuestan distinto.** Si la cámara no ve un encuentro (68 de las 278 parejas que coincidieron), te recomienda a alguien con quien ya estuviste en un corrillo: te sobra un nombre, y decides tú. Si se inventa uno, te quita un candidato. A Ignacio, Álvaro y Pilar no le quitan nada: Claude ya los había descartado para él.
- **Lo que sí está mal:** su lista de «con quién coincidiste» trae a Álvaro y a Pilar. De las 397 parejas que da la cámara, 210 son ciertas (53 %). Es la parte más floja y no la vendemos.
- Hoy el móvil no deja marcar «con esta persona ya hablé». Falta.

(`app/simulador/salida/caso_R066_R051.md`, `verdad.json`, `comparacion.json` y `app/motor/salida/valor_claude.json`.)

### D2. «¿Qué ha pasado ahora mismo? La noche es simulada, los textos son del sábado y Nova está guardado. Lanzad una llamada delante de mí.»

La que acabáis de ver con la tecla L. Claude ha recibido la sala de ese instante (quién está, dónde, con quién y desde cuándo) y las fichas de las 48, y ha decidido si avisaba a Andrés, de quién y quién los presenta. La tarjeta dice «en directo», los segundos y lo que costó. Si queréis, la lanzo otra vez.

- **Medido el 13-dic,** con el servidor y las teclas del pitch: 5,3 s desde la L hasta la tarjeta, con la caché fría (0,23 $). Eligió a Ignacio, con Gonzalo de puente. En la noche grabada: 31 consultas, mediana de 7,4 s (de 1,9 a 13,8) y 0,03 $ cada una.
- **Lo que no inventa:** la persona tiene que estar entre los candidatos y el puente entre sus conocidos comunes en la sala. Si falla, se reintenta diciéndole por qué; si sigue fallando, no se avisa.
- **Lo que no es en directo, y lo decimos:** la noche (simulada), las dos listas de Claude (se calcularon el sábado; la de después tarda unos 5 minutos y medio y 4 $ para las 48) y Nova (guardado).

(`app/aviso/NOTAS.md`, `app/aviso/salida/noche.json` y `app/motor/NOTAS.md`.)

### D3. «La cámara no lee tarjetas. Sin nombres no hay encuentros. ¿Ha pasado alguna vez por Claude un dato de una persona real?»

No. Claude solo ha visto las fichas del kit de Nova (trayectorias anonimizadas, con nombres y empresas inventados) y la noche simulada. Y es verdad que la cámara aún no lee las tarjetas.

- **Lo que ya funciona con la cámara real** (la Imou, colgada a 2,62 m): un punto por persona en metros, por el mismo servidor que la noche simulada. Con una persona quieta en cinco sitios, de 20 a 30 cm de error (40 contra la pared de pavés). Del fotograma al punto en la web, menos de 0,1 s.
- **Las tarjetas:** las 10 leen bien su número, y en simulación la Imou las lee a 8 m de frente y a 4-6 m desde arriba. Falta probarlas impresas con la cámara y unirlas a la visión; el servidor ya acepta los nombres por el mismo canal.
- **Sin tarjeta, un punto no tiene nombre:** no sale en la lista de nadie ni llega a Claude. Es a propósito: no reconocemos a nadie por la cara.
- El siguiente paso es justo ese: un evento de Nova con tarjetas impresas y solo con quien diga que sí.

(`kit/LEEME.md`, `app/vision/NOTAS.md` y `app/tarjetas/NOTAS.md`.)

### D4. «¿El 91 % de "no coincidisteis" frente a qué? Si decís "no" a las 1.128 parejas, acertáis el 75 %. Y vuestro 22 de 65, con la verdad del simulador, es 17 de 65.»

Frente a ese 75 %, y tiene razón en las dos cosas. Cuando la cámara dice «no coincidisteis», acierta 663 de 731 veces (91 %); decir siempre que no acierta 850 de 1.128 (75 %). Es mejor que eso, pero no tanto como suena el 91 %. Y sí: de verdad pasaron 17, no 22. La cámara cuenta de más, así que el problema es mayor que el que enseña la pantalla.

- La cámara encuentra 210 de las 278 parejas que coincidieron (76 %) y se inventa 187. F1 de 0,62; en ConfLab, la mejor base pública de un evento real, los métodos clásicos dan 0,51.
- El 17 cuenta cualquier rato juntos. Con el mismo listón de un minuto que usa la cámara, son 14. Sin ninguna se fueron 25 personas, no 21.
- Por eso en el pitch ya no damos el 91 %: decimos «la cámara dice 22, de verdad fueron 17» y «como mucho, una de cada tres».
- En una sala real no lo hemos medido.

(`app/simulador/salida/comparacion.json`, `verdad.json`, `valor.json` y `valor_comparacion.md`.)

### D5. «Vuestros dos Claudes no están de acuerdo: 60 de las 103 recomendaciones son parejas que el de antes del evento marcó "no vale".»

El dato es cierto, pero responden a dos preguntas distintas. El de antes pregunta si una conversación vale la pena, con el listón alto: 65 de 984 parejas. El de después busca, entre quien no conociste, lo mejor que te queda. El acuerdo que importa es el otro: de las 43 que valían la pena y no pasaron, 40 están en el «te faltó conocer» de alguno de los dos.

- De las 3 que faltan, 2 las quitó el tope (nadie sale recomendado a más de 6 personas) y 1 quedó en fuerza «baja», que no se enseña.
- De las 60: 51 no valían para ninguno de los dos y 9 valen para el otro lado de la pareja.
- En el móvil, las que estaban en la lista de antes van primero y marcadas; las demás, después y sin marca.

(`app/motor/salida/recomendaciones.json`, `valor_claude.json`, `app/motor/lazo.py` y `app/motor/NOTAS.md`.)

## 1. «¿Cómo sabéis que hablaron y no solo que estaban cerca?»

No lo sabemos y no lo decimos. El móvil dice «coincidiste con», no «hablaste con». Lo sólido es lo contrario: si nunca estuvisteis en el mismo corrillo, no hablasteis. Cuando la cámara dice que no coincidisteis, acierta el 91 % en la noche simulada, frente al 75 % de decir siempre que no (D4). El «te faltó conocer» se apoya en ese lado. Hoy el asistente no puede corregirlo desde el móvil («con esta persona ya hablé»); es lo siguiente.

## 2. «¿Cuánto acierta la cámara?»

En la noche simulada, donde sabemos la verdad, detectar corrillos da un F1 de 0,62. En la mejor base pública de un evento real (ConfLab, 48 personas y 10 cámaras), los métodos clásicos dan 0,51. Cuenta de más: de las conversaciones que valían la pena pasaron 17 de verdad y la cámara dice 22. Con una sola cámara a 2,62 m, los de delante tapan a los de detrás; para una sala grande hacen falta más cámaras o una más alta. La precisión en una sala real todavía no la hemos medido.

## 3. «¿Qué es real y qué es simulado?»

- **Simulado, y lo decimos:** la noche. Las 48 personas de Madrid del kit de Nova moviéndose por la Nova House durante una hora.
- **Real:** las trayectorias del kit de Nova (anonimizadas, con nombres y empresas inventados; lo que contestan está simulado), lo que escribe Claude para cada persona y el informe, el detector de corrillos, la web y la cámara Imou colgada en la esquina, que manda posiciones en metros por el mismo servidor.
- **En directo, solo la tecla L:** una llamada a Claude con la sala de ese instante (de 5 a 8 s y 0,03 $; D2). Las listas de antes y de después se calcularon el sábado (la de después tarda unos 5 minutos y medio para las 48), y Nova está guardado.
- **Lo que falta:** la cámara aún no lee las tarjetas. Sin ellas salen puntos sin nombre, que no llegan a Claude (D3).
- Un detalle honesto si preguntan por Ignacio y Andrés: en la verdad del simulador estuvieron 5 minutos en un corrillo de cinco, nada más llegar. El detector no llega a contarlo como encuentro (D1).

## 4. «Una cámara que sigue a personas. ¿Es legal? ¿Quién lo acepta?»

Diseñado para cumplir, según nuestra lectura (no es asesoramiento jurídico). Sin caras, sin audio, sin vídeo guardado y sin reconocer a nadie por su aspecto: no es biometría ni reconocimiento de emociones, que es lo que prohíbe la Ley de IA. La imagen se procesa en el portátil y se descarta. Solo tiene nombre quien enseña su tarjeta; el resto es un punto sin nombre que no sale en la lista de nadie. Cartel en la zona con cámara y una zona sin cámara. Lo que se ha multado es otra cosa: la GSMA, 200.000 € por el reconocimiento facial del Mobile de 2021. No decimos «anónimo»: la posición de alguien con nombre es un dato personal.

## 5. «¿Hace falta la cámara? Yo ya sé con quién hablé.»

Sabes con quién hablaste, no con quién no. Eso solo se ve con la sala entera. Y la memoria falla: en un estudio con sensores, la gente solo apuntó el 41 % de los contactos que el sensor registró. La alternativa de hoy es escanear un QR después de cada conversación, y casi nadie lo hace. Con Vision Network el asistente no hace nada: ni app ni escanear.

## 6. «Swapcard, Cvent o Bizzabo ya tienen IA. ¿Por qué no lo hacen ellos?»

Las apps solo saben lo que la gente declara, y más de la mitad de sus peticiones no se aceptan. Las acreditaciones con sensor necesitan un aparato por persona y han ido cerrando o se venden dentro de plataformas caras. Las cámaras de eventos que existen se venden como anónimas, así que no le pueden dar nada al asistente. Nosotros juntamos las dos cosas: identidad con permiso y una salida para cada uno. Nada impide que lo copien; la ventaja es el foco en comunidades que repiten y el dato que se acumula de un evento a otro.

## 7. «¿Quién paga, cuánto y por qué?»

El organizador, por un número que hoy no tiene: de las conversaciones que valían la pena, cuántas pasaron. Proponemos 150 € por stand, un 5 % sobre un stand de 3.000 € (el expositor ya paga de 255 a 685 $ por feria solo por escanear contactos); por asistente no encaja en una feria de 7.000 visitantes; Claude nos cuesta 0,16 $ por asistente, medido (la lista de antes y la de después), y 0,18 $ con los avisos en directo de toda la noche. El precio es una propuesta, no está validado. Lo convierte en dinero reteniendo expositores y patrocinadores con el informe de su stand, y prometiendo en la siguiente venta de entradas una cifra que hoy se inventa. El asistente no paga: su lista es la que tiene que hacer subir el número.

## 8. «¿Por qué Claude y no unas reglas?»

Lo exacto va en código: a quién ya conoces, el mínimo de 5 personas, el tope de recomendaciones y las cuentas. El juicio va en Claude, porque lo que cada uno busca está en texto libre: «médicos de familia que me deriven pacientes». Lo medimos en la misma sala:

- **Las reglas sobre las casillas daban 135 conversaciones que valían la pena; Claude, 65.**
- **Descarta 97 de las de las reglas.** A Ignacio, que busca pacientes, le juntaban con quien lleva la comunicación de una fundación porque marcó «Dar trabajo o encargos».
- **Encuentra 27 que las reglas no ven,** todas entre sectores distintos. Por ejemplo, Álvaro, headhunter que coloca comerciales de software, y Rubén, comercial de software que quiere cambiar.
- **Es estable.** Pedido dos veces, coinciden 1.959 de 1.968 veredictos, y las 15 parejas de nivel alto salen en las dos.
- **Cuesta poco.** La lista de las 48 cuesta unos 3,5 $, se hace una vez antes del evento y se congela; en la demo, solo la tecla L llama a Claude.

Cada pareja lleva su porqué. Detalle en `app/simulador/salida/valor_comparacion.md`.

## 9. «El evento ya acabó. ¿De qué me sirve saber a quién no conocí?»

Para escribirle al día siguiente con un motivo concreto y alguien que os presente, en vez de una petición en frío. Las presentaciones piden el sí de los dos. Y en una comunidad que repite, como Nova, esa lista es la entrada del siguiente emparejamiento y del siguiente evento.

## 10. «¿Y con 200 personas y una sola cámara?»

Una cámara cubre una zona, no una sala entera. Para 200 personas, varias cámaras en alto, cada una con su zona; el servidor ya junta las posiciones en el mismo plano en metros. Es lo siguiente que hay que probar en un evento real.

## Si no sabemos algo

Decirlo: «No lo hemos medido todavía». Es mejor que inventar una cifra.

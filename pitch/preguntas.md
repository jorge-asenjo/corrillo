# Preguntas probables del jurado

Respuestas de 20 a 30 segundos. Primero la frase corta; los datos, solo si repreguntan. Más detalle y fuentes en `investigacion/competencia.md` (apartado 6), `investigacion/legal.md` y `investigacion/parecidos-que-funcionan.md`.

## 1. «¿Cómo sabéis que hablaron y no solo que estaban cerca?»

No lo sabemos y no lo decimos. El móvil dice «coincidiste con», no «hablaste con». Lo sólido es lo contrario: si nunca estuvisteis en el mismo corrillo, no hablasteis, y en eso la cámara acierta el 91 % en la noche simulada. El «te faltó conocer» se apoya en ese lado. Además, el asistente puede corregir («con esta persona no hablé»).

## 2. «¿Cuánto acierta la cámara?»

En la noche simulada, donde sabemos la verdad, detectar corrillos da un F1 de 0,62. En la mejor base pública de un evento real (ConfLab, 48 personas y 10 cámaras), los métodos clásicos dan 0,51. Cuenta de más: de las conversaciones que valían la pena pasaron 17 de verdad y la cámara dice 22. Con una sola cámara a 2,62 m, los de delante tapan a los de detrás; para una sala grande hacen falta más cámaras o una más alta. La precisión en una sala real todavía no la hemos medido.

## 3. «¿Qué es real y qué es simulado?»

- **Simulado, y lo decimos:** la noche. Las 48 personas de Madrid del kit de Nova moviéndose por la Nova House durante una hora.
- **Real:** los perfiles y lo que buscan (el kit de Nova), lo que escribe Claude para cada persona y el informe, el detector de corrillos, la web y la cámara Imou colgada en la esquina, que manda posiciones en metros por el mismo servidor.
- **Ojo:** lo que escribe Claude se calcula al acabar la noche, no en directo durante la demo (la pasada de las 48 tarda unos 5 minutos). Con la cámara, se relanza el motor con los encuentros que ha guardado.
- Un detalle honesto si preguntan por Ignacio y Andrés: en la verdad del simulador estuvieron unos 5 minutos en un corrillo grande, de 8 personas, al principio. El detector no llega a contarlo como encuentro. Es justo el tipo de error que el asistente corrige con un toque.

## 4. «Una cámara que sigue a personas. ¿Es legal? ¿Quién lo acepta?»

Diseñado para cumplir, según nuestra lectura (no es asesoramiento jurídico). Sin caras, sin audio, sin vídeo guardado y sin reconocer a nadie por su aspecto: no es biometría ni reconocimiento de emociones, que es lo que prohíbe la Ley de IA. La imagen se procesa en el portátil y se descarta. Solo tiene nombre quien enseña su tarjeta; el resto es un punto sin nombre que no sale en la lista de nadie. Cartel en la zona con cámara y una zona sin cámara. Lo que se ha multado es otra cosa: la GSMA, 200.000 € por el reconocimiento facial del Mobile de 2021. No decimos «anónimo»: la posición de alguien con nombre es un dato personal.

## 5. «¿Hace falta la cámara? Yo ya sé con quién hablé.»

Sabes con quién hablaste, no con quién no. Eso solo se ve con la sala entera. Y la memoria falla: en un estudio con sensores, la gente solo apuntó el 41 % de los contactos que el sensor registró. La alternativa de hoy es escanear un QR después de cada conversación, y casi nadie lo hace. Con Vision Network el asistente no hace nada: ni app ni escanear.

## 6. «Swapcard, Cvent o Bizzabo ya tienen IA. ¿Por qué no lo hacen ellos?»

Las apps solo saben lo que la gente declara, y más de la mitad de sus peticiones no se aceptan. Las acreditaciones con sensor necesitan un aparato por persona y han ido cerrando o se venden dentro de plataformas caras. Las cámaras de eventos que existen se venden como anónimas, así que no le pueden dar nada al asistente. Nosotros juntamos las dos cosas: identidad con permiso y una salida para cada uno. Nada impide que lo copien; la ventaja es el foco en comunidades que repiten y el dato que se acumula de un evento a otro.

## 7. «¿Quién paga, cuánto y por qué?»

El organizador, por un número que hoy no tiene: de las conversaciones que valían la pena, cuántas pasaron. Proponemos 3 € por asistente (la app del evento ya cuesta 4,50 €); Claude nos cuesta 0,16 $ por asistente, medido. El precio es una propuesta, no está validado. Lo convierte en dinero reteniendo expositores y patrocinadores con el informe de su stand, y prometiendo en la siguiente venta de entradas una cifra que hoy se inventa. El asistente no paga: su lista es lo que hace subir el número.

## 8. «¿Por qué Claude y no unas reglas?»

Lo exacto va en código: a quién ya conoces, el mínimo de 5 personas, el tope de recomendaciones y las cuentas. El juicio va en Claude, porque lo que cada uno busca está en texto libre: «médicos de familia que me deriven pacientes». Lo medimos en la misma sala:

- **Las reglas sobre las casillas daban 135 conversaciones que valían la pena; Claude, 65.**
- **Descarta 97 de las de las reglas.** A Ignacio, que busca pacientes, le juntaban con quien lleva la comunicación de una fundación porque marcó «Dar trabajo o encargos».
- **Encuentra 27 que las reglas no ven,** todas entre sectores distintos. Por ejemplo, Álvaro, headhunter que coloca comerciales de software, y Rubén, comercial de software que quiere cambiar.
- **Es estable.** Pedido dos veces, coinciden 1.959 de 1.968 veredictos, y las 15 parejas de nivel alto salen en las dos.
- **Cuesta poco.** La lista de las 48 cuesta unos 3,5 $, se hace una vez antes del evento y se congela; la demo no llama a Claude.

Cada pareja lleva su porqué. Detalle en `app/simulador/salida/valor_comparacion.md`.

## 9. «El evento ya acabó. ¿De qué me sirve saber a quién no conocí?»

Para escribirle al día siguiente con un motivo concreto y alguien que os presente, en vez de una petición en frío. Las presentaciones piden el sí de los dos. Y en una comunidad que repite, como Nova, esa lista es la entrada del siguiente emparejamiento y del siguiente evento.

## 10. «¿Y con 200 personas y una sola cámara?»

Una cámara cubre una zona, no una sala entera. Para 200 personas, varias cámaras en alto, cada una con su zona; el servidor ya junta las posiciones en el mismo plano en metros. Es lo siguiente que hay que probar en un evento real.

## Si no sabemos algo

Decirlo: «No lo hemos medido todavía». Es mejor que inventar una cifra.

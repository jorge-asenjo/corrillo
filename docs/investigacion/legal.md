# Comprobación legal: mapa de corrillos con cámara cenital en eventos

Hecho el 12-dic-2026 para la entrega del domingo 13-dic-2026. No es asesoramiento jurídico. Sirve para saber qué se puede decir ante el jurado y qué no hay que cruzar.

Cómo leerlo
- «Comprobado» quiere decir que leí el texto oficial (DOUE, BOE, AEPD, CEPD, Comisión).
- «Sin comprobar» quiere decir que no pude leer la fuente primaria o que solo vi un resumen.
- El método y lo que falló están al final, en «Fuentes y método».

---

## 1. Lo que podemos decir al jurado

1. «No hacemos identificación biométrica. La identidad la da el asistente al enseñar su QR, no una comparación de rasgos del cuerpo con una base de datos.» Reglamento de IA, art. 3, puntos 35 y 41, y considerando 15.
2. «No inferimos emociones ni clasificamos a nadie por sus rasgos. No hay audio. Por eso no somos ni reconocimiento de emociones ni categorización biométrica.» Reglamento de IA, art. 3, puntos 39 y 40, art. 5.1 f) y g), y anexo III, punto 1.
3. «Según nuestra lectura, el sistema queda fuera de las prácticas prohibidas y de la lista de alto riesgo. Aun así avisamos de que hay IA.» Reglamento de IA, art. 5, art. 6.2 con el anexo III y art. 50. Las obligaciones de alto riesgo del anexo III, además, no se aplican hasta el 2-dic-2027 (Reglamento 2026/1744, art. 113 modificado).
4. «Solo se sigue con nombre a quien lo pide. El consentimiento es libre, específico e informado, y se retira tan fácil como se da. Decir que no, no te deja fuera del evento.» RGPD, art. 6.1 a), art. 4.11 y art. 7.3 y 7.4. LOPDGDD, art. 6.
5. «No se guarda vídeo. La imagen se procesa en local y se descarta. Solo salen puntos con un identificador aleatorio, posición y hora. Son datos seudonimizados y los tratamos como datos personales.» RGPD, art. 5.1 c) y e), art. 25 y art. 4.5.
6. «Hay un cartel antes de entrar en la zona con cámara, una segunda capa de información con QR y una zona sin cámara para quien no quiera.» RGPD, arts. 12 y 13. LOPDGDD, art. 11. Directrices 3/2019 del CEPD, apartados 111 a 118.
7. «Hay perfiles, pero no decisiones automáticas. El sistema sugiere y la persona decide. Una presentación solo ocurre si las dos personas aceptan.» RGPD, art. 4.4 y art. 22.1.
8. «El organizador es el responsable y nosotros el encargado, con contrato. Antes del primer evento real se hace una evaluación de impacto.» RGPD, art. 28 y art. 35. Lista de la AEPD del art. 35.4, criterios 1, 3 y 10.

Tono recomendado: «diseñado para cumplir», nunca «cumple» ni «certificado».

---

## 2. Líneas rojas

Lo que no hay que hacer
- **No volver a reconocer a nadie por su aspecto.** Ni cara, ni forma del cuerpo, ni forma de andar, ni una «huella» de su ropa. Si el rastro se pierde, el punto vuelve a ser anónimo hasta que la persona enseñe otra vez el QR. Ojo técnico: muchos seguidores (DeepSORT, ByteTrack con ReID) usan vectores de apariencia. Hay que usar solo movimiento y posición.
- **No inferir emociones, ánimo, «interés» ni atributos** (sexo, edad, origen). Tampoco «nivel de energía del grupo» sacado de caras o cuerpos.
- **No guardar vídeo ni fotogramas.** Ni para depurar, ni «por si acaso», ni para entrenar.
- **No seguir con trayectoria a quien no consiente.** O no se procesa, o solo cuenta como número agregado. Nunca aparece en la lista de nadie, tampoco como «persona desconocida con la que hablaste 12 minutos».
- **No dar al organizador datos individuales.** Solo agregados y con un mínimo de personas por cifra (por ejemplo, 5).
- **No puntuar ni ordenar personas** («los más sociables», «los que no hablaron con nadie»).
- **No usar los datos para seleccionar o evaluar candidatos o empleados.** Eso sí es alto riesgo (anexo III, punto 4).
- **No poner la cámara en baños, zonas de descanso o comedor,** ni captar la calle.
- **No cruzar con otras fuentes** (cámaras de seguridad, wifi) ni reutilizar los datos entre eventos.
- **No condicionar la entrada al consentimiento.** Nada de casillas premarcadas ni de «al entrar en la sala aceptas».
- **En la demo del domingo, solo personas del equipo o que hayan dicho que sí.** En la demo el responsable del tratamiento es el equipo, no un organizador.

Lo que no hay que prometer
- «Es anónimo» o «el RGPD no se aplica». Los puntos de quien consintió son datos personales. Los de quien no consintió, probablemente también mientras tengan un identificador que dura.
- «No tratamos imágenes». Sí se tratan, aunque no se guarden.
- «Cumple el Reglamento de IA» o «está aprobado por la AEPD».
- «Sirve igual para eventos internos de empresa». No sirve igual (apartado 4.4).

---

## 3. Textos

### Consentimiento en el registro del evento

Casilla sin marcar, separada de la inscripción.

> Quiero usar el mapa de contactos de [evento]. Acepto que [organizador] siga mi posición en la sala con una cámara cenital, sin grabar vídeo y sin reconocer caras ni emociones, desde que enseñe mi QR en la entrada, para darme la lista de personas con las que he coincidido y cuánto tiempo, sugerirme a quién me faltó conocer a partir de mis respuestas de la encuesta y mostrar mi nombre a quienes hayan coincidido conmigo y también hayan aceptado. Es voluntario, puedo asistir igual si no lo marco y puedo retirarlo cuando quiera en [enlace o mostrador], con lo que se borran mis datos. Toda la información está en [enlace].

Notas
- La presentación posterior se pide aparte, caso a caso, a las dos personas.
- Hay que guardar la prueba (fecha, hora y versión del texto). RGPD, art. 7.1.
- Enseñar el QR es la «clara acción afirmativa» que activa el seguimiento. RGPD, art. 4.11.

### Cartel de una línea

> Aquí una cámara cenital con IA te sitúa como un punto, sin grabar vídeo ni reconocer caras, y solo se une a tu nombre si enseñas tu QR. Responsable [organizador]. Tus derechos y más información en [QR]. Zona sin cámara en [sala].

Notas
- Se coloca antes de entrar en la zona, a la altura de los ojos. Directrices 3/2019, apartado 113.
- La información completa tiene que poder leerse sin entrar en la zona. Directrices 3/2019, apartado 117.

---

## 4. Detalle por apartado

### 4.1 Reglamento de IA (UE) 2024/1689

**Textos**
- Reglamento (UE) 2024/1689. [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) y [copia del DOUE en el BOE](https://www.boe.es/buscar/doc.php?id=DOUE-L-2024-81079). Comprobado.
- Reglamento (UE) 2026/1744, «Ómnibus digital sobre IA», de 8-jul-2026, DO L de 24-jul-2026. [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2026/1744/oj) y [BOE](https://www.boe.es/buscar/doc.php?id=DOUE-L-2026-81147). Comprobado.
- Directrices de la Comisión sobre prácticas prohibidas, C(2025) 5052 final, de 29-jul-2025. [Página](https://digital-strategy.ec.europa.eu/en/library/commission-publishes-guidelines-prohibited-artificial-intelligence-ai-practices-defined-ai-act) y [PDF en español](https://ec.europa.eu/newsroom/dae/redirection/document/118659). Comprobado. No son vinculantes.
- Borrador de directrices de la Comisión sobre clasificación de alto riesgo, de 19-may-2026. [Página](https://digital-strategy.ec.europa.eu/en/library/draft-commission-guidelines-classification-high-risk-ai-systems) y [parte del anexo III](https://ec.europa.eu/newsroom/dae/redirection/document/128561). Comprobado que es borrador. Versión final, sin comprobar.
- Directrices de la Comisión sobre el art. 50, C/2026/6005, DO C de 12-nov-2026. [EUR-Lex](https://eur-lex.europa.eu/eli/C/2026/6005/oj). Leídas con resumen automático. Números de apartado, sin cotejar.

**¿Es identificación biométrica?**
- Definición. Es reconocer rasgos físicos, fisiológicos o conductuales «para determinar la identidad de una persona física comparando sus datos biométricos con los datos biométricos de personas almacenados en una base de datos» (art. 3.35).
- La «remota» es la que identifica «sin su participación activa y generalmente a distancia» comparando con una base de datos de referencia (art. 3.41).
- Nuestro diseño no compara rasgos con ninguna base de datos. La identidad entra por el QR, con participación activa. Conclusión: no es identificación biométrica, ni remota.
- Cuidado. La Comisión dice que seguir a personas puede entrar en la definición (Directrices de prácticas prohibidas, apartado 302). El borrador de alto riesgo lo acota: entra si el seguimiento se apoya en datos biométricos y hay comparación con una base de referencia (apartado 135). No entra si localiza sin rasgos biométricos (apartado 134).
- El mismo borrador pone como ejemplos de lo que no es identificación biométrica:
  - cámaras térmicas en el techo que cuentan personas;
  - seguir a alguien entre cámaras por el color de la ropa y la silueta, sin extraer ni comparar rasgos biométricos.
- Es un borrador y los ejemplos son policiales. Vale como apoyo, no como garantía.

**¿Es categorización biométrica?**
- Definición. Es incluir a personas «en categorías específicas en función de sus datos biométricos» (art. 3.40 y considerando 16: sexo, edad, color de pelo, rasgos de personalidad, etc.).
- No clasificamos a nadie por datos biométricos. Los grupos salen de la encuesta (qué busca, en qué ayuda) y de la proximidad. Conclusión: no lo es.
- Pasaría a serlo si se añadiera cualquier estimación de sexo, edad o similares a partir de la imagen.

**¿La forma del cuerpo o la ropa son datos biométricos?**
- Forma del cuerpo, postura y forma de andar: sí pueden serlo. El considerando 15 cita como rasgos «la cara, el movimiento ocular, la forma del cuerpo, la voz, la entonación, el modo de andar, la postura».
- La definición del Reglamento de IA es más amplia que la del RGPD. No exige que el dato permita la identificación única (art. 3.34; Directrices de prácticas prohibidas, apartado 252 y nota 160).
- Ropa y accesorios: no. La categorización biométrica «excluye la categorización en función de la ropa o los accesorios» (Directrices de prácticas prohibidas, apartado 277).
- En protección de datos el CEPD es más duro. Usar características físicas para detectar a personas que vuelven a entrar en el campo de la cámara y seguirlas «constituiría un método de identificación biométrica» (Directrices 3/2019, apartado 82).
- Consecuencia práctica. Seguir por posición y movimiento, sí. Volver a reconocer por aspecto, no.

**Reconocimiento de emociones**
- Qué es. Un sistema para «distinguir o inferir las emociones o las intenciones de las personas físicas a partir de sus datos biométricos» (art. 3.39). No incluye estados físicos como dolor o cansancio, ni la mera detección de una sonrisa o un gesto, salvo que se use para deducir emociones (considerando 18).
- Qué se prohíbe. Usar IA «para inferir las emociones de una persona física en los lugares de trabajo y en los centros educativos», salvo motivos médicos o de seguridad (art. 5.1 f) y considerando 44).
- Desde cuándo. 2-feb-2025 (art. 113, párrafo tercero, letra a).
- «Lugar de trabajo» se interpreta en sentido amplio. Incluye cualquier espacio, físico o virtual, donde se trabaja, también tiendas, estadios o museos, y a candidatos en selección (Directrices de prácticas prohibidas, apartado 254).
- Un evento profesional es lugar de trabajo al menos para el personal, los expositores y quien va enviado por su empresa. Por eso, emociones nunca.
- Fuera de trabajo y educación, el reconocimiento de emociones es alto riesgo (anexo III, punto 1 c) y obliga a informar a las personas expuestas (art. 50.3).
- Multa por práctica prohibida: hasta 35 millones de euros o el 7 % del volumen de negocios mundial (art. 99.3).

**Categoría de riesgo y obligaciones**
- Prohibido (art. 5): no.
- Alto riesgo por biometría (anexo III, punto 1): no, mientras no haya reidentificación por aspecto, categorización ni emociones.
- Alto riesgo por empleo (anexo III, punto 4): no en un evento profesional abierto. Sí si se usa para seleccionar candidatos (punto 4 a) o para supervisar a empleados (punto 4 b). Ver 4.4.
- Queda como sistema sin obligaciones específicas de alto riesgo. Le tocan:
  - Alfabetización en IA del personal propio (art. 4, redacción del Reglamento 2026/1744).
  - Art. 50.1 solo si hay un asistente conversacional que habla con el usuario. Hay que avisar de que es IA. Un recomendador sin conversación, en principio, no entra (Directrices del art. 50; apartado, sin cotejar).
  - Art. 50.3 no se aplica, porque no hay emociones ni categorización biométrica.
  - Códigos de conducta voluntarios (art. 95).
- Papeles. Nosotros, «proveedor». El organizador, «responsable del despliegue» (art. 3, puntos 3 y 4).
- Un prototipo en desarrollo queda fuera del Reglamento, pero «las pruebas en condiciones reales no estarán cubiertas por esa exclusión» (art. 2.8).
- El Reglamento de IA no sustituye al RGPD (art. 2.7, redacción del Reglamento 2026/1744).

**Calendario a 12-dic-2026** (art. 113 tras el Reglamento 2026/1744; comprobado en el DOUE)

| Fecha | Qué se aplica |
|---|---|
| 1-ago-2024 | Entrada en vigor del Reglamento de IA |
| 2-feb-2025 | Capítulos I y II: definiciones, alfabetización (art. 4) y prohibiciones (art. 5) |
| 2-ago-2025 | Organismos notificados, modelos de uso general, gobernanza y sanciones (capítulo III sección 4, capítulos V, VII y XII, y art. 78) |
| 27-jul-2026 | Entra en vigor el Ómnibus (Reglamento 2026/1744) |
| 2-ago-2026 | Fecha general. Incluye el art. 50 (transparencia) |
| 2-dic-2026 | Nuevas prohibiciones del art. 5.1 b bis) y b ter): material íntimo sin consentimiento y abuso sexual de menores. Fin del plazo del art. 50.2 para sistemas ya en el mercado (art. 111.4) |
| 2-dic-2027 | Alto riesgo del anexo III. Antes era el 2-ago-2026 |
| 2-ago-2028 | Alto riesgo del anexo I. Antes era el 2-ago-2027 |
| 2-ago-2030 | Sistemas de alto riesgo destinados a autoridades públicas (art. 111.2) |

- El Ómnibus no cambia las definiciones biométricas del art. 3, ni el art. 5.1 f) y g), ni el art. 50.3, ni el anexo III. Comprobado en el texto.
- España. La ley orgánica de buen uso y gobernanza de la IA estaba en el Congreso en junio de 2026 ([BOCG, 12-jun-2026](https://www.congreso.es/public_oficiales/L15/CONG/BOCG/A/BOCG-15-A-97-1.PDF)). Si ya se aprobó, sin comprobar.

### 4.2 RGPD y LOPDGDD

**Textos**
- RGPD, Reglamento (UE) 2016/679. [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj) y [DOUE en el BOE](https://www.boe.es/doue/2016/119/L00001-00088.pdf). Comprobado.
- LOPDGDD, Ley Orgánica 3/2018. [BOE consolidado](https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673). Comprobado.
- Directrices 3/2019 del CEPD sobre dispositivos de vídeo, versión 2.0. [PDF](https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_201903_video_devices_es.pdf). Comprobado.
- Directrices 5/2020 del CEPD sobre el consentimiento. [PDF](https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_202005_consent_es.pdf). Comprobado.
- Directrices 07/2020 del CEPD sobre responsable y encargado. [PDF](https://www.edpb.europa.eu/system/files/2023-10/edpb_guidelines_202007_controllerprocessor_final_es.pdf). Comprobado.
- Directrices WP251 rev.01 sobre decisiones automatizadas y perfiles. [PDF](https://www.aepd.es/documento/wp251rev01-es.pdf). Comprobado.
- AEPD, lista de tratamientos que requieren evaluación de impacto. [PDF](https://www.aepd.es/documento/listas-dpia-es-35-4.pdf). Comprobado.
- AEPD, Guía sobre el uso de videocámaras para seguridad y otras finalidades. [PDF](https://www.aepd.es/guias/guia-videovigilancia.pdf). Comprobado.

**¿Los puntos de quien no consiente son datos personales?**
- La imagen que capta la cámara sí lo es, aunque dure milisegundos. El RGPD se aplica si se puede identificar a la persona «por su aspecto u otros elementos específicos» (Directrices 3/2019, apartados 7 y 8).
- No grabar no quita el tratamiento. Con cámaras que solo visionan en tiempo real «existe un tratamiento» (Guía de videocámaras de la AEPD, apartado del registro de actividades).
- La CNIL dice lo mismo: aunque las imágenes se anonimicen o destruyan muy rápido, hay tratamiento de datos personales si en ellas hay personas (posición de julio de 2022, pág. 11).
- El punto con identificador que dura todo el evento permite «singularizar» (RGPD, considerando 26). En un evento cerrado de 50 a 300 personas, con lista de inscritos, el organizador puede saber quién es por dónde estuvo y con quién.
- Conclusión prudente. Mientras el punto tenga identificador persistente o trayectoria, es dato personal seudonimizado. Solo es anónimo un recuento sin identificador (personas por zona y franja de tiempo) y con mínimos.
- La identificabilidad se mira desde quien tiene los datos y sus medios razonables (TJUE, C-413/23 P, SEPD/JUR, 4-sep-2025; [EUR-Lex](https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:62023CJ0413); números de apartado, sin cotejar). El organizador tiene la lista de asistentes y la tabla QR-punto. Juega en contra.

**Base jurídica**
- Seguimiento con nombre, lista de corrillos y recomendaciones: **consentimiento** (art. 6.1 a).
- Por qué no interés legítimo para eso:
  - Las personas esperan no ser vigiladas «en lugares en los que las personas permanecen o se comunican». Ahí sus derechos «a menudo prevalecerán» (Directrices 3/2019, apartado 38).
  - El cartel no cambia lo que la gente puede esperar (Directrices 3/2019, apartado 40).
  - La AEPD solo ve cerca de un balance favorable el caso con anonimización pronta, solo agregados y sin posibilidad de seguir a personas (orientaciones de Wi-Fi tracking, apartado del interés legítimo).
- El problema del consentimiento con cámaras. El CEPD lo ve válido solo «en casos excepcionales» en vigilancia sistemática (Directrices 3/2019, apartado 44). Si el responsable se basa en él, debe «asegurarse de que cada interesado que entre en la zona objeto de videovigilancia haya dado su consentimiento» (apartado 46).
- Salida más limpia. Una zona con cámara solo para quien consiente y otra zona sin cámara. El CEPD pide accesos separados en sus ejemplos de aeropuerto y sala de conciertos (Directrices 3/2019, ejemplos de los apartados 77 y 84).
- Alternativa más débil. Recuento agregado de todos por interés legítimo (art. 6.1 f), con prueba de sopesamiento, anonimización inmediata y derecho de oposición (art. 21). La zona sin cámara sería la forma de oponerse.

**Requisitos del consentimiento** (RGPD, art. 4.11 y art. 7; LOPDGDD, art. 6; Directrices 5/2020, secciones 3.1, 5.1 y 5.2)
- Libre. La entrada al evento no depende de aceptar (art. 7.4 y considerando 43). Quien dice que no, no pierde nada.
- Específico. Una casilla para el mapa y otra distinta para cada finalidad añadida (LOPDGDD, art. 6.2).
- Informado. Quién es el responsable, qué se capta, para qué, cuánto se guarda y cómo retirarlo.
- Inequívoco. Casilla sin marcar más el gesto de enseñar el QR.
- Retirable «tan fácil» como se dio (art. 7.3). Por ejemplo, un botón «salir del mapa» que corta el seguimiento y borra.
- Demostrable (art. 7.1).
- El nombre de B aparece en la lista de A. El consentimiento de B tiene que cubrir eso de forma expresa.

**Evaluación de impacto (art. 35)**
- La lista de la AEPD pide evaluación «en la mayoría de los casos» si se cumplen dos o más criterios. Aquí se cumplen tres:
  - criterio 1, perfilado;
  - criterio 3, observación, monitorización o geolocalización sistemática;
  - criterio 10, nuevas tecnologías o uso innovador.
- El art. 35.3 c) (observación sistemática a gran escala de una zona de acceso público) encaja peor en un evento privado pequeño.
- Si se reidentificara por aspecto, entraría también el criterio 5 (datos biométricos para identificar).
- La hace el responsable (organizador) con ayuda del encargado (art. 28.3 f). Llevar una plantilla hecha es un punto a favor del producto.
- Precedente. La AEPD multó con 200.000 euros a GSMA por no tener una evaluación de impacto válida del reconocimiento facial opcional del Mobile World Congress de 2021 ([PS/00553/2021](https://www.aepd.es/documento/ps-00553-2021.pdf)). Comprobado.

**¿Es elaboración de perfiles?**
- Sí. Es tratamiento automatizado para evaluar aspectos personales como «intereses», «comportamiento, ubicación o movimientos» (art. 4.4).
- El art. 22 no se aplica. Pide una decisión «basada únicamente en el tratamiento automatizado» con efectos jurídicos o que afecte «significativamente de modo similar». El listón es parecido al de negar un crédito o un empleo (WP251 rev.01, capítulo IV).
- Aquí hay sugerencias que la persona acepta o no, y doble aceptación antes de presentar.
- Dejaría de valer si alguien usara las sugerencias para decidir sobre personas (por ejemplo, un reclutador).
- Hay que decir en la información básica que se elaboran perfiles (LOPDGDD, art. 11.2).

**Información y cartel**
- Dos capas. La básica lleva quién es el responsable, la finalidad y cómo ejercer los derechos. El resto, por enlace (LOPDGDD, art. 11; RGPD, art. 13).
- El cartel va antes de entrar en la zona, y debe dejar claro qué zona se capta para que la persona pueda evitarla (Directrices 3/2019, apartado 113).
- Contenido del cartel: finalidad, responsable, derechos, lo que más afecta y dónde está la segunda capa (apartado 114).
- Todo lo que pueda sorprender va en el cartel. Si no se dice nada, la persona puede confiar en que solo hay visionado en directo (apartado 115). Nos conviene decir «sin grabar vídeo» y «con IA».
- La segunda capa debe poder leerse sin entrar en la zona, y también en papel (apartado 117).
- El art. 22.4 de la LOPDGDD y el cartel amarillo de la AEPD son para cámaras de seguridad. Nuestra finalidad no es la seguridad. Sirven de modelo de formato, no de cobertura legal.

**Papeles**
- Organizador, responsable. Decide usar el sistema en su evento y para qué (RGPD, art. 4.7).
- Nosotros, encargado. Tratamos por su cuenta, solo con sus instrucciones y con contrato (RGPD, art. 28.3; LOPDGDD, art. 33).
- El contrato dice objeto, duración, finalidad, tipo de datos, subencargados, seguridad, ayuda con derechos y con la evaluación de impacto, y borrado al terminar.
- Si usamos los datos para algo nuestro (entrenar, comparar eventos, marketing), pasamos a ser responsables de eso (RGPD, art. 28.10; Directrices 07/2020, resumen ejecutivo).
- Procesar en local ayuda: sin nube, sin transferencias y con menos subencargados.
- En la demo del hackathon no hay organizador cliente. El responsable es el equipo.

**Minimización, conservación y seudonimización** (RGPD, art. 5.1 c) y e), art. 25, art. 32 y art. 4.5)
- Fotogramas solo en memoria. Nada en disco, ni miniaturas.
- Identificador aleatorio por evento. La tabla QR-punto, separada y cifrada.
- Guardar el corrillo (quién, con quién, cuánto), no la trayectoria completa.
- Bajar la precisión: zona o grupo, no centímetros.
- Borrado con fecha: puntos en bruto al cerrar el evento, listas a los N días.
- Agregados para el organizador con mínimo de personas.
- Retirar el consentimiento borra lo de esa persona, también en las listas de otros.
- Criterios de la AEPD para el seguimiento por wifi, aplicables por analogía: acotar zonas y excluir aseos, no cruzar con videovigilancia ni con otras fuentes, no repetir identificador entre visitas y anonimizar cuanto antes ([orientaciones de mayo de 2024](https://www.aepd.es/guias/orientaciones-wifi-tracking-seguimiento.pdf), apartado de medidas).

### 4.3 Casos y criterios cercanos

| Caso o guía | Qué pasó o qué dice | Qué nos enseña |
|---|---|---|
| AEPD, [PS/00553/2021](https://www.aepd.es/documento/ps-00553-2021.pdf), GSMA, Mobile World Congress 2021 | Reconocimiento facial opcional para entrar a un congreso. Multa de 200.000 euros por infracción del art. 35 | En eventos, la evaluación de impacto se mira aunque el uso sea opcional |
| AEPD, [PS/00120/2021](https://www.aepd.es/documento/ps-00120-2021.pdf), Mercadona | Reconocimiento facial en tiendas para detectar a personas con orden de alejamiento. Terminó con pago voluntario de 2.520.000 euros | Captar la cara de todos para buscar a unos pocos sale caro |
| AEPD y autoridades autonómicas, [orientaciones de Wi-Fi tracking](https://www.aepd.es/guias/orientaciones-wifi-tracking-seguimiento.pdf), mayo de 2024 | Aforos, flujos y tiempos de permanencia. Aceptable: anonimizar pronto, solo agregados y mapas de calor, sin seguir a personas, con zonas acotadas y oposición. No aceptable: seguir a personas, cruzar con cámaras, repetir identificador | Es el criterio español más cercano. El seguimiento individual necesita consentimiento |
| AEPD, [advertencia EXP202621933](https://www.aepd.es/documento/ai-00171-2026-advertencia.pdf), 2026 | Cámaras municipales con IA y «búsqueda por apariencia» (ropa, pelo, sexo, edad). Pide aclarar si hay vectores, plantillas o «person re-identification», y evaluación de impacto | La AEPD ya mira la reidentificación por aspecto. Hay que poder explicar qué representación genera el sistema |
| CEPD, [Directrices 3/2019](https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_201903_video_devices_es.pdf), apartados 80 y 82 | Clasificar por sexo o edad sin plantillas no es art. 9. Detectar a quien vuelve a entrar y seguirlo por sus rasgos sí es identificación biométrica | La frontera está en reconocer a la misma persona por su cuerpo |
| CEPD, Directrices 3/2019, ejemplos de los apartados 82 y 84 | Reconocimiento facial en tienda, hotel o sala de conciertos. Ilícito si capta a quien no consintió, aunque la plantilla se borre enseguida. Exige entradas separadas | Si algún día hubiera biometría, todos los captados tendrían que consentir |
| CNIL, [posición sobre cámaras «aumentadas»](https://www.cnil.fr/sites/cnil/files/atoms/files/cameras-intelligentes-augmentees_position_cnil.pdf), julio de 2022 | El recuento estadístico con resultados agregados y anónimos e imágenes borradas enseguida es admisible. Sigue siendo tratamiento de datos | Los agregados para el organizador son la parte fácil |
| Países Bajos, [multa a Enschede](https://www.autoriteitpersoonsgegevens.nl/documenten/boete-wifitracking-enschede) por seguimiento wifi | 600.000 euros en 2021 por contar visitantes con sensores wifi. El tribunal la anuló el 2-feb-2024 porque la autoridad no probó que se trataran datos personales. El Consejo de Estado lo confirmó el [29-jul-2026](https://www.raadvanstate.nl/uitspraken/@159747/202401622-1-a3/) (ECLI:NL:RVS:2026:4403) | Si un identificador seudónimo es dato personal se discute caso a caso y hay que probarlo. No conviene apoyarse en esto |
| Comisión, borrador de alto riesgo, mayo de 2026 | Contar personas con cámaras térmicas de techo y seguir por ropa y silueta sin rasgos biométricos no son identificación biométrica | Apoya el diseño cenital. Es borrador |

Notas
- Enschede: comprobado en la sentencia del Consejo de Estado y en la web de la autoridad neerlandesa.
- Mercadona: el sistema buscaba a personas con órdenes de alejamiento. Comprobado en la resolución.
- No encontré resoluciones de la AEPD sobre recuento por cámara, mapas de calor en comercios ni acreditaciones con seguimiento en congresos.

### 4.4 Si el evento es dentro de una empresa

Cambia casi todo.

**Consentimiento**
- No vale como regla. Hay «desequilibrio claro» (RGPD, considerando 43).
- El CEPD ve poco probable que un empleado consienta libremente, y pone como ejemplo las cámaras en el trabajo (Directrices 5/2020, apartado 21; Directrices 3/2019, apartado 47).
- Solo vale en «circunstancias excepcionales», cuando decir que no carece de consecuencias (Directrices 5/2020, apartados 22 y 23).
- La AEPD dice lo mismo: en lo laboral el consentimiento no es válido como base general ([guía de relaciones laborales](https://www.aepd.es/guias/la-proteccion-de-datos-en-las-relaciones-laborales.pdf), actualizada en diciembre de 2025).

**Control laboral**
- Las cámaras del empleador están previstas para el control del art. 20.3 del [Estatuto de los Trabajadores](https://www.boe.es/buscar/act.php?id=BOE-A-2015-11430), con información previa, expresa y clara a la plantilla y a sus representantes (LOPDGDD, art. 89.1). Nuestra finalidad no es esa.
- Prohibidas «en ningún caso» en lugares de descanso o esparcimiento, como comedores y análogos (LOPDGDD, art. 89.2). Un encuentro social interno se parece mucho a eso.
- Si se ve como geolocalización, información previa a plantilla y representantes (LOPDGDD, art. 90).
- El comité de empresa tiene derecho a conocer los parámetros y reglas de los algoritmos que afecten a condiciones de trabajo, incluidos los perfiles (Estatuto de los Trabajadores, art. 64.4 d).

**Reglamento de IA**
- Supervisar y evaluar «el rendimiento y el comportamiento» de personas en relaciones laborales es alto riesgo (anexo III, punto 4 b) y considerando 57).
- El borrador de la Comisión mete en «comportamiento» las pautas de interacción con compañeros (apartado 276). Queda fuera si el sistema solo informa al propio trabajador y no al empleador (apartado 278). Es borrador.
- Si cae en el anexo III y hace perfiles, es siempre alto riesgo, sin la excepción del art. 6.3 (art. 6.3, último párrafo).
- El empleador tendría que informar a representantes y plantilla antes de usarlo (art. 26.7). Aplicable desde el 2-dic-2027.
- La prohibición de emociones en el trabajo ya está en vigor (art. 5.1 f).

**Qué decir**
- «Para eventos internos haría falta otra versión. Resultados solo para el empleado, agregados para la empresa, nunca para Recursos Humanos, con consulta a los representantes y evaluación de impacto.»
- Mejor no presentarlo como primer mercado.

---

## 5. Dudas

Lo que no está claro
1. Si seguir solo por posición desde una imagen cenital genera «datos biométricos» en el sentido amplio del Reglamento de IA (art. 3.34). El borrador de la Comisión apunta a que no. No es definitivo.
2. Qué base jurídica cubre a quien no consiente y entra en el campo de la cámara. El CEPD pide que todos los que entren hayan consentido (apartado 46). La zona separada lo evita. El recuento por interés legítimo es defendible, pero no seguro.
3. Si un punto sin nombre es anónimo. Depende de la implementación. Con identificador que dura, lo prudente es tratarlo como dato personal.
4. Si la evaluación de impacto es obligatoria en un evento de 50 personas. La lista de la AEPD dice «en la mayoría de los casos». Lo prudente es hacerla siempre.
5. Si un evento profesional abierto es «lugar de trabajo» para todos los asistentes. Solo importa si hubiera emociones o si el organizador fuera el empleador o un reclutador.
6. Si el tipo de evento revela datos sensibles (salud, religión, política, sindicato). Entonces estar allí y con quién sería categoría especial (RGPD, art. 9) y haría falta consentimiento explícito.

Lo que no pude comprobar
7. La versión final de las directrices de alto riesgo de la Comisión. Solo vi el borrador de mayo de 2026.
8. Si España ha aprobado ya su ley de gobernanza de la IA y quién sanciona hoy.
9. Los números de apartado de la sentencia C-413/23 P y de las directrices del art. 50. Los leí con resumen automático.
10. La fecha exacta de la advertencia de la AEPD de 2026. El documento no la trae. Es posterior al 14-ago-2026.
11. Resoluciones de la AEPD sobre recuento por cámara o seguimiento con acreditaciones en eventos. No encontré ninguna. Puede que existan.

---

## 6. Fuentes y método

Qué hice
- Descargué y leí el texto oficial de cada norma y guía. Busqué en ellos los artículos y apartados citados.
- EUR-Lex bloquea las descargas automáticas. Usé la copia del DOUE que publica el BOE para los Reglamentos 2024/1689, 2026/1744 y 2016/679. Los enlaces de EUR-Lex funcionan en el navegador.
- El Ómnibus lo comprobé en el DOUE, no en resúmenes de despachos.
- No envié datos personales a ningún servicio.

Lista de fuentes
- Reglamento (UE) 2024/1689: https://eur-lex.europa.eu/eli/reg/2024/1689/oj y https://www.boe.es/buscar/doc.php?id=DOUE-L-2024-81079
- Reglamento (UE) 2026/1744: https://eur-lex.europa.eu/eli/reg/2026/1744/oj y https://www.boe.es/buscar/doc.php?id=DOUE-L-2026-81147
- Calendario de la Comisión: https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai
- Directrices de prácticas prohibidas, C(2025) 5052 final: https://ec.europa.eu/newsroom/dae/redirection/document/118659
- Borrador de directrices de alto riesgo, anexo III: https://ec.europa.eu/newsroom/dae/redirection/document/128561
- Directrices del art. 50, C/2026/6005: https://eur-lex.europa.eu/eli/C/2026/6005/oj
- RGPD: https://eur-lex.europa.eu/eli/reg/2016/679/oj y https://www.boe.es/doue/2016/119/L00001-00088.pdf
- LOPDGDD: https://www.boe.es/buscar/act.php?id=BOE-A-2018-16673
- Estatuto de los Trabajadores: https://www.boe.es/buscar/act.php?id=BOE-A-2015-11430
- CEPD, Directrices 3/2019: https://www.edpb.europa.eu/sites/default/files/files/file1/edpb_guidelines_201903_video_devices_es.pdf
- CEPD, Directrices 5/2020: https://www.edpb.europa.eu/system/files/documents/files/file1/edpb_guidelines_202005_consent_es.pdf
- CEPD, Directrices 07/2020: https://www.edpb.europa.eu/system/files/2023-10/edpb_guidelines_202007_controllerprocessor_final_es.pdf
- WP251 rev.01: https://www.aepd.es/documento/wp251rev01-es.pdf
- AEPD, lista del art. 35.4: https://www.aepd.es/documento/listas-dpia-es-35-4.pdf
- AEPD, guía de videocámaras: https://www.aepd.es/guias/guia-videovigilancia.pdf
- AEPD, orientaciones de Wi-Fi tracking: https://www.aepd.es/guias/orientaciones-wifi-tracking-seguimiento.pdf
- AEPD, guía de relaciones laborales: https://www.aepd.es/guias/la-proteccion-de-datos-en-las-relaciones-laborales.pdf
- AEPD, PS/00553/2021 (GSMA): https://www.aepd.es/documento/ps-00553-2021.pdf
- AEPD, PS/00120/2021 (Mercadona): https://www.aepd.es/documento/ps-00120-2021.pdf
- AEPD, advertencia EXP202621933: https://www.aepd.es/documento/ai-00171-2026-advertencia.pdf
- CNIL, posición de julio de 2022: https://www.cnil.fr/sites/cnil/files/atoms/files/cameras-intelligentes-augmentees_position_cnil.pdf
- Autoridad neerlandesa, Enschede: https://www.autoriteitpersoonsgegevens.nl/documenten/boete-wifitracking-enschede
- Consejo de Estado neerlandés, 202401622/1/A3: https://www.raadvanstate.nl/uitspraken/@159747/202401622-1-a3/
- TJUE, C-413/23 P: https://eur-lex.europa.eu/legal-content/ES/TXT/?uri=CELEX:62023CJ0413
- Proyecto de ley orgánica de IA (BOCG): https://www.congreso.es/public_oficiales/L15/CONG/BOCG/A/BOCG-15-A-97-1.PDF

# Vision Network: arquitectura del MVP

Escrito el sábado 12-dic de madrugada, con lo que decidió el equipo el viernes (`ideas.md`). Lo que depende de la prueba de cámara va marcado como «por decidir».

## La idea que lo ordena todo

**Una sola tubería y dos fuentes.** La cámara y el simulador emiten lo mismo: puntos con posición y hora. Todo lo que va detrás no sabe de dónde vienen.

- Se puede construir y probar casi todo sin la sala, con el simulador.
- Si la cámara falla en la demo, el producto sigue funcionando.
- La cámara es la pieza con más riesgo y queda aislada en un solo sitio.

```
 ENCUESTA (kit o formulario)          CÁMARA (arriba)        SIMULADOR (48 de Madrid)
        │                                  │                        │
        ▼                                  ▼                        │
 [1] Perfiles (Claude)            [2] Visión, en local              │
        │                          puntos sin nombre                │
        │                                  └───────────┬────────────┘
        │                                              ▼
        │                                  posiciones (mismo formato)
        │                                              ▼
        │                 QR o puerta ──► [3] Anclaje: punto ↔ persona
        │                                              ▼
        │                                  [4] Detector de corrillos
        │                                              ▼
        │                                  encuentros (parejas y segundos)
        └──────────────────────┬───────────────────────┘
                               ▼
            [5] Motor «te faltó conocer» (reglas en código + Claude)
                               ▼
        ┌──────────────────────┼────────────────────────┐
        ▼                      ▼                        ▼
 [6a] Móvil del asistente  [6b] Vista de la demo      [6c] Informe del organizador
     (lo suyo, con nombres)   (puntos en vivo)          (solo cifras agregadas)
```

## Las piezas

| # | Pieza | Qué hace | ¿Necesita la sala? |
|---|---|---|---|
| 1 | Perfiles | De cada fila de la encuesta saca qué busca, qué ofrece y qué le hace contestar | No |
| 2 | Visión | Detecta personas y las sigue solo por posición y movimiento. Emite puntos. No guarda vídeo ni manda imágenes fuera | Sí |
| 2b | Simulador | Mueve a las 48 de Madrid por una sala: cada una tiende a irse con quien ya conoce. Emite los mismos puntos | No |
| 3 | Anclaje | Une un punto con una persona cuando esta se identifica (puerta, QR, o a mano en el panel) | A medias |
| 4 | Detector de corrillos | Cerca, quietos y un rato. Saca parejas con segundos acumulados | No |
| 5 | Motor | Para cada persona, a quién le faltó conocer y por qué | No |
| 6 | Pantallas | Móvil del asistente, vista de la demo e informe del organizador | No |

Las piezas 1, 2b, 4, 5 y 6 se pueden empezar ya, sin esperar a la prueba de cámara.

## Lo que impone la privacidad

Sale de `investigacion/legal.md` (no es asesoramiento jurídico). Son reglas de diseño, no adornos del pitch.

1. **El seguimiento usa solo posición y movimiento.** Reconocer a alguien por su aspecto cuando vuelve a entrar en el plano (ropa, cuerpo, forma de andar) lo trata el Comité Europeo de Protección de Datos como identificación biométrica (Directrices 3/2019, apartado 82). ByteTrack tal cual va bien; no se activa el reconocimiento por apariencia (ReID).
2. **Si se pierde el rastro, el punto se queda sin nombre** hasta que la persona enseñe otra vez su QR.
3. **No se guarda vídeo ni fotogramas** en el producto, tampoco para depurar.
4. **Quien no ha enseñado su QR no tiene trayectoria guardada** ni sale en la lista de nadie. Solo cuenta como número. Los encuentros se guardan solo entre personas con nombre.
5. **Al organizador, solo cifras agregadas**, con un mínimo de 5 personas por cifra. Nada de listas de «los que no hablaron con nadie».
6. **El panel del anfitrión con nombres queda fuera del MVP.** Pediría un permiso aparte. Ya lo habíais dejado para más adelante.
7. **Zona con cámara señalizada y zona sin cámara.** Enseñar el QR es lo que activa el seguimiento.
8. **Pruebas y demo, solo con gente del equipo o que haya dicho que sí.** Esto cambia la prueba del sábado: no vale grabar la zona de comer con todo el mundo dentro.

Falta en el texto de consentimiento del informe (observación mía): que tu nombre también lo puede ver alguien a quien se le recomiendas, no solo quien coincidió contigo.

## Lo que impone la precisión

Sale de `investigacion/competencia.md`, con las dos cifras comprobadas en los artículos.

- En el mejor conjunto de datos público (ConfLab, 48 personas en un evento real), detectar corrillos da un acierto medio (F1) de 0,51. No se puede prometer «hablaste con».
- El resumen dice «coincidiste con». Lo sólido es lo contrario: con quién no coincidiste.
- El resumen deja corregir («con esta persona no hablé»). Responde a la pregunta del jurado y mejora los datos.
- Argumento a favor de la cámara: en un estudio con sensores, la gente solo apuntó 202 de las 488 parejas que el sensor sí registró (41 %). Fue en un instituto y un solo día, así que vale como «la memoria olvida más de la mitad», no como cifra de eventos.
- ConfLab usó 10 cámaras cenitales a 3,5 m para una zona de 10 × 5 m. Con un solo móvil se cubre una zona, no una sala.

## Los formatos (lo que hay que acordar antes de repartir)

Si esto se cierra a primera hora, cuatro personas pueden trabajar a la vez sin pisarse.

**Posiciones.** Las emiten la visión y el simulador, unas 5 veces por segundo. `x` e `y` en metros sobre el suelo. `pista` es el número que da el seguimiento: no dice quién es.

```json
{"t": 1765545000.2, "fuente": "camara", "puntos": [{"pista": 17, "x": 2.31, "y": 1.08}, {"pista": 21, "x": 2.90, "y": 1.35}]}
```

**Anclajes.** Uno cada vez que alguien se identifica.

```json
{"t": 1765545003.0, "pista": 17, "persona": "R066", "origen": "puerta"}
```

**Encuentros.** Salen del detector. Una fila por pareja.

```json
{"a": "R066", "b": "R020", "segundos": 1260, "veces": 2, "grupo_max": 4}
```

**Perfil.** Uno por persona. Sale del kit o del formulario de registro, que son las mismas preguntas.

| Campo | De dónde sale |
|---|---|
| `busca` | P10 (opciones) |
| `busca_texto` | P11, resumida por Claude en una frase |
| `ofrece`, `ofrece_texto` | P22 y P22b |
| `contrata` | P23 |
| `empresas_objetivo` | P26 (ids de empresa) |
| `empresas_historial` | historial laboral |
| `contesta_si` | P25, resumida por Claude |
| `discreto` | P1 = «Empleado/a y buscando cambio» |
| `conoce` | relaciones |

```json
{"id": "R066", "nombre": "Ignacio R.", "rol": "Psicólogo sanitario", "area": "Salud",
 "busca": ["Conseguir clientes", "Encontrar cofundador/a o socios"],
 "busca_texto": "Médicos de familia, psiquiatras, pediatras y orientadores de su zona que le deriven pacientes",
 "ofrece": ["Mentoría en mi campo", "Presentar a gente de mi red"],
 "empresas_objetivo": ["E170", "E571"], "empresas_historial": ["E200"],
 "contesta_si": "Se lo pide alguien con nombre y una razón concreta",
 "discreto": false, "conoce": ["R020", "R053", "R067", "R114", "R153", "R196", "R198"]}
```

**Recomendación.** Lo que ve el asistente en «te faltó conocer». Ejemplo escrito a mano con datos reales del kit, para fijar el formato.

```json
{"para": "R066", "persona": "R051", "puesto": 1,
 "tiene_lo_que_buscas": "Andrés es médico de familia en el Centro de salud · Madrid, que tienes en tu lista",
 "le_aportas": "Poco de forma directa. Puedes presentarle a gente de tu red",
 "te_contestaria": "Contesta sobre todo a médicos que vienen de fuera. Mejor que os presenten",
 "en_comun": ["R020", "R053", "R067", "R198"],
 "como_empezar": "Pídele a uno de los cuatro que conocéis los dos que os presente"}
```

## Qué hace el código y qué hace Claude

El código decide lo que tiene que ser exacto. Claude lee el texto libre y explica.

**En código (reglas fijas):**
- Quién queda fuera: los que ya conoces (relaciones), los que ya viste (encuentros) y, si eres «discreto», cualquiera de tu empresa actual. En las 48 de Madrid hay 23 personas en ese caso y 2 parejas de la misma empresa (R052 con R053 y R083 con R132).
- El tope: nadie sale recomendado a más de N personas.
- Las cuentas del informe: parejas nuevas frente a parejas que ya se conocían, tiempo con conocidos, gente que no conoció a nadie.

**Con Claude:**
1. **Perfiles.** Una llamada por persona con salida estructurada (un esquema fijo). 48 llamadas.
2. **«Te faltó conocer».** Una llamada por persona. La lista de la sala entera va delante, igual para todos (así entra en la caché). Devuelve los 8 mejores con el porqué de cada regla. Después el código aplica el tope y se queda con 4 o 5.
3. **Resumen del asistente.** Una frase que cruza a qué venía con lo que hizo: «venías a buscar médicos que te deriven y has pasado la noche con otros psicólogos».
4. **Informe del organizador.** Las cifras las pone el código; Claude las cuenta en diez líneas.

**Por qué hace falta Claude aquí y no basta una regla.** Con la regla dura sola (alguien de una empresa de tu P26 a quien no conoces), 18 de las 48 personas de Madrid se quedan sin ninguna recomendación y 20 tienen solo una. Lo que busca cada uno está en texto libre (P11): «médicos de familia que deriven», «alguien que haya dado el salto a farma». Eso solo se cruza leyendo.

**Detalles prácticos:**
- Modelo: `claude-opus-5-5`. Una pasada completa de las 48 cuesta menos de 5 $ (estimación mía). Con 100 $ de crédito por persona, el coste no es un problema.
- Todo se calcula antes de la demo y se guarda. En directo se lanza una sola llamada, para que se vea que es real.
- Claude nunca envía nada. Propone el primer mensaje y la persona lo manda si quiere.
- Las claves, en un `.env` fuera del repo. El repo de la entrega es público.

## La pila que propongo

- **Python** para todo lo de detrás (visión, servidor y motor). La visión ya es Python; un solo lenguaje.
- **FastAPI** con WebSocket para el panel en vivo, y **SQLite** en un archivo.
- **Web sin compilación:** HTML y JavaScript con un `canvas` para el mapa de la sala. Si quien haga la web prefiere otra cosa, da igual: solo tiene que hablar los formatos de arriba.
- **Todo en el portátil.** El vídeo no sale de la sala, y eso forma parte del pitch. Los móviles entran por la misma wifi o por un túnel.
- **Dos procesos:** visión (cámara → puntos) y servidor (lo demás). Si la visión se cae, el servidor sigue.

## La visión (de `investigacion/herramientas-vision.md`)

Probado en el portátil con dos vídeos de Pexels, no con un evento.

- **Detectar cabezas, no personas.** Con el modelo normal (yolo11n), en el vídeo cenital salen 0 personas; con un modelo de cabezas, 57. En el picado, 8 a 15 frente a 123 a 130. Modelo: `pruebas/modelos/cabezas_scuthead_yolov8n.pt` (6 MB, unas 12 imágenes por segundo a 960 px).
- **Seguir por distancia entre centros** (`pruebas/seguidor_centros.py`). Las identidades duran el doble que con el mejor ByteTrack. De reserva, ByteTrack con `pruebas/trackers/bytetrack_parados.yaml`.
- **Nunca `model.track()` sin `tracker=`.** El seguidor por defecto de esta versión de ultralytics se queda con 1 de cada 20 personas.
- **Sin reconocimiento por apariencia (ReID).** Con cabezas no aporta nada (medido) y además es la línea roja legal. El plan B del informe con BoT-SORT y ReID no se usa.
- **Píxeles a metros:** homografía en el plano de las cabezas. Una persona se pone en 4 a 6 marcas medidas del suelo y se apunta dónde sale su cabeza.
- **Sin orientación** en el MVP: la pose desde arriba falla (7 a 13 esqueletos de unas 110 personas).
- **Ojo:** en el cenital, con las cabezas muy cerca de la cámara (techo bajo), el modelo de cabezas vio solo 6 a 12 de unas 20. Es lo primero que hay que medir en la sala.
- **Licencias de los modelos de cabezas: sin comprobar.** Los pesos no se suben al repo público; se deja el comando para bajarlos.

## El detector de corrillos, para empezar

- Solo cuentan quienes se mueven a menos de 0,3 m/s.
- Un grupo es un conjunto de esas personas que cabe en un diámetro de 2 m (agrupación por enlace completo).
- Se suman segundos por pareja. Un encuentro cuenta si la pareja acumula 60 segundos o más.
- Ya está escrito y corre de punta a punta en `pruebas/minimo_grupos.py`. Los números son provisionales hasta la prueba real.
- El simulador sabe la verdad (quién puso con quién), así que sirve para medir cuánto acierta el detector. Ese número vale para el pitch.

## Sesiones en paralelo (sábado 12-dic, mañana)

Hechas las tres, cada una en su carpeta de `app/` y con su `NOTAS.md`. Lo que más importa:

- **Detector:** F1 0,62 en la sala simulada. Cuando dice «no coincidisteis», acierta el 91 %, y esa es la cifra del pitch. Agrupa en modo «seguido», no con enlace completo instante a instante (ver `app/simulador/NOTAS.md`).
- **Motor:** la pasada de las 48 cuesta unos 4 $ y tarda 5 minutos y medio. La llamada de la demo cuesta 0,04 $ con la caché caliente. Relanzado el sábado a las 11:13 con los encuentros del detector actual (397 parejas): 103 recomendaciones para 46 personas, nada marcado, y Andrés (R051) sale el primero para Ignacio (R066). Si cambia `encuentros.json`, hay que volver a pasarlo (`python -m app.motor todo`).
- **Tarjetas:** a dos caras. Con la Imou a calidad máxima se leen hasta unos 8 m (simulado, falta la prueba real).

Las sesiones trabajaron así: cada una en su carpeta, sin tocar la de otra ni los formatos. Si hacía falta un cambio, lo apuntaban en su `NOTAS.md`. Sigue valiendo.

| Sesión | Carpeta | Para empezar | Para retoques |
|---|---|---|---|
| Simulador y corrillos | `app/simulador/` | Opus 5.5, esfuerzo alto | Sonnet 5.5, medio |
| Motor con Claude | `app/motor/` | Fable 5.2, esfuerzo alto | Opus 5.5, medio |
| Tarjetas para imprimir | `app/tarjetas/` | Sonnet 5.5, medio | El mismo |

Fable solo en el motor, que es la pieza que juzga el jurado («buen uso de Claude») y la más difícil de acertar. Con tres sesiones a la vez, el límite de uso se gasta rápido.

La visión (carril A) espera a la cámara, que llega después de comer.

Créditos de la API: los 100 $ de Jorge se pidieron el sábado 12-dic por la mañana para «Jorge's Individual Org» (Consola, cuenta de Gmail). Llegaron el mismo sábado: 100 $ de crédito promocional para todos los modelos y productos, que caducan el 10-jun-2027.

## Reparto y orden (desde el sábado 12-dic, mediodía)

B (simulador y detector) y C (motor) tienen ya una primera versión. Propuesta de reparto (Jorge la cambia si no encaja):

| Quién | Qué | Dónde |
|---|---|---|
| Kenet (kenethruizbg) | D. Lo que ve el jurado: la sala en vivo, la pantalla del móvil y la del organizador, y el servidor que las alimenta | `app/web/` |
| Jorge | A. Visión: la Imou en una esquina alta, cabezas, metros y tarjetas, que salgan posiciones con el mismo formato y entren por el servidor de la web. Además, volver a pasar el motor si cambia el detector | `app/vision/`, `pruebas/` |
| letiletsgo e ignaciojc020-cmd | El otro 50 % de la nota: negocio (25 %) y pitch (25 %). Guion de 5 min, 5 diapositivas, vídeo de 1 min, respuestas a las preguntas del jurado y la prueba con gente real (solo con quien consienta) | `pitch/` |

Orden:
1. Ya: Kenet empieza la web con la noche simulada.
2. Después de comer, cuando llegue la cámara: prueba en esquina alta con 4 o 5 del equipo y las tarjetas impresas.
3. Por la tarde, la cámara entra por el mismo servidor que la web, y se relanza el motor con los encuentros buenos.
4. Por la noche, congelar, grabar el vídeo de respaldo y hacer un pase entero cronometrado.
5. Domingo por la mañana: ensayo. Entrega a las 15:30.

Git: commits pequeños, cada uno en su carpeta, y `git pull --rebase` antes de cada push. Antes de entregar, se publica una copia limpia del repo, sin el historial de trabajo.

## Qué es real y qué se simula

- **Real:** la cámara detecta corrillos de personas de verdad en directo; el motor sobre los datos del kit; lo que escribe Claude.
- **Simulado y dicho en voz alta:** la sala de las 48 de Madrid.
- **Plan B:** si la cámara no va en la sala del jurado, se enseña el vídeo de la prueba del sábado pasando por la tubería en directo. Ese vídeo se graba solo con gente del equipo.

## Por decidir (lo cierra la investigación y la prueba del sábado)

Ver `investigacion/herramientas-vision.md`, `herramientas-identidad-captura.md`, `competencia.md` y `legal.md`.

- Cámara desde arriba o en ángulo. Lo decide la altura del techo: si no llega a unos 4,5 m, esquina alta (los dos informes coinciden).
- Si el modelo de cabezas ve bien las cabezas grandes y cercanas.
- Cuántas veces se intercambian los números entre vecinos de un mismo corrillo.

Orden de la prueba del sábado (de `herramientas-vision.md`, con gente del equipo):

1. Medir el techo. 5 minutos.
2. Dos clips de 90 s con el iPhone en 0,5×, uno cenital y otro desde la esquina más alta. 5 o 6 personas: dos corrillos, una que cambia de corrillo a mitad y una que cruza sin pararse. Cuatro marcas de cinta en el suelo, medidas.
3. Contar cabezas en los dos clips con `pruebas/detecta_frames.py`. El que vea a todos decide la cámara.
4. Seguimiento con `pruebas/seguidor_centros.py`: ¿la que cambia de corrillo conserva su número?
5. Homografía con las cuatro marcas.
6. Grupos con `pruebas/minimo_grupos.py`: ¿salen los dos corrillos?

**La cámara Imou que tiene el equipo** (12-dic). Ficha de Amazon sin leer (da error); referencia exacta en la pegatina de debajo. Si es la Ranger 2C de 3 MP:

- 2304 × 1296, lente de 3,6 mm, unos 83-92° en horizontal y 46-48° en vertical según la variante (fichas de Imou y de tiendas). Gira 355° y se inclina hasta 80°.
- **En el techo no sirve:** con techo de 2,6 m vería unos 1,8 × 0,8 m de cabezas (cálculo mío). **En alto y en ángulo sí:** a 5 m, una cabeza ocupa unos 45 px y el detector de cabezas trabaja con menos.
- **Ventajas sobre el iPhone:** se enchufa y se queda fija, la apuntas girándola desde la app y la imagen entra por wifi sin programas como Camo. Y vale para el pitch: «sirve una cámara wifi doméstica cualquiera» (decid el precio que pagasteis; yo no lo he comprobado).
- **Cómo llega al portátil:** por RTSP, `rtsp://admin:<código de la pegatina>@<IP>:554/cam/realmonitor?channel=1&subtype=0`. Lo dice una base de datos hecha por usuarios (iSpyConnect); hay que probarlo con `pruebas/probar_camara_ip.py`.
- **Red:** su wifi es de 2,4 GHz. Si la wifi de Nova no deja que el portátil vea la cámara, se pone el portátil como zona con cobertura (Configuración → Zona con cobertura inalámbrica móvil, banda de 2,4 GHz) y se conecta la cámara ahí. La IP sale en esa misma pantalla.
- **Para que cuadre con lo legal:** en la app de Imou, apagar el audio, la grabación en la nube y en tarjeta y los avisos de personas. Si no, la propia cámara guarda vídeo o lo sube a la nube de Imou, y deja de ser verdad que «el vídeo no sale de la sala».

Lo que ya dice `herramientas-identidad-captura.md` (sin probar en la sala):

- **El techo mirando abajo no cubre una sala.** Con el gran angular del iPhone se ven cabezas enteras en unos 2,4 × 1,3 m con techo de 2,6 m, y 3,9 × 2,2 m con techo de 3,2 m. Vale para 3 a 8 personas juntas. Para 30 o 50, cámara en una esquina alta.
- **La identidad no se lee de lejos.** Punto de registro: una marca en el suelo a 2 o 3 m de la cámara. Quien se pone ahí enseña su tarjeta y el nombre se une al único punto que hay en esa zona.
- **Tarjeta:** marcador ArUco (`DICT_5X5_50`) de 12 cm para la demo. Un QR del mismo tamaño se lee mucho más cerca, así que para esto es peor.
- **Plan B de identidad:** panel manual (clic en el punto y elegir nombre) o botón «Estoy aquí» en el enlace de cada uno.
- **Vídeo del iPhone al portátil:** Camo por USB (gratis da 720p con la lente normal; el gran angular es de pago) o DroidCam. Reserva: una página en Safari que manda imágenes al servidor. Último recurso: vídeo grabado.
- **Lo primero que hay que probar el sábado:** si el wifi de Nova deja que los móviles vean el portátil.
- **Aviso técnico:** en el `.venv` hay dos OpenCV instalados y se carga la 5.1, no la 4.13.

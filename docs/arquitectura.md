# Vision Network: arquitectura del MVP

Cómo encajan las piezas, los formatos que se pasan y qué hace el código y qué hace Claude. Parte de lo que decidió el equipo el viernes 11-dic (`docs/ideas.md`); lo que se decidió después, con la cámara ya en la sala, está al final, en «Decisiones».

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

Las piezas 1, 2b, 4, 5 y 6 no necesitan la sala: se construyen y se prueban con el simulador.

## Lo que impone la privacidad

Sale de `docs/investigacion/legal.md` (no es asesoramiento jurídico). Son reglas de diseño, no adornos del pitch.

1. **El seguimiento usa solo posición y movimiento.** Reconocer a alguien por su aspecto cuando vuelve a entrar en el plano (ropa, cuerpo, forma de andar) lo trata el Comité Europeo de Protección de Datos como identificación biométrica (Directrices 3/2019, apartado 82). ByteTrack tal cual va bien; no se activa el reconocimiento por apariencia (ReID).
2. **Si se pierde el rastro, el punto se queda sin nombre** hasta que la persona enseñe otra vez su QR.
3. **No se guarda vídeo ni fotogramas** en el producto, tampoco para depurar.
4. **Quien no ha enseñado su QR no tiene trayectoria guardada** ni sale en la lista de nadie. Solo cuenta como número. Los encuentros se guardan solo entre personas con nombre.
5. **Al organizador, solo cifras agregadas**, con un mínimo de 5 personas por cifra. Nada de listas de «los que no hablaron con nadie».
6. **El panel del anfitrión con nombres queda fuera del MVP.** Pediría un permiso aparte. Ya lo habíais dejado para más adelante.
7. **Zona con cámara señalizada y zona sin cámara.** Enseñar el QR es lo que activa el seguimiento.
8. **Pruebas y demo, solo con gente del equipo o que haya dicho que sí.** No vale grabar una zona con todo el mundo dentro.

## Lo que impone la precisión

Sale de `docs/investigacion/competencia.md`, con las dos cifras comprobadas en los artículos.

- En el mejor conjunto de datos público (ConfLab, 48 personas en un evento real), detectar corrillos da un acierto medio (F1) de 0,51. No se puede prometer «hablaste con».
- El resumen dice «coincidiste con». Lo sólido es lo contrario: con quién no coincidiste.
- El resumen deja corregir («con esta persona no hablé»). Responde a la duda de si de verdad hablasteis y mejora los datos.
- Argumento a favor de la cámara: en un estudio con sensores, la gente solo apuntó 202 de las 488 parejas que el sensor sí registró (41 %). Fue en un instituto y un solo día, así que vale como «la memoria olvida más de la mitad», no como cifra de eventos.
- ConfLab usó 10 cámaras cenitales a 3,5 m para una zona de 10 × 5 m. Con un solo móvil se cubre una zona, no una sala.

## Los formatos

Lo que se pasan las piezas entre sí. Con esto fijo, cada pieza se construye y se prueba por separado.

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
- Modelo: `claude-opus-5-5`. Una pasada completa de las 48 cuesta unos 4 $ (medido, en `app/motor/NOTAS.md`).
- Todo se calcula antes de la demo y se guarda. En directo se lanza una sola llamada, para que se vea que es real.
- Claude nunca envía nada. Propone el primer mensaje y la persona lo manda si quiere.
- Las claves, en un `.env` fuera del repo. El repo de la entrega es público.

## La pila

- **Python** para todo lo de detrás (visión, servidor y motor). La visión ya es Python; un solo lenguaje.
- **FastAPI** con WebSocket para el panel en vivo, y **SQLite** en un archivo.
- **Web sin compilación:** HTML y JavaScript con un `canvas` para el mapa de la sala. Si quien haga la web prefiere otra cosa, da igual: solo tiene que hablar los formatos de arriba.
- **Todo en el portátil.** El vídeo no sale de la sala, y eso forma parte del pitch. Los móviles entran por la misma wifi o por un túnel.
- **Dos procesos:** visión (cámara → puntos) y servidor (lo demás). Si la visión se cae, el servidor sigue.

## La visión, antes de probar en la sala (de `docs/investigacion/herramientas-vision.md`)

Probado en el portátil con dos vídeos de Pexels, no con un evento. Lo que se hizo después con la cámara en la sala está en «Decisiones».

- **Detectar cabezas, no personas.** Con el modelo normal (yolo11n), en el vídeo cenital salen 0 personas; con un modelo de cabezas, 57. En el picado, 8 a 15 frente a 123 a 130. Modelo: `pruebas/modelos/cabezas_scuthead_yolov8n.pt` (6 MB, unas 12 imágenes por segundo a 960 px).
- **Seguir por distancia entre centros** (`pruebas/seguidor_centros.py`). Las identidades duran el doble que con el mejor ByteTrack. De reserva, ByteTrack con `pruebas/trackers/bytetrack_parados.yaml`.
- **Nunca `model.track()` sin `tracker=`.** El seguidor por defecto de esta versión de ultralytics se queda con 1 de cada 20 personas.
- **Sin reconocimiento por apariencia (ReID).** Con cabezas no aporta nada (medido) y además es la línea roja legal. El plan B del informe con BoT-SORT y ReID no se usa.
- **Píxeles a metros:** homografía en el plano de las cabezas. Una persona se pone en 4 a 6 marcas medidas del suelo y se apunta dónde sale su cabeza.
- **Sin orientación** en el MVP: la pose desde arriba falla (7 a 13 esqueletos de unas 110 personas).
- **Ojo:** en el cenital, con las cabezas muy cerca de la cámara (techo bajo), el modelo de cabezas vio solo 6 a 12 de unas 20. Es lo primero que hay que medir en la sala.
- **Licencias de los modelos de cabezas: sin comprobar.** Los pesos no se suben al repo público; se deja el comando para bajarlos.

## El detector de corrillos

- Solo cuentan quienes se mueven a menos de 0,3 m/s.
- Un grupo es un conjunto de esas personas que cabe en un diámetro de 2 m (agrupación por enlace completo).
- Se suman segundos por pareja. Un encuentro cuenta si la pareja acumula 60 segundos o más.
- La primera versión está en `pruebas/minimo_grupos.py`. La de la demo está en `app/simulador/detector.py`, con el cambio que se cuenta en «Decisiones».
- El simulador sabe la verdad (quién puso con quién), así que sirve para medir cuánto acierta el detector. Ese número vale para el pitch.

## Decisiones

Lo que se decidió al construir y probar, y por qué.

- **Qué es real y qué se simula.** Real: la cámara, que detecta corrillos de personas de verdad en directo; el motor sobre los datos del kit, y lo que escribe Claude. Simulada, y se dice en voz alta: la noche de las 48 de Madrid. Si la cámara no va en la sala de la presentación, se enseña el vídeo de la prueba del sábado pasando por la tubería en directo, grabado solo con gente del equipo.
- **La cámara va en una esquina alta y en ángulo, no en el techo.** Con techo de 2,6 m, desde arriba vería unos 1,8 × 0,8 m de cabezas (cálculo nuestro). Desde la esquina, a 2,6 m, las personas se ven enteras, así que se detecta el cuerpo (YOLO 11n) y no la cabeza (`app/vision/NOTAS.md`).
- **Una cámara wifi doméstica, la Imou.** Se enchufa y se queda fija, se apunta girándola desde su app y la imagen entra por wifi (RTSP, flujo principal) sin programas como Camo. Y vale para el pitch: sirve una cámara wifi doméstica cualquiera.
- **Para que cuadre con lo legal, en la app de Imou se apagan el audio, la grabación en la nube y en tarjeta y los avisos de personas.** Si no, la propia cámara guarda vídeo o lo sube a la nube de Imou, y deja de ser verdad que «el vídeo no sale de la sala».
- **Si la wifi de la sala no deja que el portátil vea la cámara, el portátil hace de zona con cobertura** (Configuración → Zona con cobertura inalámbrica móvil, banda de 2,4 GHz, que es la de la Imou) y la cámara se conecta ahí.
- **El detector agrupa en modo «seguido»,** no con enlace completo instante a instante: sigue cada corrillo en el tiempo. En una sala llena, el de espaldas del corrillo vecino está a medio metro y con el enlace se colaba en el grupo. Da F1 0,62 en la sala simulada, y cuando dice «no coincidisteis» acierta el 91 %, que es la cifra del pitch (`app/simulador/NOTAS.md`).
- **Qué conversaciones valían la pena lo decide Claude antes del evento,** leyendo la inscripción de toda la sala con su texto libre, y no cinco reglas fijas sobre las casillas, que siguen para comparar. Valen 65 y pasaron 22 (34 %) (`pitch/pizarra.md`, apartado 2).
- **El motor se pasa una vez y se guarda.** La pasada de las 48 cuesta unos 4 $ y tarda 5 minutos y medio; la llamada de la demo cuesta 0,04 $ con la caché caliente. Con los encuentros del detector actual (397 parejas) salen 103 recomendaciones para 46 personas, sin nada marcado, y Andrés (R051) sale el primero para Ignacio (R066). Si cambia `encuentros.json`, hay que volver a pasarlo.
- **Identidad: tarjeta a dos caras con un marcador ArUco** (`DICT_5X5_50`, 12 cm), porque las de cordón se dan la vuelta solas y un QR del mismo tamaño se lee mucho más cerca. Con la Imou a calidad máxima se lee hasta unos 8 m (simulado, `app/tarjetas/NOTAS.md`). En el punto de registro, a 2 o 3 m de la cámara, la persona enseña su tarjeta y el nombre se une al único punto que hay en esa zona. Plan B: el panel manual (clic en el punto y elegir nombre) o el botón «Estoy aquí» en el enlace de cada uno.

## Siguientes pasos

- Probar las tarjetas impresas con la Imou en la sala: la lectura hasta 8 m está simulada.
- Unir las tarjetas a la visión. El servidor ya acepta anclajes por el mismo WebSocket que las posiciones.
- Medir con más gente cuántas veces se intercambian los números entre vecinos de un mismo corrillo.
- Añadir al texto de consentimiento del informe que tu nombre también lo puede ver alguien a quien se le recomiendas, no solo quien coincidió contigo.

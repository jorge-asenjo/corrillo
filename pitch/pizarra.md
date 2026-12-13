# Pizarra: qué datos cogemos y cómo se convierten en dinero

12-dic, después de la charla con el mentor de Karumi. Lo que nos pidió: **«dame un número»**. Que el organizador vea en qué se traduce en dinero, y que en la demo se vea un plano con gente moviéndose y el número subiendo, como la bolsa.

## Para copiar en la pizarra

| | |
|---|---|
| **Cámara** | Puntos, corrillos, minutos y zonas. Sin caras, sin audio, sin vídeo |
| **Inscripción** | Qué busca y qué ofrece cada uno |
| **Claude, antes** | Qué conversaciones valen la pena y por qué |
| **El número** | Pasaron 22 de las 65 que valían la pena (34 %) |
| **Asistente** | A quién le faltó conocer: casi 2 de media. Gratis |
| **Organizador** | El número y el mapa de la sala. Paga |
| **Expositor** | Informe de su stand; nombres solo con el sí de cada uno. Se lo vende el organizador |
| **Dinero** | Los stands son el 60 % de lo que ingresa una feria y cada año se va un 25-35 % de las empresas. En el foro de la UC3M, que se queden 5 de 158 son 15.000 € |

---

## 1. Lo que coge la cámara (y nada más)

| Dato | Cómo sale |
|---|---|
| Dónde está cada persona | Un punto en el plano, varias veces por segundo. Sin cara |
| Quién es | Solo si ha enseñado su tarjeta (código impreso por las dos caras). Si no, es un punto sin nombre |
| Con quién está y cuánto rato | Mismo corrillo, sale de las posiciones |
| En qué zona | Barra, stand, escenario, puerta |
| Cuándo llega y cuándo se va | Entrada y salida |

**No cogemos:** caras, audio, vídeo guardado ni emociones (la Ley de IA las prohíbe en el trabajo y la educación). A la GSMA le pusieron 200.000 € de multa por el reconocimiento facial del Mobile de 2021.

## 2. Lo que ya sabemos antes: la inscripción

Rol, sector, qué busca, qué ofrece, si contrata, a qué empresas quiere entrar y a quién conoce ya. En el kit de Nova vienen las 48 personas de Madrid con todo esto.

Con eso se decide, **antes del evento**, qué conversaciones valdrían la pena. Lo decide Claude (`app/motor/valor.py`): lee la inscripción de toda la sala, texto libre incluido, y para cada persona dice con cuáles de las que no conoce le vale la pena hablar, por qué motivo y por qué. No sabe qué pasará: decide antes y se guarda. Una pareja vale si a uno de los dos le vale. Los motivos son cinco:

- **Empresa objetivo:** uno está o estuvo en la empresa a la que el otro quiere entrar, y eso le sirve.
- **Trabajo:** uno quiere cambiar y el otro contrata en lo que busca (o al revés).
- **Entrevista:** uno quiere prepararla y el otro está o estuvo dentro de donde quiere ir.
- **Mentoría:** el otro ya hizo el camino que uno quiere hacer.
- **Negocio:** clientes, pacientes, derivaciones, socios, encargos o inversión.

Antes lo hacían cinco reglas fijas sobre las casillas, que siguen ahí para comparar (`app/simulador/valor.py --reglas`): daban 135 y pasaban 41. Claude descarta 97 de esas. Por ejemplo, a Ignacio, que busca pacientes, le juntaban con quien lleva la comunicación de una fundación porque marcó «Dar trabajo o encargos». Y encuentra 27 que las reglas no ven, todas entre sectores distintos, como un headhunter que coloca comerciales de software y un comercial de software que quiere cambiar. El detalle está en `app/simulador/salida/valor_comparacion.md`.

El valor depende del evento, como dijo el mentor. En un foro de empleo vale más la empresa que contrata. En South Summit, el inversor. En una feria de universidades, el padre que paga la matrícula.

## 3. El número: conversaciones que valían la pena

**De las conversaciones que valían la pena, ¿cuántas pasaron?**

En la noche simulada (las 48 de Madrid, una hora), con lo que vería la cámara:

| | |
|---|---|
| Conversaciones que valían la pena en la sala | **65** |
| Las que pasaron | **22 (34 %)** |
| Por motivo | Mentoría 11, empresa objetivo 10, entrevista 5, trabajo 5, negocio 2 |
| Personas que se fueron sin ninguna | 21 (6 de ellas no tenían en la sala a nadie que les valiera) |
| Pendientes por persona, de media | **1,8**: su «te faltó conocer» |

Honesto: la cámara cuenta de más. En la verdad del simulador pasaron 17, no 22. Lo sólido es lo contrario: si nunca coincidisteis, no hablasteis.

En la demo, el contador sube en directo: **0 → 22 de 65**. Es lo que pidió el mentor.

## 4. Quién recibe qué

| Quién | Qué recibe | ¿Paga? |
|---|---|---|
| **Asistente** | Con quién coincidió y a quién le faltó conocer, con el motivo. Presentación solo si aceptan los dos | No |
| **Organizador** | El número, el informe del evento, el mapa de zonas y la comparación con el evento anterior. Sin nombres | **Sí** |
| **Patrocinador o expositor** (a través del organizador) | Su stand: cuántos pararon, cuánto rato y de qué tipo (agregado). Con el sí de cada persona, sus nombres | Lo paga el organizador dentro del patrocinio, o el expositor como extra |

Es lo que el mentor llamó *double upsell*: le vendemos al organizador y él se lo vende a sus patrocinadores con una cifra.

## 5. Cómo se convierte en dinero para el organizador

**De dónde saca el dinero un organizador.** En una feria B2B, el 60 % viene de los stands, el 20 % del patrocinio y solo el 16 % de las entradas (CEIR, 2026). Quien paga de verdad es el expositor, y el expositor no sabe medir lo que se lleva:

- Más de la mitad de los expositores no se fía de cómo mide su retorno (EXHIBITOR, 2023).
- Menos de la mitad cree que su inversión mereció mucho la pena (EVOLIO, 21.269 encuestas).
- Cada año se va entre el 25 y el 35 % de los expositores (Map Your Show, el proveedor).
- El organizador dedica el 20 % del presupuesto al networking, pero solo el 34 % paga por medirlo (Freeman, 2025).
- El 51 % de los asistentes vuelve si el networking le fue bien, y es el primer motivo para volver (Freeman). Hoy solo repite el 30 % del público (PCMA, 2026).

**Lo que hace el número con ese dinero:**

1. **Que el expositor renueve y pague más.** Hoy le vende el stand sin pruebas. Con el informe le puede decir algo así (ejemplo inventado): «Pararon en tu stand 120 personas, 35 con el perfil que buscabas, 6 minutos de media. Y 40 que buscaban trabajo en tu sector no llegaron a pasar».
2. **Que vuelvan los asistentes.** Puede prometer una cifra que hoy se inventa o no se da, del tipo «el 60 % se fue con 3 conversaciones que valían la pena» (cifra de ejemplo). Y a cada uno le llega su «te faltó conocer», que es una razón para volver.
3. **La sala.** Dónde pasa de verdad el networking (la barra, no los stands del fondo), para el plano y para poner precio a los stands por zona.

**Un caso con precios reales: el foro de empleo de la UC3M (Forempleo).** Cada empresa paga 3.000 € + IVA por un stand de unos 6 m². Van 158 empresas y 7.000 visitantes al día. Son hasta 474.000 € en stands.

- Si se va el 25 % de las empresas, son unas 40 que hay que sustituir cada año, unos 120.000 € en juego.
- Si el informe convence para quedarse a 5 de ellas, son 15.000 € al año. Es una hipótesis nuestra, no un dato.
- Las empresas ya pagan por esto en otras ferias: de 255 a 685 $ por escanear contactos (Vendelux, 2026).
- Otros precios de stand en España: Comillas, 1.800 € (2024). South Summit valoró en 84.900 € un stand de 30 m² (BOCM, 2023). La fundación de la Universidad de Barcelona pagó 40.658 € por su espacio en 4YFN 2027 (contrato público).

**La cuenta que pidió el mentor** («te ha costado 100.000 € y has sacado 20 veces eso»):

> valor generado = conversaciones que valían la pena y pasaron × lo que cuesta conseguir un contacto así por otra vía

- En una feria, cada contacto cuesta unos 112 $ (Cvent, el proveedor). Fuera de una feria, el primer contacto con un cliente sale por 1.039 $ (CEIR; el dato es antiguo, de hacia 2011).
- En nuestra noche simulada: 22 conversaciones × 112 $ ≈ **2.500 $ en una hora con 48 personas**. Vision Network cobraría 144 € (3 € por asistente): unas 17 veces lo que cuesta. Es una referencia para el pitch, no una medida.
- Si la conversación es con alguien de la empresa a la que quieres entrar, vale más: una recomendación de alguien de dentro multiplica por 8 la probabilidad de que te contraten (1 de cada 25 frente a 1 de cada 200, Greenhouse vía Bloomberg).

**Ojo, en contra:** menos del 10 % de los expositores descarga su informe de contactos en los 90 días siguientes (Swapcard). Un informe más no basta. Tiene que llegar hecho, con un número y con a quién escribir.

## 6. Lo que no vendemos

- **Datos de personas con nombre a terceros: no.** Al organizador le llegan cifras agregadas. Los grupos de menos de 5 personas no se cuentan.
- **Nombres a un patrocinador: solo con el sí de esa persona**, como el escáner de contactos de las ferias, que ya existe y se paga. Darle la lista a un patrocinador pide un consentimiento aparte (autoridad de datos irlandesa).
- El mentor quería «nombre y apellido». Se puede, pero con el sí de cada uno. Y eso es justo lo que hace que la gente acepte la cámara.

## 7. Lo que tiene que decidir el equipo

1. **El caso del pitch.** Tres opciones:
   - **Evento de talento:** Nova, o un foro de empleo de universidad. El dataset de Nova es de talento: 25 de 48 quieren cambiar de trabajo y 8 contratan. La empresa que contrata es el patrocinador natural. Encaja con el *double upsell* y con lo que Jorge decía de los foros de empleo.
   - **Startups e inversión:** South Summit. El jurado lo entiende al momento, pero no tenemos datos de inversores (en el kit solo 2 invierten).
   - **Comunidad que repite:** Nova por sí misma. Es el cliente más cercano (está en el jurado), pero en 2024 escribió que los eventos ya no eran su principal fuente de valor.
2. **El nombre del número.** «Conversaciones que valían la pena», «conexiones que valen» o algo más corto.
3. **Cómo se cobra.** Por asistente (3 €, ver `negocio.md`), o por evento más un informe por patrocinador.
4. **Quién decide qué vale.** Decidido el 13-dic: Claude, antes del evento (apartado 2). Suma al 50 % de «buen uso de Claude»: Claude decide qué valía la pena, la cámara cuenta qué pasó y Claude explica qué faltó.

## Fuentes de las cifras nuevas

- CEIR, reparto de ingresos (2026): https://www.pcma.org/ceir-independent-show-organizers/
- EXHIBITOR, medición del retorno (2023): https://exhibitoronline.com/topics/article.asp?ID=3405
- EVOLIO, lo que quieren los patrocinadores (2024): https://www.pcma.org/what-event-sponsors-want/
- Map Your Show, expositores que se van (2025): https://blog.mapyourshow.com/blog/could-a-change-in-outlook-plug-the-leaky-bucket-of-exhibitor-churn
- Freeman, Networking Trends Report (2025): https://www.freeman.com/wp-content/uploads/2025/07/Freeman-Trends-Report-Summer-2025-Networking.pdf
- PCMA, público que repite (2026): https://www.pcma.org/retention-is-real-growth-strategy/
- UC3M Forempleo 2025, dossier: https://web.archive.org/web/20250519174111/https://forempleo.uc3m.es/empresas2025/wp-content/uploads/sites/20/2025/04/Dossier_Forempleo_2025.pdf
- South Summit, convenio (BOCM, 27-abr-2023): https://www.bocm.es/boletin/CM_Orden_BOCM/2023/04/27/BOCM-20230427-36.PDF
- 4YFN 2027, contratos: https://contratos.gobierto.es/licitaciones/5137547
- Cvent, coste por contacto en feria (2025): https://cvent.com/en/blog/events/trade-show-statistics
- CEIR, coste de un contacto (antiguo): https://www.exhibitoronline.com/topics/article.asp?ID=1224
- Swapcard, informes de contactos sin descargar (2025): https://www.swapcard.com/blog/swapcard-event-engagement-report-digital-revenue-exhibitor-roi
- Vendelux, precio del escáner de contactos (2026): https://vendelux.com/lead-retrieval/lead-retrieval-cost

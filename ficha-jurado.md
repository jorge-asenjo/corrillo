# Ficha del jurado (fase 0, 24-nov-2026)

## Lo publicado el 11-dic (manda sobre lo de abajo)

Fuente: `Nova_Hackathon_The_Challenge.pdf`, repartido en el evento.

- **Reto:** «Build AI solutions that help people connect professionally».
- **Jurado:** Javier Vadillo (Karumi), Ramón (Nova), Eduardo (Claude Community Madrid) y Cristian (Nova).
- **Rúbrica:**
  - 50 % MVP: funciona en directo, profundidad técnica, buen uso de Claude y uso real de los datos.
  - 25 % negocio: problema y usuario claros, quién paga y por qué, y por qué ahora.
  - 25 % pitch: historia clara, demo en directo (no vídeo) y en tiempo.
- **Entrega, domingo 13 a las 15:30:** producto que funcione con enlace al repo, hasta 5 diapositivas (problema, usuario, producto, negocio y siguientes pasos) y un vídeo de 1 minuto por si falla la demo.
- **Demos:** 5 minutos y 3 de preguntas. Deliberación a las 18:00 y premios a las 18:30.
- **Horario de la oficina:** viernes hasta las 23:00, sábado de 9:00 a 22:00 y domingo desde las 9:00.
- **Áreas que proponen:** redes sociales con IA («LinkedIn is broken»), eventos nuevos, comunidades nuevas, agentes que conectan o aconsejan, mentoring, redes dentro de empresas, otras formas de encontrar trabajo (becarios y oficios) e idea propia. Dicen que quieren variedad.
- **Datos:** kit con 200 personas (26 preguntas), 788 etapas laborales, 655 empresas inventadas y 415 relaciones. Es simulado a partir de trayectorias reales anonimizadas; el LEEME pide contrastar las cifras con personas de verdad. Copia en `kit/`.
- **Nova Recruiter:** MCP en staging (`recruiter-staging.novatalent.com`), plan Growth con tarjeta de prueba de Stripe.
- **Patrocinan:** Claude, Karumi, Prosper y Nova. Qué es Prosper y qué pide: [POR CONFIRMAR].
- **Créditos:** 100 $ de API por participante, una sola vez y con el Org ID de la Consola.
- **Siguen sin publicarse:** premios, si se puede reutilizar código y si se puede probar con los asistentes.

Fuentes: la página de Luma (leída con su API pública el 24-nov), las páginas de Luma de los dos hackathons anteriores de la serie, los términos de los eventos de Claude Community, novatalent.com y el Gmail de Jorge (solo lectura).

## Lo que NO está publicado (no inventar)

- **Jurado:** no se sabe quién juzga.
- **Criterios:** no hay rúbrica ni pesos.
- **Premios:** no se publican.
- **Equipos:** no se sabe el tamaño. Los forman ellos: la solicitud es individual. En HappyRobot eran de 3 a 4.
- **Plazo de solicitud:** no se publica. A 24-nov el registro sigue abierto, con 50 plazas por aprobación y sin lista de espera en Luma.
- **Reutilizar código:** las bases no dicen nada, y los términos de Claude Community tampoco. En los hackathons de Anthropic está prohibido reciclar un proyecto entero. Pregúntalo el viernes a las 18:30 y declara siempre lo que reutilices.
- **Uso de IA:** es un «Weekend-long Claude Code hackathon», así que se espera Claude Code.

## Formato

- **Viernes 11:** a las 18:00 abren puertas. A las 18:30, el reto, el dataset y la API. A las 19:00, se forman los equipos y se empieza.
- **Sábado 12:** todo el día para construir, con mentores que pasan por los equipos.
- **Domingo 13:** sprint final, demos a las 15:00, y cierre y networking a las 17:00.
- **Cuánto tiempo por equipo (estimación mía, no publicado):** 50 personas en equipos de 3 a 5 son entre 10 y 15 equipos en unas 2 horas, así que de **5 a 8 minutos por equipo, con preguntas**.
- **Se juzga en directo.** No se pide vídeo.
- Hay comida, y cada uno lleva su portátil. Hay que dar el teléfono para inscribirse.

## Qué quiere cada uno

**Nova Talent** (anfitrión y dueño del dataset y de la API):
- **Qué es:** una red profesional «merit-based», con entrada por selección. Más de 25.000 miembros en más de 80 países y eventos en más de 30 ciudades; Madrid es de las más activas.
- **Productos:**
  - **Gravity®**, que empareja 1-a-1 cada semana.
  - Mentoring y grupos por sector o ciudad.
  - **Nova Recruiter**, una plataforma agéntica para buscar, encontrar y contactar talento. Según Product Hunt y el buscador (no lo he comprobado en su documentación): más de 800 millones de perfiles públicos, una «Talent Score» y **un servidor MCP para usarlo desde Claude**.
  - **Radar**, para evaluar talento a escala (solo he visto el título en su blog).
- **Lo que está probando:** «Curated Matching». Le dices a quién quieres conocer y te propone de 1 a 3 personas, con el porqué. Lo he visto en una landing de un repo público de sep-oct 2026; no está confirmado que sea oficial.
- **Lo que gana con el hackathon:** que se usen su API y su MCP (marketing para desarrolladores), ideas para Gravity y para sus eventos, y conocer a 50 builders en su oficina, que es cantera.
- **Lo que deja bien a Nova:** que su dataset o su API sean la columna del proyecto y que se vea que su red vale más en la era de la IA.
- **Sus dolores conocidos:** ver `dolores.md`, fila 12, y los plantones de Gravity en la fila 6.

**Claude Community Madrid** (Geoffrey Rolin Jacquemyns y Eduardo García Garzón):
- **Qué es:** voluntarios de la comunidad. Según sus términos, **no es un evento oficial de Anthropic**.
- **Geoffrey:** «Organising events for founders to meet, connect and push further».
- **Eduardo:** Head of AI en Shakers (HR Tech) y embajador de la comunidad.
- **Lo que quieren:** que se vea Claude Code construyendo cosas reales, que el patrocinador quede contento y repita, y que la serie de Madrid siga.
- **El lema del calendario:** «keep thinking». Anthropic da un premio con ese nombre a quien «pushed past the obvious».

## Lo que se repite en la serie (pista del gusto del jurado)

| Hackathon | Cómo se juzgó |
|---|---|
| Causa Prima (octubre) | No he encontrado nada público. Solo «the great success…» en la página de Nova. |
| «Close the Books» (7-nov, con Talky y UCppM) | Leaderboard en directo y un benchmark oculto. Puntuaba la precisión contable, la conciliación, la detección de fraude, la **«safe autonomy» y la «auditability»**. |
| HappyRobot (28-nov) | Puntuación contra compradores simulados ocultos. Además, los jueces miran **lo seguro que es el bucle («no regressions, every change explained»)** y la demo. |
| Nova (11-dic) | **No hay benchmark: el reto es abierto.** Lo más probable es que pesen la demo y el criterio del jurado. Es una inferencia. |

En la serie se repiten tres cosas:
- El patrocinador pone los datos y el problema.
- Ellos forman los equipos.
- Premian la **autonomía segura y explicable**, no solo que funcione.

**Ganadores anteriores:** no hay rastro público. Busqué el 24-nov los de Causa Prima y los de «Close the Books», y no salen.

## Rúbrica de referencia (no es la de este hackathon)

Anthropic, en «Built with Opus 4.6» (copia de un participante): demo 30 %, impacto 25 %, uso del modelo 25 % y profundidad 20 %. En profundidad preguntan: «Did the team push past their first idea?». Úsala solo como orientación hasta que publiquen la suya.

## Para el viernes a las 18:30 (preguntar en el briefing)

- ¿Quién juzga y con qué criterios? ¿Cuántos minutos por demo?
- ¿Qué tiene el dataset? ¿Son datos reales de miembros o sintéticos? ¿Qué devuelve la API y qué límites tiene?
- ¿Se puede llevar código o piezas hechas antes?
- ¿Se puede probar con los asistentes del propio evento? Hay 50 personas haciendo networking todo el fin de semana.

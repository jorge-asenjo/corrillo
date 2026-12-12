# Nova Talent: lo público sobre su API, sus datos y sus productos

Investigación del 1-dic-2026. Sirve para llegar al viernes 11 a las 18:30 sabiendo qué hay detrás de «un dataset y una API de búsqueda de talento».
Solo hechos y fuentes. Lo que es inferencia va marcado.

## En corto

- Las bases solo dicen «a dataset and talent search API provided by Nova». Lo explican el viernes a las 18:30. No hay nada más publicado.
- Nova no tiene documentación pública para desarrolladores ni una API abierta. No he encontrado ninguna.
- Lo público es Nova Recruiter, el buscador de talento para reclutadores. Tiene un MCP para Claude, pero solo en los planes de pago.
- La serie ya hizo un hackathon así. En Causa Prima (oct-2026) cada equipo recibió una clave en un papel, un SDK de un solo archivo y unas reglas. Inferencia: puede que el viernes den algo parecido.
- Hay dos fuentes de datos posibles, y no sé cuál será: los perfiles públicos de Nova Recruiter (más de 800 millones) o los miembros de la red Nova (unos 25.000). [POR CONFIRMAR]
- Nova ya hace tres cosas: buscar (Recruiter y su MCP), emparejar 1-a-1 cada semana (Gravity) y proponer de 1 a 3 personas con el porqué (Curated Matching, en piloto).

---

## 1. Lo que dicen las bases

- Página de Luma, leída con su API pública el 1-dic-2026: «with a dataset and talent search API provided by Nova».
- Horario del viernes: «18:30 challenge briefing, dataset and API walkthrough · 19:00 team formation and hacking starts».
- La lista de invitados está oculta (`show_guest_list: false`).
- No dicen qué tiene el dataset, si son datos reales de miembros, qué devuelve la API ni qué límites tiene.

## 2. Cómo dio el material el hackathon anterior de la serie

Causa Prima, 2-4 oct 2026, mismos organizadores. Lo sé por el repo público de un equipo: [claude-hackaton-madrid-team-1/bazaar](https://github.com/claude-hackaton-madrid-team-1/bazaar), carpeta `vendor/bazaar-kit`.

- Un SDK de Python en un solo archivo, sin dependencias, más un agente de ejemplo para arrancar en cinco minutos.
- Una URL base y una clave por equipo, «the key on your team's slip». Va en la cabecera `X-Team-Key`. `/api/me` sirve para comprobar que funciona.
- Un `RULES.md` con las reglas que puntúan, y horario de juego: viernes de 19:00 a 23:00, sábado de 9:00 a 23:00 y domingo de 9:00 a 15:00. «Outside those hours nothing ticks.»
- Errores con código, y «A refused request costs nothing».
- Cada equipo tenía su organización en GitHub (`claude-hackaton-madrid-team-N`).

Inferencia, no confirmada: el viernes puede haber un kit parecido, con clave por equipo, SDK, reglas y límites de uso. Causa Prima era un juego con puntuación automática; aquí el reto es abierto (`ficha-jurado.md`).

## 3. Nova Recruiter, el buscador de talento

Web: [novarecruiter.ai](https://www.novarecruiter.ai/). El blog de novatalent.com redirige ahí. La app está en `recruiter.novatalent.com` y la ayuda en `help-recruiter.novatalent.com`. Según un directorio externo, es de NGlobal Holding AB, en Estocolmo (vía buscador).

Datos (todo lo dice Nova)
- Más de 800 millones de perfiles públicos.
- Más de 25.000 profesionales de la red Nova, preseleccionados, que aceptaron que se les encuentre. Se buscan junto a los públicos.
- Talent Score: su señal de calidad propia, hecha con más de 150.000 evaluaciones de su red de reclutadores. No explican cómo se calcula. Nadie lo ha auditado por fuera.
- Un directorio externo dice que es más fuerte en DACH, Reino Unido y el sur de Europa (vía buscador).

Cómo busca ([ayuda](https://help-recruiter.novatalent.com/en/how-the-search-engine-works))
- Primero filtra y después ordena.
- Cada filtro puede ser «must have», «nice to have», «current only» o incluir y excluir.
- Se ordena por Relevance (por defecto), por Best Talent Score o por Best matches first (Match Score).
- Una búsqueda bien hecha suele dar entre 100 y 500 resultados.
- Ejemplo de su web: «Search for AI Engineers in Madrid, 2–4 years, Gen AI experience, expert Python.»

Qué trae cada perfil ([ayuda](https://help-recruiter.novatalent.com/en/reviewing-a-candidates-profile))
- Historial laboral: puesto, empresa, duración y descripción.
- Formación y habilidades.
- El enlace a su perfil de LinkedIn.

Contacto
- Secuencias por 4 canales: correo, LinkedIn, InMail y la red Nova. Las respuestas llegan a una sola bandeja.
- Los mensajes se personalizan con IA y se ven antes de enviarlos. La secuencia para cuando el candidato contesta.
- Se puede enviar desde el buzón del responsable de contratación.
- Nova dice que con los 4 canales hay 2,5 veces más respuestas. Es su cifra.

El MCP ([página](https://www.novarecruiter.ai/solutions/mcp))
- Funciona con Claude, ChatGPT, Gemini, Cursor y Slack.
- Sus 10 herramientas principales:
  - buscar: `search_create`, `search_results` y `agent_search_criteria`;
  - lista corta: `shortlist_add_profiles` y `shortlist_profiles`;
  - campañas: `campaign_create`, `campaign_preview_message` y `campaign_pause_resume`;
  - conversaciones: `conversation_messages` y `conversation_send_message`.
- Los ejemplos usan además `search_list`, `shortlist_create`, `campaign_launch` y `conversation_list`.
- Cada mensaje lo aprueba el usuario antes de que salga.
- No publican la URL del servidor ni cómo se autentica. El botón «Connect to Claude» lleva al registro.
- En junio de 2026 añadieron «MCP: AI campaign creation and location exclusions».

Planes y créditos ([ayuda](https://help-recruiter.novatalent.com/en/p) y [blog](https://www.novarecruiter.ai/blog/talentium-vs-nova-recruiter/), actualizado el 22-oct-2026)
- Un crédito se gasta solo al meter a un candidato en una secuencia de contacto, con la secuencia entera incluida, o al exportar un candidato. Buscar no gasta.
- Planes:

| Plan | Precio al mes | Créditos al mes | MCP | Crédito extra |
|---|---|---|---|---|
| Free | 0 € | 10 | No | No se puede pasar del límite |
| Starter | 49 € | 50 | Sí | 1 € |
| Growth | 199 € | 300, hasta 3 personas | Sí | 0,50 € |
| Enterprise | A medida | A medida | — | — |

Cumplimiento
- El pie de su web dice ISO 27001, RGPD y alineado con la Ley de IA de la UE.
- Un directorio externo decía en el segundo trimestre de 2026 que la ISO 27001 estaba «in progress». [POR CONFIRMAR]

Lo que no hay
- No hay documentación de API pública, ni límites de uso publicados, ni un plan para desarrolladores.

## 4. La red Nova: Gravity, el directorio y Curated Matching

Gravity
- Un 1-a-1 de 30 minutos, cada semana o cada dos, con un miembro al que no conocerías de otra forma.
- Nova dice que lo empareja una IA según tus objetivos, necesidades e intereses, y que aprende de lo que valoras.
- Su página de membresía dice que las valoraciones y la opción de reprogramar «have reduced no-shows significantly». Es decir, los plantones eran un problema (ver `foros-resenas.md`, N2).
- Va incluido en la cuota: 199 € al año o 499 € de por vida (precios de 2025).

El directorio de miembros (newsletter de los fundadores, 8-nov-2024, [Talent First](https://talentfirst.substack.com/p/the-directory-our-final-move-to-become))
- Al pedir una conexión hay que decir para qué: mentoría, inversión, contratación…
- Como mucho, 5 conexiones nuevas al mes fuera de tu red y 400 perfiles vistos al mes.
- El código de conducta prohíbe usar una conexión para venderle algo a alguien fuera de la plataforma escondiendo la intención.
- Cerraron la versión abierta anterior porque «did not scale» y dio lugar a contactos que «weren't always appropriate or welcomed».
- Dicen que la actividad semanal llegó al 57 % tras lanzarlo. Es su cifra.
- Si estas reglas siguen igual en dic-2026: [POR CONFIRMAR].

Curated Matching, en piloto
- Fuente: el repo público [lucia-mataesp/nova-curated-matching](https://github.com/lucia-mataesp/nova-curated-matching) (sep-oct 2026) y su web, `nova-curated-matching.vercel.app`.
- Consulta la base interna de Nova, así que lo hace alguien de dentro. Que sea oficial: [POR CONFIRMAR].
- Para el miembro: «Tell us who you'd like to meet». Le propone de 1 a 3 personas y por qué, y «you send the connection request yourself» en el perfil de Nova.
- Cómo funciona por dentro:
  1. Un formulario: quién eres, qué buscas y un texto libre.
  2. Filtros fijos: tipo de organización, tamaño, país, sector y seniority.
  3. Si nadie pasa los filtros, los relaja y le dice al usuario cuál ha relajado y por qué.
  4. Baja en la lista a quien ya se ha propuesto mucho en los últimos 30 días, y sube a quien ha estado activo en los últimos 30 días.
  5. Claude Haiku 4.5 elige de 1 a 3 entre un máximo de 25. Da un motivo por persona y una confianza de 0 a 100; por debajo de 50, no fuerza ninguna propuesta.
  6. Mide pulgar arriba o abajo por propuesta, una nota del formulario y los clics en «Connect», «to measure suggestion-to-action rate».
- Datos de cada miembro en ese piloto (pista de cómo puede ser el dataset, sin confirmar):
  - nombre, titular, empresa y país (guardado en español);
  - sector, con 15 opciones: CEO y emprendimiento, datos, ingeniería, finanzas, RR. HH., inversión, legal, salud, marketing, operaciones, producto, ventas, software, estrategia y otros;
  - seniority, con 6 niveles: de becario a fundador;
  - tipo de organización (8) y tamaño (4);
  - sectores en los que trabajó antes;
  - si es mentor y si está disponible;
  - la última conexión;
  - enlace al perfil: `app.novatalent.com/members/<id>`.
- Los commits muestran en qué se fijan: lo que se sugiere y luego se hace, no saturar a los miembros más pedidos, ser honestos cuando relajan un filtro y que sea la persona quien envía la petición.

## 5. Un endpoint público que existe y que no hay que usar

- `quasar.novatalent.com/public/events/<id>` devuelve un evento de Nova sin pedir clave. Lo encontré en las notas públicas de un ponente de un evento de Nova de jun-2026 (repo santos-sanz/agents-for-pm-nova).
- Lo abrí una vez, con el evento de ese repo. Devuelve el título, las fechas, el formato, las entradas y el mercado.
- Pero también devuelve datos personales del anfitrión (nombre y correo) y el enlace de la videollamada de un evento solo para miembros.
- No lo he vuelto a llamar, ni con otros números, ni he guardado esos datos aquí.
- No sirve para el hackathon y no conviene usarlo. Si acaso, se le puede contar a Nova en privado, con el OK de Jorge.

## 6. Lo que no es Nova Talent

- `nova.dweet.com` y `docs.nova.dweet.com` son «Nova», de Dweet, otra empresa de búsqueda de talento con API. No tiene nada que ver.
- La «Talent API» de Talent Protocol es otra cosa (Web3).
- Hay repos llamados «nova-talent» que son agencias de modelos u otros proyectos.

## 7. Preguntas sobre la API para el viernes a las 18:30

1. ¿La API es la búsqueda de Nova Recruiter (perfiles públicos) o la de los miembros de la red Nova?
2. ¿El dataset es de miembros reales, anonimizado o sintético? ¿Qué campos tiene?
3. ¿Hay límites de llamadas o de créditos? ¿Dan una clave por equipo?
4. ¿La API solo lee o también deja contactar o enviar algo? ¿Se puede usar el MCP de Nova Recruiter?
5. ¿Se puede probar con los asistentes del evento? ¿Con qué consentimiento? (ver `eventos-conferencias.md`, E3: RGPD y lista de asistentes)

Fuentes no enlazadas arriba: [novarecruiter.ai](https://www.novarecruiter.ai/), [página de membresía de Nova](https://novatalent.notion.site/A-Membership-that-Changes-Lives-34679ac114a14b94922f9a7adbec18ef) y [novedades de Nova Recruiter](https://help-recruiter.novatalent.com/en/updates-new-features).

## El MCP, conectado (12-dic-2026, noche)

- Cuenta de staging de Jorge, empresa «Vision Network» (web vision-network.space), plan Growth con la tarjeta de prueba de Stripe. No se cobra.
- URL del servidor MCP: https://staging-parallax.preview.novatalent.com/recruiter/mcp. Está en Claude Code como `nova-recruiter`, en local, en centro y en esta carpeta. Se inicia sesión con `/mcp`.
- Tiene muchas más herramientas que las 10 de la web: búsquedas, listas cortas, campañas, conversaciones, ATS (vacantes, candidatos, pipeline), CRM, contexto de empresa y créditos.
- Prueba: «AI engineers en Madrid, 2-6 años, Python, startups» da 500 perfiles. Vienen anonimizados (id `anon-…` y nombre con inicial, p. ej. «Fabián U.») con puesto, empresa, formación y un % de encaje.
- En Configuración › API se pueden crear claves para llamar a Nova sin MCP.
- Con el MCP no se lanzan campañas ni se mandan mensajes: LinkedIn y el correo no están conectados, y así se quedan.

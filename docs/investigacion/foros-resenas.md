# Reseñas de 1-3 estrellas de apps de networking

Investigación del 24-nov-2026 para el hackathon «Claude Community × Nova Hackathon: Reinventing Networking» (Madrid, 11-13 dic 2026).
Fuente: reseñas públicas de 1-3 estrellas. Solo dolores de usuarios, no ideas de producto.

---

## 1. Método

### Qué busqué
- **Nova Connect (patrocinador).** Feed RSS público del App Store en 15 tiendas (us, es, gb, it, fr, de, pt, se, nl, ch, ie, in, br, mx, ar). Google Play (`com.novaconnect`). Trustpilot (`novatalent.com`), filtrado a 1-3 estrellas, y 3 reseñas abiertas una a una. La página pública de la membresía de Nova (Notion), para contrastar lo que dice la empresa.
- **Apps de networking 1-a-1 y de comunidad.** Feed RSS del App Store de EE. UU. (las 50-150 reseñas más recientes) de Lunchclub, Bumble BFF (antes Bumble for Friends), Meetup y Happenstance. Añadí Clockout («Meet Ambitious People», 8.049 valoraciones), Fishbowl, Owwll, Grip y Brella (networking en congresos). Comentarios de Product Hunt (Lunchclub) y de un foro (Searchfunder, sobre Boardy). Reseñas antiguas de Shapr vía el agregador justuseapp.
- **CRM personales.** Feed RSS del App Store de Clay (hoy «Mesh: Contacts + CRM»), Covve y Dex.
- Clasifiqué las reseñas de 1-3 estrellas con un script de palabras clave (no-show, red vacía, venta o estafa, emparejamiento, seguimiento, sincronización, precio) y luego las leí a mano.

### Qué falló o no encontré
- **Nova en el App Store:** solo hay reseñas con texto en España (4) e Italia (4). En las otras 13 tiendas, ninguna. Nota media en la tienda de España: 4,84 sobre 25 valoraciones.
- **Nova en Google Play:** la ficha carga (más de 1.000 descargas), pero no muestra ninguna sección de valoraciones ni reseñas. WebFetch solo devolvió el menú.
- **Trustpilot:** curl devuelve 403 («Verifying Connection»). WebFetch sí funcionó, pero su extractor limita las citas a unos 125 caracteres. Las citas de Trustpilot son literales según ese extractor; no tengo el HTML bruto.
- **Lunchclub en Trustpilot:** 404. La app de iOS no se actualiza desde 2022 (v2.3.8), aunque sigue recibiendo reseñas.
- **Shapr:** ya no aparece en el App Store de EE. UU. Solo encontré reseñas sin fecha en justuseapp (probablemente de 2019-2022).
- **Boardy:** no tiene app con reseñas (funciona por teléfono y WhatsApp). Su página en G2 no tiene valoraciones. Solo encontré un hilo de foro.
- **Grapevine y Commonwealth:** no encontré ninguna app de networking con ese nombre y reseñas. No se revisaron.
- **Bumble Bizz:** ya no existe como tal. Revisé Bumble BFF, que ahora es una app aparte.
- **UpHabit y Monica:** la búsqueda del App Store no las devuelve. No se revisaron.
- **Happenstance:** solo 3 reseñas, todas de 5 estrellas. Sirven como contraste, no como dolor.
- **G2 y Capterra:** no los consulté. Preferí gastar las peticiones en fuentes con texto completo.
- Unas 65 peticiones en total.

### Cómo leer las citas
- Las reseñas del App Store no tienen URL propia. Doy el enlace de la app, el feed RSS y el número (`id`) de la reseña dentro del feed. Feed: `https://itunes.apple.com/us/rss/customerreviews/id=<ID>/sortBy=mostRecent/json`.
- Sesgo: el feed trae las reseñas más recientes con texto, y quien escribe suele quejarse. En Meetup, 139 de las 150 últimas son de 1-3 estrellas; en Bumble BFF, 137 de 150; en Clockout, 55 de 100. Eso no es la nota media de la app.
- Casi ninguna reseña tiene votos de «útil» (0 o 1). La fuerza sale de cuántas apps y personas repiten lo mismo.

---

## 2. Tabla resumen

| # | Dolor | Quién lo sufre | Fuerza | Dónde se ve | Fechas | ¿Obvio? |
|---|---|---|---|---|---|---|
| N1 | Pago y no conozco a nadie nuevo: la red está viva o muerta según la ciudad | Socio de pago de Nova | Media (pocas reseñas, pero coinciden) | Trustpilot Nova | abr 2025 - ago 2026 | No |
| N2 | Gravity, el 1-a-1 semanal, falla: plantones, reprogramar, disponibilidad | Socio de Nova | Media (la propia Nova lo reconoce) | Trustpilot, App Store IT, página de Nova | 2025 | No |
| N3 | No veo el valor antes de pagar; desconfío de la invitación «exclusiva» | Invitado o candidato a Nova | Media-alta en Trustpilot | Trustpilot Nova (7 reseñas) | jul 2024 - jun 2026 | Casi todo no abordable |
| 1 | El match no se convierte en encuentro: plantones y ghosting | Quien acepta un 1-a-1 o un plan | Alta | Lunchclub, Bumble BFF, Meetup, Clockout, Shapr, Nova | 2021 - nov 2026 | No |
| 2 | Red vacía en tu ciudad: los mismos 3-5 perfiles, o gente a cientos de km | Usuario fuera de las grandes ciudades | Alta | Bumble BFF, Clockout, Meetup, Shapr, Nova | 2025 - nov 2026 | No (en parte, no abordable) |
| 3 | El encuentro es una venta, un reclutamiento o una estafa | Quien busca relación, no cliente | Alta | Lunchclub, Shapr, Meetup, Clockout, Bumble BFF | 2021 - nov 2026 | No |
| 4 | Mantener la relación exige horas de importar, fusionar y limpiar contactos, y luego avisa de quien no importa | Profesional con miles de contactos | Alta (sobre todo 2023-2024) | Clay/Mesh, Covve, Dex | 2022 - ago 2026 | [OBVIO 3] |
| 5 | Me emparejan con gente que no encaja y no puedo influir | Usuario de matchmaking o de intros con IA | Media | Boardy, Lunchclub, Bumble BFF, Brella | 2019 - nov 2026 | [OBVIO 1] [OBVIO 5] |
| 6 | Abrir conversación es una tarea; los chats mueren o se quedan en la superficie | Usuario con muchos matches pendientes | Media (casi todo de una app de amistad) | Bumble BFF | jul - oct 2026 | Cerca de [OBVIO 2] |
| 7 | Cuadrar el 1-a-1 (franjas, calendario, contrapropuesta, compañeros del mismo equipo) | Asistente a congreso; socio de Nova | Media-baja (antigua) | Brella, Nova (App Store IT), Lunchclub | 2018 - jul 2025 | No |
| 8 | No sé quién va a estar, ni si es quien dice ser | Asistente a un evento | Baja | Meetup, Clockout | jul - sep 2026 | No (mezclado con precio) |

---

## 3. Lo que dicen los usuarios de Nova

**Contexto.** Hay muy pocas reseñas. Trustpilot muestra 3,2 sobre 5 con 56 reseñas (13 en los últimos 12 meses). El 21 % son de 1 estrella, el 5 % de 2 y el 70 % de 5. La propia Nova reconoció, en una respuesta de enero de 2025, que algunas reseñas son de miembros de su equipo. En el App Store solo hay 8 reseñas con texto (España e Italia), casi todas de 4-5 estrellas, y las malas hablan de fallos de la app. En Google Play no hay reseñas visibles. La ficha de Google Play habla de «18.000+ pre-vetted members living across 86 countries»; el encargo habla de 25.000.

Lo bueno que dicen, para equilibrar:
- «Great network to connect with the best talent, quality of professionals is exceptional» (App Store España, 5★, 2-may-2026, id 14019777742).
- «I use Nova Connect on a weekly basis. To connect with like minded professionals, engage in threads or find opportunities» (App Store España, 5★, 27-feb-2025, id 12360605075).
- «Great platform - I met lots of really interesting people both in events as in gravity» (Trustpilot, 5★, 20-feb-2026).

### N1. «Pago y no conozco a nadie nuevo»: la red está viva o muerta según la ciudad
- **Quién y cuándo:** socio que ya ha pagado la cuota anual o la vitalicia. Pasa en los primeros meses, cuando busca gente en su ciudad o en los grupos.
- **Evidencia:**
  - Gino (Países Bajos), 1★, 29-abr-2025, «I don't really get their value prop»: «Network is dead, events are usually paid (so becomes the same as meetup or any other app)». También: «very few job posts» y «I'm glad I at least got a discount, otherwise full price would be madness». https://www.trustpilot.com/reviews/680ffdfa0b07f55997c869ce
  - Seyed Mosayeb Alam (Suecia), 2★, 5-sep-2025, «No Focus on Actual User Needs»: «I purchased a lifetime membership (yes, it's my fault)». «Yet users report not meeting anyone new after paying for months.» «Group officials often leave messages unanswered for months.» https://www.trustpilot.com/reviews/68baadf4dc4fcb824c96b985
  - Philip (probablemente Suecia), 2★, 26-ago-2026: «Not responsive and not valuable in term of connections.» «I had good hopes but was utterly disapointed by the functionality of the app and the network as such.» https://www.trustpilot.com/reviews/6a8e8b7adabbab8d0738f31c
- **Lo que responde Nova** (a Gino, 29-abr-2025): la actividad local depende de si la ciudad tiene un líder local activo. Señala Gravity, el mentoring, los grupos y los eventos online, y ofrece una llamada.
- **Frecuencia o coste:** la cuota de 2025 es de 199 € al año, o 499 € de por vida (página de membresía de Nova). Seyed habla de «months» pagando sin conocer a nadie.
- **Salida de hoy:** pedir un descuento, dejar de usarla o escribir a members@novatalent.com.
- **¿Resuelto?** Nova dice que lo resuelve con líderes de ciudad y community managers. No comprobado.
- **Dónde vive:** en la actividad de cada ciudad y grupo, que depende de que haya alguien moviéndolo.

### N2. Gravity, el 1-a-1 semanal, falla: plantones, reprogramar y disponibilidad
- **Quién y cuándo:** socio que recibe su match de Gravity, la semana en que hay que quedar.
- **Evidencia:**
  - La propia Nova, en su página de membresía (precios de 2025): «Gravity is now powered by a more accurate matching engine that learns from your connections' feedback. Furthermore, the new rating system and the seamless re-schedule feature have reduced no-shows significantly.» Es decir, los plantones eran un problema conocido. https://novatalent.notion.site/A-Membership-that-Changes-Lives-34679ac114a14b94922f9a7adbec18ef (leída con la API pública de Notion).
  - Seyed (Trustpilot, 2★, sep-2025) llama a Gravity «key idea» y dice que está roto («is broken»). Cita según el extractor; no he visto la frase completa. Otro resumen del buscador fecha esta reseña en dic-2025; la página dice 5-sep-2025.
  - App Store Italia, 5★, 16-jul-2025, v3.3.2: «Suggerirei solo di inserire un calendario per la disponibilità per i gravity» (id 12897830099). https://apps.apple.com/it/app/nova-connect/id6468640008
- **Frecuencia o coste:** Gravity es semanal o quincenal, según la página de Nova. No hay cifras de plantones.
- **Salida de hoy:** la función de reprogramar y la valoración del match (según Nova).
- **¿Resuelto?** Nova dice que los plantones han bajado «significantly». No comprobado.
- **Dónde vive:** entre el match de Gravity y la llamada: cuadrar la hora y que los dos se presenten.

### N3. No veo el valor antes de pagar y desconfío de la invitación «exclusiva»
- **Quién y cuándo:** profesional invitado a Nova, o candidato a un empleo, en el momento en que descubre que hay cuota.
- **Evidencia (Trustpilot, 1-3★, https://www.trustpilot.com/review/novatalent.com?stars=1&stars=2&stars=3):**
  - Andres Ponce Robles (España), 1★, 19-jun-2026: «I was invited to join Nova as part of an exclusive community of top professionals.» «I learned that participation requires a paid membership.» https://www.trustpilot.com/reviews/6a3501cc540653f3ebba9aef
  - Lil (España), 1★, 7-may-2025: «If you are not a cool professional with money, then you can't.»
  - Dmitriy Kuznietsov (Portugal), 1★, 27-may-2026: «Scheduled the call twice, and both times didn't contact me, citing urgent calls or connection issues.»
  - Pepa Hnatek (España), 1★, 3-dic-2025, «Nova Talent - Pyramid Scheme?»: «the role is commission-based: you earn money by bringing people into Nova who then pay an annual membership fee».
  - Yalo Sabes (Portugal), 1★, 29-jul-2024: «tricking people into joining your site under the guise of a job application is unethical». Nova respondió que fue un fallo de julio de 2024 que invitaba solos a los candidatos, ya corregido.
  - Damian Guevara (Dinamarca), 3★, mar-abr 2025: el correo de invitación le salió marcado como sospechoso. Nova: «technical bug», corregido. https://www.trustpilot.com/reviews/67d15aa3a7d6e167750796b7
  - RH (Dinamarca), 1★, 27-ene-2025: «Are the employees of the company itself allow to write reviews as they are clients?» Nova reconoció que algunas reseñas son de su equipo.
  - C.K. (Suecia), 1★, 18-abr-2026: «Don't give them your data.»
- **Salida de hoy:** rechazar la oferta o pedir descuento.
- **¿Resuelto?** No comprobado.
- **Dónde vive:** en el modelo de negocio y en la captación. Es casi todo no abordable en un hackathon (ver la sección 5). Lo único que queda como dolor de usuario es «no sé qué voy a conseguir antes de pagar».

### N4. La app (no abordable)
Se cuelga al abrir (App Store Italia, 1★, 16-dic-2023, id 10704871728), no está optimizada para iPad (App Store España, 1★, 12-sep-2024, id 11716795805, «sale como en formato iPhone»), pierde la sesión (App Store Italia, 4★, 29-nov-2024, id 12004991636, «si slogga continuamente»). Seyed (sep-2025): «The iOS app is slower than a sloth.» «Swiping to reply causes app crashes.» Las notas de la versión 3.4.0 (23-oct-2026) hablan de notificaciones «more reliable».

---

## 4. Dolores del resto de apps (por fuerza de la evidencia)

### 1. El match no se convierte en encuentro: plantones y ghosting
- **Quién y cuándo:** quien ha aceptado un 1-a-1 o un plan de grupo y ha reservado el tiempo. Pasa el día de la cita, o en el chat justo después del match.
- **Evidencia:**
  - Lunchclub, 1★, 12-oct-2025, «No one meets, all ghosted»: «no one ever showed up or even replied to messages». «Only 1 messaged can't be online because she is busy out of I guess 12 matches.» (id 13259457848) https://apps.apple.com/us/app/id1538817081
  - Lunchclub, 1★, 5-abr-2023 (antigua), 1 voto útil: «the matches never showed up for the "lunch" dates». «it's really annoying to set aside time and then have people not show up». (id 9789948345)
  - Lunchclub, 3★, 12-ene-2023 (antigua): «I am personally not a fan of no show and got to reschedule 4 people.» (id 9498947956)
  - Bumble BFF, 2★, 18-sep-2026: «I've tried talking to 17+ people and they all vanish/stop talking.» (id 14565158438) https://apps.apple.com/us/app/id1478573199
  - Bumble BFF, 1★, 24-ago-2026, «Waste of time»: «The group meetups are horrible.. barely anyone shows up. Chats are bland and no one ever wants to actually hang out.» (id 14468062918)
  - Meetup, 1★, 17-sep-2026: «the people on this app are flaky and never show up even when they say they will.» (id 14561035626) https://apps.apple.com/us/app/id375990038
  - Clockout, 1★, 15-jul-2026: «the app auto-RSVP's people to attend and no one shows up because they don't know that they were signed up.» (id 14308175277) https://apps.apple.com/us/app/id1564725856
  - Shapr (justuseapp, sin fecha, probablemente 2019-2022): «my likelihood of interacting with someone in person is in the single digits.» https://justuseapp.com/en/app/859091569/shapr-business-networking/reviews
  - Nova reconoce plantones en Gravity (ver N2).
- **Frecuencia o coste:** 1 respuesta de unos 12 matches (Lunchclub, 2025). 17 conversaciones que se apagan (BFF, 2026). 4 citas reprogramadas (Lunchclub, 2023).
- **Salida de hoy:** irse a LinkedIn: «Get ready for no shows … Waste of time Just go to LinkedIn and message people» (Lunchclub, 1★, 23-ene-2023, id 9539603851). Multas: Clockout cobra 10 $ por no presentarse. Un usuario de Lunchclub propone un plazo para confirmar y suspender a quien falla.
- **¿Resuelto?** No. La multa de Clockout genera quejas nuevas: «If you click the RSVP for an event it auto YES RSVPs then if you want to change to NO it's a ten dollar fee» (1★, 7-ago-2026, id 14399709242). Un anfitrión no pudo marcar la asistencia, «which may have caused people who attended to be incorrectly charged a $10 no-show fee» (1★, 3-sep-2026, id 14508245966). Nova dice haber reducido los plantones con valoraciones y reprogramación (no comprobado).
- **Dónde vive:** entre el «sí» y la cita: comprometerse no le cuesta nada a quien falla, y sí a quien se presenta.

### 2. Red vacía en tu ciudad: los mismos 3-5 perfiles, o gente a cientos de kilómetros
- **Quién y cuándo:** usuario que abre la app en una ciudad mediana, o en una grande con poca gente de su interés, y no encuentra a nadie nuevo.
- **Evidencia:**
  - Bumble BFF, 1★, 10-nov-2026: «Shows the same 3-5 people every 2 days and those people aren't ones you're interested in.» (id 14775336918)
  - Bumble BFF, 1★, 16-nov-2026: «now it's showing 10 random people literally a state away and I have it set to nearby.» «No one seems to use this anymore.» (id 14800334541)
  - Bumble BFF, 1★, 10-oct-2026: «I'm in a populated city and it only shows 0-3 profiles per day. Most far away.» (id 14650840706)
  - Clockout, 1★, 15-jul-2026: «in Houston, TX there just aren't enough people on here to make it worthwhile.» (id 14308175277)
  - Clockout, 1★, 7-nov-2026: «The clubs are never active and no one is talking/connecting.» (id 14763258865)
  - Meetup, 1★, 17-sep-2026: «There's no way that meetup has over 2000 members. They are mostly past members that aren't removed so it's deceiving.» (id 14559833507)
  - Meetup, 1★, 9-sep-2026: «all it keeps showing me is events thousands of miles away even though it knows where I am.» (id 14531094162)
  - Nova: «Network is dead» (Gino, abr-2025, ver N1).
  - Shapr (sin fecha): «My biggest gripe is the overwhelming lack of people I actually want to connect with.»
- **Salida de hoy:** unirse a grupos («You have to join groups and add people you have a better chance of connecting with», BFF, nov-2026). Irse a otras vías: «There is a free web version or EventBrite or even Google search and Instagram» (Meetup, 1★, 24-jul-2026, id 14345111636).
- **¿Resuelto?** No. Ninguna app revisada lo resuelve fuera de las grandes ciudades.
- **Dónde vive:** en la densidad de la red por ciudad e interés. En parte no lo arregla una app (masa crítica).

### 3. El encuentro es una venta, un reclutamiento o una estafa
- **Quién y cuándo:** quien busca una relación profesional de verdad y se encuentra, en la primera conversación, con un vendedor, un reclutador o un estafador.
- **Evidencia:**
  - Lunchclub, 1★, 22-ene-2022 (antigua): «The users are transactional and only look to sell you stuff or turn you into a client for their business. Even when you set different goals, the algorithm doesn't work.» (id 8270560556)
  - Lunchclub, 1★, 27-nov-2021 (antigua): «Matches don't show up to the meetings or when they do they try to sell me insurance.» (id 8069696992)
  - Shapr (sin fecha): «most of the potential connections are looking to sell you something.» «Makes it seem like most are here just to recruit people and not make a real connection.» «they quickly turn it into a sales pitch».
  - Meetup, 1★, 26-jul-2026: «AI bots have been infiltrating groups and spamming messages about fake job opportunities.» Un bot llegó a quitar al organizador y quedarse con el grupo. (id 14351794012)
  - Meetup, 1★, 7-sep-2026: «Accounts are CONSTANTLY trying to scam people with fake job offers. This has been going on for years now.» (id 14522977600)
  - Meetup, 1★, 5-ago-2026: «As soon as you report them, their account will be deleted, but they will immediately create a new one.» (id 14392749388)
  - Clockout, 1★, 27-sep-2026: «Tons of Bitcoin & crypto scammers.» (id 14601669324)
  - Clockout, 1★, 18-ago-2026: «nothing but a bunch of spam messages from people claiming to be in different industries than me». (id 14443996937)
  - Bumble BFF, 3★, 8-oct-2026: estafadores que se hacen pasar por artistas y vuelven tras cada denuncia (id 14642614062).
- **Frecuencia o coste:** «Every day the groups I'm apart of getting spammed» (Meetup, 2★, 22-jul-2026, id 14335820094).
- **Salida de hoy:** denunciar y bloquear (no funciona: la cuenta reaparece), irse de la app.
- **¿Resuelto?** No. Nova y Clockout presumen de filtrar a la entrada; en Clockout hay quejas de que el filtro es «just a 24hr timer» (1★, 18-sep-2026, id 14563990792). En Nova, no comprobado.
- **Dónde vive:** en la intención del otro, que no se ve antes de quedar: ¿viene a conocerte, a venderte o a reclutarte?

### 4. Mantener la relación exige horas de importar y limpiar contactos, y luego avisa de quien no importa [OBVIO 3]
- **Quién y cuándo:** profesional con cientos o miles de contactos repartidos entre LinkedIn, correo, WhatsApp, iMessage y la agenda. Pasa al montar el CRM personal y cada vez que cambia algo.
- **Evidencia:**
  - Clay/Mesh, 1★, 15-ene-2026: «I have just spent days organizing my contacts, and it doesn't even properly remember who is archived, it hasn't auto enriched anyones information, it lacks the ability to detect fuzzy duplicates. What a waste of my time.» (id 13638550122) https://apps.apple.com/us/app/id1463073824
  - Clay, 1★, 7-feb-2025: «I have too many contacts these days to be able to keep track of all of them or get suggestions about contacting another person that day. Between LinkedIn, emails, meetings, texts...» (id 12281526227)
  - Clay, 1★, 29-jul-2023 (antigua): «I couldn't figure out how to add people one by one and do a sort of personal audit of who I wanted to keep in touch with. Instead, I was inundated with birthdays and reminders of people who I've completely lost touch with or never really knew». (id 10196347203)
  - Clay, 2★, 7-jul-2024: «only SOME of your contacts sync. [...] you end up going to the source of data apps anyway.» (id 11465548998)
  - Clay, 1★, 24-abr-2024: importó más de 3.000 contactos y necesitaba borrar el 90 % (id 11197681105).
  - Covve, 1★, 12-feb-2026: la promesa de sincronizar la agenda del iPhone con LinkedIn «is either not in the app or so buried that I couldn't find it.» (id 13741319878) https://apps.apple.com/us/app/id958935377
  - Dex, 2★, 14-jun-2024: «without two way syncing it just makes a mess in my contacts». (id 11382001851) https://apps.apple.com/us/app/id1472132715
  - Dex, 1★, 4-ago-2026: «I wasted more time setting this up and attempting to delete it than anything else.» (id 14388788786)
- **Frecuencia o coste:** «days» (Clay, 2026), «several hours» (Dex, 2024), 3.000 contactos de los que sobraba el 90 % (Clay, 2024), 8.000 contactos desordenados (Covve, 2023, id 9750144209).
- **Salida de hoy:** fusionar a mano, volver a la app de origen, saltar de Clay a Dex («moving on with Dex», Clay, 1★, may-2024, id 11267578205), una hoja de Excel.
- **¿Resuelto?** No en Clay, Covve ni Dex, según las reseñas.
- **Dónde vive:** en los datos de contacto dispersos y duplicados, y en decidir a quién merece la pena seguir.

### 5. Me emparejan con gente que no encaja y no puedo influir [OBVIO 1] [OBVIO 5]
- **Quién y cuándo:** usuario de matchmaking semanal o de un agente que presenta gente. Pasa al recibir cada propuesta.
- **Evidencia:**
  - Boardy, foro Searchfunder (intermediario de Raleigh, hace «1 year», hacia 2025): «I had one intro that was a fit for what I was looking for. I've had about 5- 7 intro offers for people that were not a fit at all.» https://searchfunder.com/post/been-experimenting-with-boardyai-searchfunder-usecase
  - Lunchclub, Product Hunt (una usuaria, hace «2 years», hacia 2024): «There's no way to influence who you're matched with or from which field they come.» Otra reseña (hace «3 years»): «it failed to offer me meaningful matches.» https://www.producthunt.com/products/lunchclub/reviews
  - Lunchclub, 1★, 12-dic-2022 (antigua): le desactivaron la cuenta porque su IA no encontró matches relevantes, dos días después de rellenar el perfil (id 9389082533).
  - Bumble BFF, 1★, 10-nov-2026: los perfiles que enseña «aren't ones you're interested in» (id 14775336918).
  - Brella (congresos), 1★, 1-oct-2019 (antigua): «Half of all participants are so confused they mistake 'offering' for 'requesting'» (id 4870521845).
- **Frecuencia o coste:** 1 de 6-8 presentaciones útiles (Boardy).
- **Salida de hoy:** rechazar y esperar a la siguiente ronda. En el mismo hilo, otro usuario (con buena experiencia en Boardy) cuenta que se está haciendo su propia herramienta de intros sobre su red.
- **¿Resuelto?** No comprobado. Nova dice que Gravity aprende del feedback (N2).
- **Dónde vive:** en la señal que usa el emparejamiento: el perfil y los intereses declarados no dicen qué busca alguien esta semana.

### 6. Abrir conversación es una tarea; los chats mueren o se quedan en la superficie (cerca de [OBVIO 2])
- **Quién y cuándo:** usuario con muchos matches o «saludos» pendientes, al abrir la app.
- **Evidencia** (casi toda de Bumble BFF, una app de amistad, no profesional):
  - Bumble BFF, 2★, 1-oct-2026: «I have 20 people with these hand waves, and I don't even want to respond or start a convo. [...] Now it just feels like a chore». (id 14614723655)
  - Bumble BFF, 1★, 24-ago-2026: «Chats are bland and no one ever wants to actually hang out.» (id 14468062918)
  - Bumble BFF, 3★, 29-jul-2026: «most of the people I have met are superficial [...] nothing that goes beyond the surface level». (id 14363575821)
  - Bumble BFF, 1★, 7-ago-2026: «I always get matches or people saying Hi 👋🏼 but NEVER get replies to my messages». (id 14400590999)
- **Frecuencia o coste:** 20 saludos sin contestar; 17 conversaciones apagadas (dolor 1).
- **Salida de hoy:** no contestar, borrar la app.
- **¿Resuelto?** No comprobado.
- **Dónde vive:** en el primer mensaje: abrir con muchos a la vez cansa, y la charla no pasa del «hola».

### 7. Cuadrar el 1-a-1: franjas, calendario, contrapropuesta y compañeros del mismo equipo
- **Quién y cuándo:** asistente a un congreso que reserva reuniones, o socio de Nova con su Gravity semanal.
- **Evidencia** (casi toda antigua):
  - Brella, 2★, 20-may-2022: «I wish there was an ability to "link" with people to track who your colleagues have networked with. We are keeping an Excel sheet [...] to avoid multiple people from the same company reaching out to us or to combine meetings. Also wish I could take notes in the app.» (id 8690636515) https://apps.apple.com/us/app/id1178449878
  - Brella, 2★, 9-ago-2018: «there's no way to counter with an alternative time. The only way is to cancel. Has caused more headaches than reaching out to people directly.» (id 3040980725)
  - Brella, 1★, 1-oct-2019 (TechCrunch Disrupt): las búsquedas se reinician «so now you get to browse 400 attendees from the start again» (id 4870521845).
  - Nova, App Store Italia, 5★, 16-jul-2025: pide «un calendario per la disponibilità per i gravity» (id 12897830099).
  - Lunchclub, Product Hunt (hace «4 years»): las franjas horarias van ligadas a la ubicación y limitan.
- **Salida de hoy:** una hoja de Excel compartida, escribir directamente a la persona, invitar por Zoom.
- **¿Resuelto?** No comprobado en las versiones actuales.
- **Dónde vive:** en la logística del 1-a-1, fuera de la conversación: cuándo, dónde y quién del equipo va.

### 8. No sé quién va a estar, ni si es quien dice ser
- **Quién y cuándo:** asistente que decide si ir a un evento o a un grupo.
- **Evidencia:**
  - Meetup, 1★, 26-jul-2026 (organizador durante 8 años): «I can't even see other attendees now unless I get Meetup+ and pay just to use it?» (id 14352170032)
  - Meetup, 1★, 21-sep-2026: sufrió acoso en un evento virtual. «They do not allow you to view the guest list unless you pay a subscription.» (id 14577578227)
  - Meetup, 1★, 17-sep-2026: los miembros que se anuncian son, en gran parte, antiguos (id 14559833507).
  - Clockout, 1★, 18-sep-2026: «Fake approval process (it's just a 24hr timer).» (id 14563990792)
- **Salida de hoy:** pagar la suscripción o ir a ciegas.
- **¿Resuelto?** No comprobado.
- **Dónde vive:** antes del evento: la lista de asistentes y su verificación están ocultas o no existen. Ojo: en Meetup se mezcla con el precio.

### Contraste: lo que sí funciona, según las reseñas
Happenstance (3 reseñas de 5★, ago-2026) gusta por encontrar a alguien dentro de tu red extendida: a una persona de la que solo sabías el nombre y un amigo común, o a un amigo de un amigo en tu nueva ciudad. Es el terreno de [OBVIO 4] y [OBVIO 6]. https://apps.apple.com/us/app/id6776004018

---

## 5. No abordables

- **Fallos de las apps:** bucles de inicio de sesión (Lunchclub 2021-2025, Bumble BFF y Fishbowl en 2026), cuelgues (Nova 2023, Mesh nov-2026), Nova sin versión para iPad (2024) y con sesiones que se cierran solas (2024).
- **Precio y cobros:** pruebas gratis que se cobran enteras o no se pueden cancelar (Meetup y Clockout, muchas reseñas de jul-nov 2026). Mesh pide tarjeta para la versión gratis (abr-2026). Meetup ha subido el precio «roughly 500%» en 17 años (3★, ago-2026). La cuota de Nova (199 € al año).
- **Soporte que no contesta:** Bumble BFF, Fishbowl, Lunchclub, Covve, Meetup (un bot de IA que repite lo mismo).
- **Modelo de crecimiento y de negocio:** Clockout obliga a invitar a 3-4 contactos y a subir la agenda («giving MLM», oct-2026). En Nova: captación por comisión (según una reseña de dic-2025), invitaciones «exclusivas» que llevan a una cuota y reseñas escritas por su equipo (reconocido por Nova).
- **Privacidad por defecto:** Meetup activa por defecto la venta de datos personales (sep-2026). en Clay, una usuaria encontró el perfil de una amiga con datos de LinkedIn que solo veían sus contactos directos (dic-2024).
- **Moderación y cambios de diseño:** Fishbowl (baneos automáticos, anonimato perdido). Bumble BFF (la comunidad rechaza la app nueva separada de Bumble).
- **Masa crítica por ciudad** (dolor 2): una app sola no crea usuarios donde no los hay.
- **Apps abandonadas:** Lunchclub (sin actualizar desde 2022) y Shapr (fuera del App Store de EE. UU.).

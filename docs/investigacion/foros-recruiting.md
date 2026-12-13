# Foros de recruiting y talento: dolores reales

Investigación para «Claude Community × Nova Hackathon: Reinventing Networking» (Madrid, 11-13 dic 2026).
Fecha: 24-nov-2026. Fuente asignada: comunidades de recruiting y talento, y «el problema que crea la moda» de la IA.

Aquí hay dolores, no ideas. Cada dolor dice quién lo sufre, cuándo, con qué evidencia y dónde vive. La solución la piensa el equipo.

---

## 1. Método

**Qué busqué**
- Hacker News, vía la API de Algolia: comentarios e hilos desde ene-2025 con «AI generated applications», «fake job applicants», «recruiter spam», «AI SDR», «cold email reply rate», «LinkedIn fake profiles», «referral», «hiring manager directly», «vouch», «AI expert» y «deepfake interview». Leí enteros 4 hilos.
- Reddit, vía el archivo Arctic Shift: r/recruiting, r/recruitinghell, r/startups, r/sales y r/jobs, con búsqueda por título en ventanas de 3 meses (ago-nov 2026). Leí entero el hilo más votado del mes en r/recruitinghell.
- Blind (teamblind.com): 2 hilos sobre peticiones de referencia.
- Comunidad oficial de LinkedIn para reclutadores: 2 hilos sobre InMail.
- Prensa e informes del sector: SHRM, HR Dive (Gartner), Greenhouse, TestGorilla, Fortune y Bloomberg.

**Qué falló**
- Reddit fue lo más difícil. Arctic Shift devolvió casi siempre 429 («Too many requests») o 422 («Timeout»). Seguramente otros agentes lo usaban a la vez. Saqué pocas consultas, con reintentos espaciados.
- old.reddit.com devuelve una página de bloqueo, no JSON. WebSearch y WebFetch no pueden acceder a reddit.com. PullPush también devuelve 429.
- Gartner y BetaNews devuelven 403. Cito a Gartner a través de HR Dive.
- No busqué GitHub issues de herramientas de sourcing: no cabía en el límite de peticiones.
- En total, unas 55 peticiones útiles (sin contar los reintentos contra Arctic Shift).

**Cómo leer la evidencia**
- Los comentarios de HN y Reddit son anécdotas. Valen por repetirse, no por sí solos.
- Las encuestas de Greenhouse, TestGorilla y LinkedIn son de empresas que venden herramientas de selección. Tienen interés en el relato. Lo marco donde aparece.
- Las fechas son de 2025 y 2026. Lo anterior a junio de 2025 va marcado como [2025-ANTIGUO].

---

## 2. Tabla resumen

| # | Dolor | Quién lo sufre | Fuerza | Mejor evidencia | ¿Obvio? |
|---|---|---|---|---|---|
| 1 | Las candidaturas generadas con IA ahogan la señal y los equipos se refugian en su red | Reclutadores, hiring managers, fundadores | Muy alta | [HN, Greenhouse «doom loop»](https://news.ycombinator.com/item?id=42857417) | No |
| 2 | La referencia es el único canal fiable, y por eso se ha degradado | Candidatos sin red; empleados acosados; reclutadores | Alta | [Bloomberg vía The Star](https://www.thestar.com.my/tech/tech-news/2025/01/13/how-employee-referrals-for-tech-jobs-became-a-side-hustle) | Roza el 6 |
| 3 | El mensaje en frío ya no funciona: nadie contesta lo escrito por IA | Reclutadores, SDR, fundadores | Alta | [HN 50189686](https://news.ycombinator.com/item?id=50189686) | Roza el 3 |
| 4 | ¿Es real esta persona? Perfiles y candidatos falsos | Reclutadores en remoto | Alta | [Ask HN 45270331](https://news.ycombinator.com/item?id=45270331) | No |
| 5 | Agentes que hablan en tu nombre sin control | Candidatos, profesionales | Alta (un caso, mucho eco) | [r/recruitinghell 1xyr6ml](https://www.reddit.com/r/recruitinghell/comments/1xyr6ml/) | Es el fallo del 5 |
| 6 | Declararte disponible te convierte en blanco de spam | Quien busca trabajo | Media-alta | [HN 48370330](https://news.ycombinator.com/item?id=48370330) | No |
| 7 | Todos pescan los mismos peces; el bueno sin marca es invisible | Sourcers; perfiles sin pedigrí | Media-alta | [HN 48635584](https://news.ycombinator.com/item?id=48635584) | Roza el 4 |
| 8 | Inflación de señales: todos son «AI expert» y todas las candidaturas se parecen | Quien evalúa a otros | Media | [Fortune, CEO de LinkedIn](https://fortune.com/2026/09/30/linkedin-ceo-dan-shapero-says-job-seekers-sending-out-30-more-applications-pre-pandemic-harder-know-who-can-do-job/) | No |
| 9 | Quien recibe no distingue el interés humano del envío masivo | Profesionales muy contactados | Media | [HN 44933228](https://news.ycombinator.com/item?id=44933228) | No |
| 10 | La red que tienes no sirve cuando la necesitas | Profesionales que cambian de rol, ciudad o país | Media | [HN 45074739](https://news.ycombinator.com/item?id=45074739) | Roza el 3 y el 6 |
| 11 | No hay un humano al otro lado: entrevistadores IA y procesos caja negra | Candidatos | Media (alto eco, poco abordable) | [HN 44783155](https://news.ycombinator.com/item?id=44783155) | No |

---

## 3. Dolores, de más a menos evidencia

### Dolor 1. Las candidaturas generadas con IA ahogan la señal y los equipos se refugian en su red

**Quién y cuándo.** Reclutadores, hiring managers y fundadores de startups. Pasa al publicar una oferta: en horas llegan cientos de candidaturas que se parecen. El que contrata deja de mirar la bolsa abierta y vuelve a «gente que conozco».

**Evidencia**
- [2025-ANTIGUO] Fundador de una startup de YC, ene-2025: «Out of 172 daily applicants, we got 22 that looked reasonably like a person, and 150 that were primarily AI generated messages.» [HN 42857417](https://news.ycombinator.com/item?id=42857417), en «Ask HN: Are YC startups actually hiring?» (108 puntos, 136 comentarios).
- Hiring manager, 7-ene-2026: «It'd take me 3-6 months to give phone screens to every resume that comes in the door for any one engineering role [...] Half of resumes are bot-spam in obvious ways». [HN 46530218](https://news.ycombinator.com/item?id=46530218).
- 31-ago-2026: «filtering through job applications being functionally impossible with huge floods of perfect ai generated resumes etc leading people to fall back to hiring through their network instead of applicants from open listings». [HN 49504825](https://news.ycombinator.com/item?id=49504825).
- 1-dic-2025: «I'm already leaning on the personal networks because of that». [HN 46110972](https://news.ycombinator.com/item?id=46110972).
- Hiring manager, 30-ago-2025: «I hate, hate, hate the spray and pray applicants. [...] I'm probably rejecting actually good candidates now». [HN 45076078](https://news.ycombinator.com/item?id=45076078), en un hilo de 135 puntos y 180 comentarios.
- Dan Shapero, CEO de LinkedIn, 30-sep-2026: «It's gotten harder and harder for employers to know who can actually do the job anymore» y «there is a sea of applicants coming in our direction that look pretty similar». [Fortune](https://fortune.com/2026/09/30/linkedin-ceo-dan-shapero-says-job-seekers-sending-out-30-more-applications-pre-pandemic-harder-know-who-can-do-job/).
- Greenhouse, informe de nov-2025 (4.136 encuestados en EE. UU., Reino Unido, Irlanda y Alemania). Su CEO lo llama «AI doom loop»: el candidato usa IA para enviar más, la empresa usa IA para filtrar más. Solo el 8 % de los candidatos cree que el filtrado con IA es más justo. El 41 % de los candidatos de EE. UU. admite usar «prompt injections» en el CV. [Nota de prensa de Greenhouse](https://www.greenhouse.com/newsroom/an-ai-trust-crisis-70-of-hiring-managers-trust-ai-to-make-faster-and-better-hiring-decisions-only-8-of-job-seekers-call-it-fair). Proveedor con interés.
- SHRM, 12-oct-2026, artículo de opinión: «We are drowning in volume.» [SHRM](https://www.shrm.org/topics-tools/news/ai-race-why-more-hr-tech-may-actually-break-hiring-funnel).

**Frecuencia o coste.** 150 de 172 candidaturas diarias (anécdota). De 3 a 6 meses para hacer una llamada a cada CV de un puesto (anécdota). Según Fortune, citando datos de Simplify: 45 candidaturas al mes por persona en may-2025, frente a 22 en 2024. El CEO de LinkedIn habla de un 30 % más de candidaturas que antes de la pandemia.

**Qué hace hoy la gente**
- Contratar por referencia: «Hire by mouth. Ask for references from good employees. And only interview people who have reference.» [HN 45280329](https://news.ycombinator.com/item?id=45280329).
- Poner fricción: prueba de 30 minutos antes de aplicar, CV por correo postal, entrevista presencial, «ven a recoger el portátil». Todo en [Ask HN 45270331](https://news.ycombinator.com/item?id=45270331).
- Pagar a un headhunter para saltarse el spam: «the additional value they provide in bypassing the torrent of spam». [HN 49300099](https://news.ycombinator.com/item?id=49300099), ago-2026.

**¿Ya está resuelto?** No. Los ATS con IA (Greenhouse, LinkedIn Hiring Assistant) filtran más rápido, pero alimentan la carrera de armas: el candidato responde con más IA y con inyecciones de prompt. LinkedIn dice que su Hiring Assistant reduce un 62 % los perfiles revisados; es una cifra del propio LinkedIn, no comprobada.

**Dónde vive.** En el primer contacto entre un desconocido y una empresa: enviar cuesta cero, así que nada de lo enviado prueba interés ni capacidad.

---

### Dolor 2. La referencia es el único canal fiable, y por eso se ha degradado

**Quién y cuándo.** Tres personas a la vez:
- El candidato sin red, cuando ve que la candidatura abierta no sirve.
- El empleado de una empresa deseada, que recibe peticiones de desconocidos y de excompañeros que no le hablaban.
- El reclutador, que recibe referencias que ya no garantizan nada.

**Evidencia**
- 25-may-2026: «The only reliable and high quality signal is a positive referral, but those are gated by your personal network, which may not be well developed.» [HN 48270793](https://news.ycombinator.com/item?id=48270793).
- Hiring manager, 13-jun-2025, sobre una herramienta de IA para escribir directamente a quien decide: «my inbox is already drowning [...] The more tools like yours will be built, the more you'll have to know someone who knows me to even get a chat with me [...] That'll create a tech world even more hostile to people without "the right connections"». [HN 44270755](https://news.ycombinator.com/item?id=44270755).
- [2025-ANTIGUO] Bloomberg, ene-2025: un empleado recomendó «more than a thousand job candidates» en 18 meses y ganó unos 30.000 USD en primas; «nearly every person he endorsed was a complete stranger». Hay mercados de referencias: Refer Me (12 USD/mes), Refermarket (de 3 a 50 USD por petición) y ReferralHub (una referencia de Microsoft vendida más de 200 veces a 25 USD). En otra empresa, los reclutadores «simply began ignoring the referrals» de un empleado que enviaba cientos por trimestre. Datos de Greenhouse: el candidato externo tiene una probabilidad de 1 entre 200 de ser contratado; el referido, de 1 entre 25. [The Star (Bloomberg)](https://www.thestar.com.my/tech/tech-news/2025/01/13/how-employee-referrals-for-tech-jobs-became-a-side-hustle).
- [2025-ANTIGUO] 7-may-2025: «The modern practice of referring strangers who hit you up on LinkedIn has turned referrals into a meaningless signal.» [HN 43921199](https://news.ycombinator.com/item?id=43921199).
- 20-ene-2026: «This amount of times I get asked for blind referrals is insane.» [HN 46689642](https://news.ycombinator.com/item?id=46689642).
- Blind, 9-jul-2025 (empleado de Netflix, 10 comentarios): «Ever since I joined Netflix, my connections have been bombing me with referral requests. However most of the request are from ex-coworkers who I haven't work with». Otro responde: «as soon as I changed to a better company [...] some jerks from my previous companies "started reaching out"». [Blind](https://www.teamblind.com/post/bombarded-with-linkedin-message-for-referral-q14lr6rq).
- Blind, 5-abr-2026: «a big spike in connection requests and DMs on LinkedIn mostly people asking for referrals [...] it's getting a bit overwhelming». [Blind](https://www.teamblind.com/post/how-do-i-politely-stop-random-people-asking-me-for-referrals-on-linkedin-uvd6h7c0).
- [2025-ANTIGUO] Fundador, ene-2025: «The reality is that the vast majority of startup hires are referrals. [...] never do a cold application. Find ways to hustle to get a warm intro.» [HN 42857252](https://news.ycombinator.com/item?id=42857252).

**Frecuencia o coste.** De 1 entre 200 a 1 entre 25: la referencia multiplica por 8 la probabilidad (dato de Greenhouse, proveedor). Hay gente que paga por referencias.

**Qué hace hoy la gente**
- El empleado responde con un mensaje fijo: «you only refer people who you have worked with before and can vouch for» (Blind, 2026), o ignora y bloquea.
- El candidato compra referencias o escribe en masa a empleados.
- El reclutador ignora las referencias de quien refiere demasiado.

**¿Ya está resuelto?** No. Los mercados de referencias (Refer Me, Refermarket) empeoran la señal. LinkedIn tiene el botón «pedir una referencia», que es justo lo que satura. No he comprobado si alguna herramienta mide la calidad del aval.

**Dónde vive.** En el acto de avalar: la referencia decía «conozco su trabajo» y ahora se da a desconocidos. Nadie distingue un aval de verdad de un favor o de una prima. [Roza el OBVIO 6: el dolor no es encontrar el camino a la presentación, sino que el aval ha perdido valor.]

---

### Dolor 3. El mensaje en frío ya no funciona: nadie contesta lo escrito por IA

**Quién y cuándo.** Reclutadores y sourcers que escriben a candidatos pasivos. SDR y fundadores que prospectan. Pasa al lanzar una secuencia: la tasa de respuesta se hunde y la plataforma castiga.

**Evidencia**
- Excomercial de SaaS, 22-oct-2026: «I would write super short, warm, personalized emails by hand [...] My response rate hovered between 0.5 and 1.5%. My coworkers would copy and paste Claude-written emails into Gmail, and their response rate was 0.005%-0.05%.» [HN 50189686](https://news.ycombinator.com/item?id=50189686).
- 12-may-2026: «When everyone has an AI SDR, no one answers their email. The only thing AI can't automate is the proof of work: the real relationships and the reputation». [HN 48112629](https://news.ycombinator.com/item?id=48112629).
- Alguien que contrata y busca candidatos, 23-sep-2026: «I'd never use LLM-written text to do so. You have to appear like a real human. The candidates in demand get recruiter spam all week long. If you go LLM slop canon on their inbox they're not going to respond. Cold outreach has a low response rate.» [HN 49820115](https://news.ycombinator.com/item?id=49820115), en un hilo de 302 puntos y 364 comentarios.
- «InMail jail» en la comunidad oficial de LinkedIn, 18-jul-2025: un reclutador recibe el aviso «Your InMail response rate of 11.6% has fallen below the 13% threshold» y se queda dos semanas sin poder enviar InMails masivos. 7 respuestas y 650 visitas. [LinkedIn Community](https://tcommunity.linkedin.com/jumpstart-your-success-with-linkedin-recruiter-153/don-t-go-to-inmail-jail-the-weather-s-too-nice-1812).
- Comunidad de LinkedIn, 25-mar-2026 (14 respuestas, 1.273 visitas): «if you send the output as-is, people can feel it». Un usuario: «my experience using "AI Support" was not positive when we ran A/B testing». [LinkedIn Community](https://scommunity.linkedin.com/learn-explore-apply-68/stop-treating-linkedin-inmail-like-a-shortcut-8705).
- SHRM, 12-oct-2026: «We have turned passive candidate sourcing into an industrial dragnet» y «candidates are bombarded with artificially personalized spam». [SHRM](https://www.shrm.org/topics-tools/news/ai-race-why-more-hr-tech-may-actually-break-hiring-funnel).
- TestGorilla, informe 2026 (1.428 profesionales en EE. UU. y 483 en Reino Unido): el 33 % en EE. UU. y el 40 % en Reino Unido reciben respuesta de menos de una cuarta parte de los candidatos a los que escriben. [TestGorilla](https://www.testgorilla.com/reports/recruiting-ai-era/). Proveedor de pruebas de selección.

**Frecuencia o coste.** Escrito a mano, del 0,5 al 1,5 % de respuesta; con IA, del 0,005 al 0,05 % (una sola persona, sin método). LinkedIn exige un 13 % de respuesta (aviso citado en su comunidad). Que se aplique a quien envía 100 InMails o más en 14 días lo dice una fuente secundaria que no he comprobado.

**Qué hace hoy la gente**
- Escribir menos y a mano.
- Filtrar a quien estuvo activo en los últimos 90 días.
- Cambiar de canal (WhatsApp, eventos).
- «You don't need 2500 leads, you need 50 warm ones» (comunidad de LinkedIn, mar-2026).

**¿Ya está resuelto?** No. Los «AI SDR» (11x y otros) agravan el problema: un comentario de HN (oct-2025) dice que «the product doesn't really work» ([HN 45634464](https://news.ycombinator.com/item?id=45634464)). LinkedIn dice que su Hiring Assistant mejora un 69 % la aceptación de InMails: cifra propia, no comprobada.

**Dónde vive.** En el primer mensaje entre desconocidos. Escribir uno «personalizado» ya no cuesta nada, así que ya no prueba nada, y el que recibe lo descarta todo. [Roza el OBVIO 3 si se piensa como «mensajes de seguimiento escritos por IA»: la evidencia dice que eso empeora el dolor.]

---

### Dolor 4. ¿Es real esta persona? Perfiles y candidatos falsos

**Quién y cuándo.** Reclutadores y hiring managers de puestos en remoto. Pasa al revisar perfiles, en la primera llamada y en la entrevista por vídeo.

**Evidencia**
- «Ask HN: How to deal with fake job applicants?», 17-sep-2025 (17 puntos, 28 comentarios): «inundated with AI-generated applicants. 404 LinkedIn profiles, near-copies of known real applicants, no-show interviews, artificial voices, the whole gamut. But often the fake resumes are difficult to tell apart from real ones.» [HN 45270331](https://news.ycombinator.com/item?id=45270331).
- 17-sep-2025: «There are now AI CVs mimicking real people, so the CVs point to real Linkedin profiles, Github profiles.» [HN 45270520](https://news.ycombinator.com/item?id=45270520).
- r/recruiting tiene 12 hilos con «fake» en el título entre el 24-ago y el 24-nov de 2026; varios los retiró la moderación. Por ejemplo, «Fake Resumes?» (28-oct-2026, 32 comentarios): candidatos con el mismo formato de CV y correos de dominios raros ([r/recruiting 1xhw5bi](https://www.reddit.com/r/recruiting/comments/1xhw5bi/)). Otro: «As a recruiter how do you determine if a candidate profile is fake?» (19-sep-2026, 8 comentarios): «they look phishy from judgement but not really sure if there is a way to prove it» ([r/recruiting 1wkse4o](https://www.reddit.com/r/recruiting/comments/1wkse4o/)).
- El caso KnowBe4, recordado en r/recruiting el 30-oct-2026: cuatro entrevistas por vídeo, comprobación de antecedentes y referencias, «all came back clean because the identity was real, just stolen». [r/recruiting 1xjgp3p](https://www.reddit.com/r/recruiting/comments/1xjgp3p/).
- Gartner, 31-jul-2025, vía HR Dive: en 2028, 1 de cada 4 perfiles de candidato en el mundo será falso. El 6 % de unos 3.000 candidatos admite fraude en la entrevista. Solo la mitad cree que las ofertas a las que se presenta son reales. [HR Dive](https://www.hrdive.com/news/fake-job-candidates-ai/757126/).
- Greenhouse, nov-2025: el 65 % de los hiring managers de EE. UU. ha pillado a candidatos usando IA para engañar (guiones generados, prompts escondidos en el CV). [Greenhouse](https://www.greenhouse.com/newsroom/an-ai-trust-crisis-70-of-hiring-managers-trust-ai-to-make-faster-and-better-hiring-decisions-only-8-of-job-seekers-call-it-fair).
- Del otro lado, perfiles falsos de reclutadores. 15-jun-2026: «We've had fake recruiters that claim to work for us [...] No number of reports could get them taken down. I finally got it solved by buying drinks for a buddy of mine that works for LinkedIn». [HN 48547331](https://news.ycombinator.com/item?id=48547331). Lo mismo, 4-nov-2026: [HN 50368822](https://news.ycombinator.com/item?id=50368822).

**Frecuencia o coste.** El 6 % admite fraude (Gartner). El coste es de seguridad, no solo una mala contratación: «Candidate fraud creates cybersecurity risks that can be far more serious than making a bad hire» (Gartner, vía HR Dive).

**Qué hace hoy la gente**
- Comprobar contactos en común: «it helps me to cross-check a bit some people if they have a contact that you both know and you trust. More than once I encountered people with 100% fake profile and fake work history.» [HN 44930610](https://news.ycombinator.com/item?id=44930610), ago-2025.
- Entrevista presencial o recogida del portátil en persona. Según Gartner, el 62 % de los candidatos prefiere ofertas con entrevista presencial.
- La insignia de verificación de LinkedIn como una señal más: «the verified profile is one signal they look for» ([HN 47102988](https://news.ycombinator.com/item?id=47102988), feb-2026).

**¿Ya está resuelto?** En parte. Hay verificación de identidad (Persona, la verificación de LinkedIn), pero el caso KnowBe4 muestra que una identidad real robada la supera. No he comprobado las herramientas de detección de deepfakes.

**Dónde vive.** En las afirmaciones sobre una persona («trabajé en X», «sé hacer Y») que nadie que la conozca puede confirmar. Hoy se contrasta a mano, mirando contactos en común.

---

### Dolor 5. Agentes que hablan en tu nombre sin control

**Quién y cuándo.** Candidatos y profesionales que conectan su LinkedIn a una herramienta («conecta tu cuenta para...»). Pasa semanas después, cuando descubren mensajes enviados desde su cuenta.

**Evidencia**
- r/recruitinghell, 17-nov-2026 (598 votos, 97 comentarios). Un candidato hace una prueba de 30 horas sin cobrar en una startup de YC de recruiting. Conectar su LinkedIn era requisito. Tres semanas después: «they have been using my LinkedIn to send connection requests and messages from my account without my knowledge. The messages introduced me as someone who worked at their startup [...] 50+ messages were already sent». [r/recruitinghell 1xyr6ml](https://www.reddit.com/r/recruitinghell/comments/1xyr6ml/).
- El mismo caso en HN, 18-nov-2026: 521 puntos y 127 comentarios. [HN 50542135](https://news.ycombinator.com/item?id=50542135).
- Ironía señalada en el hilo (comentario con 44 votos): la empresa, Standout según los comentarios, dice en su ficha de YC: «Founders/Recruiting send 100s of AI-generated messages to hire the same talent - this is spam».
- Un comentario explica el fallo técnico: los permisos OAuth de LinkedIn «tend to be extremely coarse» ([HN 50543683](https://news.ycombinator.com/item?id=50543683)).
- Spam a quien busca trabajo firmado por un agente con nombre propio («Alya»), jun-2026: «Beyond the usual rudeness of spam, that's a little creepy.» [HN 48370502](https://news.ycombinator.com/item?id=48370502).

**Frecuencia o coste.** Un caso documentado, con mucho eco: más de 1.100 votos sumando las dos webs en una semana. No hay cifras de frecuencia.

**Qué hace hoy la gente.** Cambiar la contraseña, denunciar a LinkedIn, «name and shame». No hay forma de ver qué ha enviado una app en tu nombre.

**¿Ya está resuelto?** No. LinkedIn prohíbe la automatización, pero no da a la persona un registro de lo que se envía desde su cuenta. No lo he comprobado a fondo.

**Dónde vive.** En la identidad delegada: quién habla en mi nombre, con qué permiso y quién se entera. [Es el modo de fallo del OBVIO 5, «agente que hace networking por ti». Prueba que el miedo a ese agente es real y reciente.]

---

### Dolor 6. Declararte disponible te convierte en blanco de spam

**Quién y cuándo.** Quien busca trabajo y lo dice en público (el hilo «Who wants to be hired?» de HN, la insignia «Open to work» de LinkedIn). Pasa horas después de publicarlo.

**Evidencia**
- «Please don't spam people looking for employment. It's just cruel», 2-jun-2026 (969 puntos, 236 comentarios). Un inmigrante en paro desde hace 6 meses publica en «Who wants to be hired?» y recibe un correo automático que le vende servicios: «every e-mail in my inbox, especially one starting with something related to my job search, is a glimmer of hope. Just to be crushed by what comes next.» [HN 48370330](https://news.ycombinator.com/item?id=48370330).
- En el mismo hilo: «This has been happening for the last 4-5 months. If you post on a WWTBH thread.» [HN 48370528](https://news.ycombinator.com/item?id=48370528).
- 22-feb-2026: «people with the "open to work" badge tend to accept connection requests from total strangers». Lo cuenta alguien que mantiene un perfil falso desde hace 10 años. [HN 47109976](https://news.ycombinator.com/item?id=47109976).
- Gartner, vía HR Dive (ago-2025): solo la mitad de los candidatos cree que las ofertas a las que se presenta son reales. [HR Dive](https://www.hrdive.com/news/fake-job-candidates-ai/757126/).

**Frecuencia o coste.** No hay cifras. El coste es emocional: cada falsa esperanza «compounds».

**Qué hace hoy la gente.** No publicar que busca. Pedir sus datos por el RGPD a quien le escribe ([HN 48371700](https://news.ycombinator.com/item?id=48371700)). Trucos para detectar envíos masivos (ver el dolor 9).

**¿Ya está resuelto?** No. La insignia «Open to work» es pública o solo para reclutadores, pero no filtra quién puede escribirte. No lo he comprobado a fondo.

**Dónde vive.** En la señal de disponibilidad: hoy es pública, se puede extraer en masa y no lleva protección.

---

### Dolor 7. Todos pescan los mismos peces; el bueno sin marca es invisible

**Quién y cuándo.** Los sourcers, cuando buscan con las mismas herramientas y los mismos filtros. Los perfiles con marca (FAANG, MIT) reciben de todo. Los buenos sin pedigrí no aparecen.

**Evidencia**
- 22-jun-2026: «The only way to do this is with brand-name qualifications, like "MIT graduate", not things that are actually impressive. [...] skilled younger developers need to become a marketing professional just to get an interview. [...] "spamming the same brand-name fish all the other recruiters are spamming" is their only strategy.» [HN 48635584](https://news.ycombinator.com/item?id=48635584).
- 23-sep-2026: «The candidates in demand get recruiter spam all week long.» [HN 49820115](https://news.ycombinator.com/item?id=49820115).
- La ficha de YC de una startup de recruiting, citada en Reddit (nov-2026): «Founders/Recruiting send 100s of AI-generated messages to hire the same talent - this is spam». [r/recruitinghell 1xyr6ml](https://www.reddit.com/r/recruitinghell/comments/1xyr6ml/).
- TestGorilla 2026: el 69 % de los reclutadores revisa 26 perfiles o más para encontrar uno al que merezca la pena escribir. [TestGorilla](https://www.testgorilla.com/reports/recruiting-ai-era/).
- r/ExperiencedDevs, 13-ene-2026: «the bad ones just keyword match. they see "python" on my resume and send me every python role they have». Lo encontró otro agente de esta investigación ([r/ExperiencedDevs 1qbnsil](https://www.reddit.com/r/ExperiencedDevs/comments/1qbnsil/)).

**Frecuencia o coste.** 26 perfiles o más por contacto útil (TestGorilla, proveedor).

**Qué hace hoy la gente.** El candidato sin marca se hace «marketing professional»: escribe, publica y busca presentaciones. El reclutador filtra por marca.

**¿Ya está resuelto?** No he comprobado Juicebox, hireEZ ni SeekOut: la búsqueda en HN no dio ninguna queja con nombre. Todos se alimentan de datos públicos parecidos, lo que explica que encuentren a los mismos (inferencia, no comprobada).

**Dónde vive.** En lo que se puede buscar: el sourcing ordena por señales visibles (título, empresa, universidad), no por lo que alguien ha hecho de verdad. [Roza el OBVIO 4: un buscador en lenguaje natural sobre la misma base encontraría a los mismos peces.]

---

### Dolor 8. Inflación de señales: todos son «AI expert» y todas las candidaturas se parecen

**Quién y cuándo.** Quien tiene que evaluar a otro: reclutador, fundador o posible socio. Pasa al leer perfiles y CV.

**Evidencia**
- 15-abr-2026: «It's especially bad on LinkedIn. Everyone is now an "AI expert", posting generated slop and updating their profiles with AI enhanced head shots.» [HN 47783246](https://news.ycombinator.com/item?id=47783246).
- «AI content is everywhere on social media, especially LinkedIn», 9-jul-2026 (247 puntos, 218 comentarios). Un comentario: «everyone who posts seems to be an AI expert pontificating about all-things- AI [...] a mud pit of people stepping on each other to get noticed.» [HN 48850011](https://news.ycombinator.com/item?id=48850011).
- CEO de LinkedIn (sep-2026): «a sea of applicants [...] that look pretty similar», y los candidatos usan IA «to put their best foot forward, based on what they think you want». [Fortune](https://fortune.com/2026/09/30/linkedin-ceo-dan-shapero-says-job-seekers-sending-out-30-more-applications-pre-pandemic-harder-know-who-can-do-job/).
- TestGorilla 2026: el 73 % de los reclutadores de EE. UU. cree que la mitad o más de los perfiles y CV que ve están escritos por IA. [TestGorilla](https://www.testgorilla.com/reports/recruiting-ai-era/).
- Gartner (2025): 4 de cada 10 candidatos usa IA al presentarse. [HR Dive](https://www.hrdive.com/news/fake-job-candidates-ai/757126/).
- 15-jul-2025: «"merit" is cheap to fake. LinkedIn profiles, smooth talking, and connections matter more than actual performance.» [HN 44567656](https://news.ycombinator.com/item?id=44567656).

**Frecuencia o coste.** Percepción del 73 % (encuesta de proveedor).

**Qué hace hoy la gente.** Pedir pruebas de trabajo: GitHub, vídeo, blog. «One application with a full GitHub and profile and cover letter and or video which actually demonstrates that you understand where you are applying is worth more than 100 low quality ones» ([HN 45724012](https://news.ycombinator.com/item?id=45724012), oct-2025). Volver a la marca como atajo (dolor 7).

**¿Ya está resuelto?** Hay intentos: pruebas de habilidades con certificado (Skillgrade, [HN 47254927](https://news.ycombinator.com/item?id=47254927)) y perfiles que se rellenan solos desde GitHub (wonderful.dev, [HN 43623010](https://news.ycombinator.com/item?id=43623010), abr-2025). No he comprobado su uso ni en qué fallan.

**Dónde vive.** En las afirmaciones que uno hace de sí mismo: no cuestan nada y nadie las respalda.

---

### Dolor 9. Quien recibe no distingue el interés humano del envío masivo

**Quién y cuándo.** Profesionales muy contactados (perfiles técnicos senior, gente con marca). Pasa cada día al abrir LinkedIn o el correo.

**Evidencia**
- 17-ago-2025: «A really good way of weeding out the recruiter spam is to change your first name to an emoji [...] That way when a DM opens with 'hello %waving hand emoji%' you know it's just scripted bulk crap.» [HN 44933228](https://news.ycombinator.com/item?id=44933228).
- 2-jun-2026: alguien con el nombre mal escrito en una lista de spam: «100% of these unsolicited E-mails include my fake name». [HN 48371259](https://news.ycombinator.com/item?id=48371259).
- 2-jun-2026: «The good ones just read the post and reply like a person.» [HN 48385993](https://news.ycombinator.com/item?id=48385993).
- r/ExperiencedDevs, 5-jun-2026 (539 votos, 172 comentarios): «The job market is improving; LinkedIn recruiter spam messages are increasing.» Lo encontró otro agente ([r/ExperiencedDevs 1txkifc](https://www.reddit.com/r/ExperiencedDevs/comments/1txkifc/)).
- Aun así, el canal funciona para algunos: «2 out of my last 3 jobs were the result of LinkedIn recruiter spam» ([HN 49226653](https://news.ycombinator.com/item?id=49226653), ago-2026).

**Frecuencia o coste.** «15-20» mensajes de reclutador a la semana para un candidato pasivo muy buscado: cifra de blogs de proveedores, no comprobada.

**Qué hace hoy la gente.** Trampas (emoji, nombre falso), filtros de correo y bloqueadores del feed de LinkedIn ([HN 49225862](https://news.ycombinator.com/item?id=49225862)). Responder solo si el mensaje cita algo concreto.

**¿Ya está resuelto?** No. LinkedIn no marca los mensajes enviados en masa o generados con IA. No lo he comprobado.

**Dónde vive.** En la bandeja de entrada: el que recibe no sabe cuánto esfuerzo e intención hay detrás de un mensaje, y eso es justo lo que quiere saber.

---

### Dolor 10. La red que tienes no sirve cuando la necesitas

**Quién y cuándo.** Profesionales que buscan trabajo tras un despido, un cambio de especialidad o una mudanza de ciudad o de país. Pasa cuando abren su lista de contactos y no hay nadie útil.

**Evidencia**
- 30-ago-2025: «Referrals are a strong mechanism IF you can leverage it. But nobody in my network of ~100 is in either situation. They are either also jobless, or their company is not hiring or, what they are hiring for is not applicable to me (such as wrong role/country/TZ/stack).» [HN 45074739](https://news.ycombinator.com/item?id=45074739).
- En el mismo hilo: «What if you recently changed specialization, or moved city or even country? What if it's been a few years since you were in actual employment». [HN 45075061](https://news.ycombinator.com/item?id=45075061).
- 15-jul-2026: «So, tons of connections, but no more answers to messages. No more introductions. Useless connections.» [HN 48917848](https://news.ycombinator.com/item?id=48917848).
- 26-oct-2026: «Now I can't get an interview and the only employment option came through a contracting referral from my network. [...] I don't consider friends-of-friends as the normal interview/hiring process». [HN 50252257](https://news.ycombinator.com/item?id=50252257).
- La red que solo aparece para pedir (Blind, jul-2025): «I have a rule to help out those who did help me when I was broken and "invisible". In 100% of my cases they were those people who never asked me for anything after they had helped me.» [Blind](https://www.teamblind.com/post/bombarded-with-linkedin-message-for-referral-q14lr6rq).

**Frecuencia o coste.** No hay cifras. Un caso: 450 candidaturas antes de encontrar trabajo, con 15 años de experiencia ([HN 45073589](https://news.ycombinator.com/item?id=45073589), ago-2025).

**Qué hace hoy la gente.** «going to events, writing, considering different types of roles» ([HN 45077111](https://news.ycombinator.com/item?id=45077111)). Escribir a antiguos compañeros solo cuando hace falta, que es lo que el otro lado odia.

**¿Ya está resuelto?** No. LinkedIn muestra conexiones, no quién puede ayudar ahora con qué. Los CRM personales recuerdan, pero no hacen relevante una red desalineada. No comprobado a fondo.

**Dónde vive.** En la red como lista de contactos estática: no sabe qué hace cada uno hoy ni qué te debes con cada uno. [Roza el OBVIO 3 (CRM con recordatorios) y el 6 (camino de presentación): el dolor es la red caducada, no la falta de recordatorios.]

---

### Dolor 11. No hay un humano al otro lado: entrevistadores IA y procesos caja negra

**Quién y cuándo.** Candidatos, en la primera entrevista y tras ella.

**Evidencia**
- «Job-seekers are dodging AI interviewers», 4-ago-2025: 607 puntos y 882 comentarios. [HN 44783155](https://news.ycombinator.com/item?id=44783155).
- «I was interviewed by an AI bot for a job», 11-mar-2026: 424 puntos y 463 comentarios. [HN 47339164](https://news.ycombinator.com/item?id=47339164).
- 30-ago-2025, tras 450 candidaturas: «Most companies did not even send me a rejection. [...] I did reject a few kinds of roles: ones that used AI for interviewing me». [HN 45073589](https://news.ycombinator.com/item?id=45073589).
- 22-sep-2026: «being sent rejection emails for stuff they didn't even apply for!!!» [HN 49798146](https://news.ycombinator.com/item?id=49798146).
- Gartner (2025): solo el 26 % de los candidatos confía en que la IA los evalúe con justicia. [HR Dive](https://www.hrdive.com/news/fake-job-candidates-ai/757126/).

**Frecuencia o coste.** Sin cifras propias. Mucho eco: más de 1.300 comentarios entre dos hilos.

**Qué hace hoy la gente.** Rechazar los procesos con entrevistador IA. Buscar a un humano dentro de la empresa (dolor 2).

**¿Ya está resuelto?** No, y lo empeoran herramientas como Jack and Jill, citada en [HN 47348273](https://news.ycombinator.com/item?id=47348273).

**Dónde vive.** Dentro del proceso de cada empresa. Una app de networking no lo cambia; solo explica por qué el candidato busca a una persona.

---

## 4. Lo que se repite (lectura transversal, sin solución)

- **Enviar no cuesta nada, así que nada de lo enviado vale.** Candidaturas, mensajes en frío, peticiones de referencia y «AI expert». Pasa en los dolores 1, 2, 3, 8 y 9.
- **La confianza se refugia en quién te conoce de verdad**: referencias, contactos en común, entrevista presencial. Pero ese refugio excluye a quien no tiene red (dolores 2 y 10), y en cuanto se escala, se degrada (dolor 2).
- **Lo que la IA hace en tu nombre da miedo** cuando no lo ves (dolores 5 y 6). Es el fallo conocido de la idea OBVIO 5.
- Los dos lados del mercado se quejan **de lo mismo y a la vez**: «There's a trust gap on both sides» (Sharawn Tipton, de Greenhouse, en Fortune, sep-2026).

---

## 5. No abordables (errores de un producto, precio, leyes y lo que una app no arregla)

- **Moderación de LinkedIn**: perfiles falsos de reclutadores que no se retiran pese a las denuncias ([HN 48547331](https://news.ycombinator.com/item?id=48547331)). Es un fallo del producto de LinkedIn.
- **Umbral del 13 % y «InMail jail»**: es política de LinkedIn. Se puede sufrir, no cambiar.
- **Precio de LinkedIn Recruiter, InMail y créditos**: es cuestión de precio.
- **Permisos OAuth de LinkedIn demasiado amplios** y prohibición de automatizar: son reglas de su API y de sus términos.
- **Fraude organizado (trabajadores de Corea del Norte, identidades robadas)**: es un tema legal y de seguridad (KYC, policía). Una app de networking no lo arregla.
- **Ghost jobs y ofertas falsas**: dependen de la empresa que publica y de la ley de cada país.
- **Entrevistadores IA y ghosting** dentro del proceso de cada empresa: es una decisión interna de cada empleador.
- **Ciclo económico**: despidos, menos contratación. Hay comentarios que atribuyen el problema al mercado y no a la IA ([r/ExperiencedDevs 1t69dtg](https://www.reddit.com/r/ExperiencedDevs/comments/1t69dtg/), may-2026, encontrado por otro agente).
- **Cumplimiento del RGPD** por parte de quien extrae y envía en masa: es un asunto legal.
- **Primas y mercados de referencias**: es política interna de cada empresa (Goldman Sachs lo prohíbe en su código de conducta).

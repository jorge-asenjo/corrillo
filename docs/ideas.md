# Cómo llegamos a la idea

Las ideas salen del kit de datos del hackathon (200 personas y 415 relaciones) y de las quejas de foros y reseñas recogidas en `docs/investigacion/`. Las cifras de este documento son conteos sobre el kit, que es un conjunto de datos simulado.

## Lo que dice el kit

- 121 de las 415 relaciones nacieron en eventos. En 85 de ellas no hablan desde hace más de 6 meses y solo en 19 se atreverían a pedir un favor.
- De las 415 relaciones, en 196 no se atreverían a pedir ayuda y en 64 sí.
- 112 de 200 usan los eventos y 46 los eligen como su canal más útil. LinkedIn lo usan 169 y lo eligen 20.
- Entre las 48 personas de Madrid hay 144 relaciones de 1.128 parejas posibles: cada una conoce de media a 6 de las otras 47.
- 30 de esas 48 tienen en la misma sala a alguien que está o estuvo en una empresa donde quieren entrar (P26) y no lo conocen.

## Ideas descartadas

- **Emparejar por perfil o buscar personas en lenguaje natural.** Nova ya lo cubre con Curated Matching y Nova Recruiter.
- **Escribir mensajes de LinkedIn con IA.** 91 de las 200 personas ya reciben a menudo mensajes que parecen escritos con IA.
- **Búsqueda de empleo confidencial con doble aceptación.** Ya existe: Underdog.io, daily.dev y Jack & Jill.
- **Una red en la que el mentor da el primer paso.** Se quedaba en otro emparejador.
- **Un filtro que trabaja para quien recibe los mensajes.** LinkedIn no deja leer los mensajes, así que tendría que vivir en un enlace propio y se quedaba en un chat.
- **Grupos de 6 en tu ciudad que se ven cada mes.** Se quedaba a medio camino del emparejamiento.
- **Una mesa con tarjetas de personas y una cámara encima.** Era una forma de dibujar relaciones, sin un producto detrás.
- **El grafo de las 200 personas manejado con las manos.** Era una forma de enseñar los datos, no un producto.
- **Ensayar una conversación delante de la cámara.** Ya existen entrenadores de oratoria con IA.
- **Empleo de oficios sin LinkedIn, por vídeo o WhatsApp.** En el kit hay pocas personas con ese perfil.

## La elegida: la sala

En un evento acabas hablando con quien ya conocías. Vision Network ve con quién estuviste y, al salir, te dice a quién te faltó conocer.

- **Antes:** con lo que cada persona busca y puede ofrecer, sale a quién debería conocer.
- **Durante:** una cámara cenital ve los grupos sin ver caras, porque desde arriba nadie tapa a nadie. La visión mide proximidad, orientación y duración. El resumen dice «estuviste en un grupo con estas personas» y no entra en la conversación.
- **Quién es quién:** el nombre sale de una tarjeta con marcador, impresa por las dos caras, que se lee en los puntos de paso. Entre lecturas, se sigue a cada persona por su posición entre fotogramas. Quien no enseña la tarjeta sigue siendo anónimo.
- **Después:** a cada persona, con quién estuvo y a quién le faltó conocer, con presentación si los dos quieren. Al organizador, cifras de grupos de 5 personas o más.

Para identificar a la gente se descartaron las caras (son un dato biométrico), las acreditaciones con electrónica (ya existen: Klik, Proxfinity y Loopd) y un marcador en pecho y espalda leído con una cámara en ángulo (con la sala llena, se tapa).

Quién paga y cuánto está en `pitch/negocio.md`. Cómo encajan las piezas, en `docs/arquitectura.md`.

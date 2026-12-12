# Sala simulada · semilla 7, ruido 0.1 m, cortes 0.0/persona·hora

## Cómo es el evento (verdad del simulador)
- En corrillo, el 90 % del tiempo que están en la sala.
- El 74 % de ese tiempo, en un corrillo con al menos un conocido.
- El 54 % del tiempo compartido (pareja a pareja) es con gente que ya conocían.
- Conversación mediana de 6.5 min; 6.0 corrillos por persona; corrillos de 2.8 personas de media (contando a cada uno).

## El detector («seguido») frente a la verdad (parejas de 60 s o más)
- Verdad: 278. Detector: 397.
- Acierta 210, se inventa 187 y se le escapan 68.
- Precisión 0.53, exhaustividad 0.76, F1 0.62. Error mediano en los segundos de las acertadas: 16 %.
- Cuando no da una pareja (dice «no coincidisteis»), acierta en el 91 % de las 731.
- Con el modo «enlace» (el de minimo_grupos.py): acierta 250, se inventa 425, se le escapan 28; F1 0.53, error en segundos 51 %.

## Cifras para el organizador (con el detector; entre paréntesis, la verdad)
- 48 asistentes con nombre. 397 encuentros (278).
- Nuevos: 305 (173). Entre gente que ya se conocía: 92 (105).
- Tiempo con conocidos: 35 % (54 %).
- Personas que no conocieron a nadie nuevo: 0 (0).
- Personas con el 80 % o más de su tiempo con conocidos: menos de 5 (menos de 5).
- Personas nuevas por asistente: media 12.7 (7.2).
- De las 45 parejas que no se conocían y donde uno trabaja o trabajó en una empresa de la P26 del otro, coincidieron 16 (8).

## En 10 noches más (semillas 8 a 17)
- Con algún conocido en el corrillo: 70-79 %. Tiempo compartido con conocidos: 49-57 %.
- Ignacio y Andrés coinciden 60 s o más en 3 de 10 noches.

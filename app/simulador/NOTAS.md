# Simulador y detector de corrillos

Piezas 2b y 4 de `docs/arquitectura.md`: la sala simulada de las 48 de Madrid, el detector y las cuentas. Sábado 12-dic.

## Cómo se ejecuta

Desde la carpeta del proyecto:

```
.venv\Scripts\python.exe app\simulador\ejecutar.py
```

Tarda unos 80 s y deja todo en `app\simulador\salida\`. Opciones: `--semilla 7` (otra noche), `--ruido 0.1` (error de posición en metros), `--cortes 2` (veces por persona y hora que se pierde la pista), `--reanclaje 120` (segundos hasta recuperar el nombre) y `--semillas 10` (10 noches más, solo para ver cuánto varía; suma unos 3 minutos).

Cada pieza va también suelta: `simulador.py`, `detector.py POSICIONES --anclajes ANCLAJES -o encuentros.json`, `comparar.py`, `cifras.py` y `caso.py R066 R051`.

| Archivo de salida | Qué es |
|---|---|
| `posiciones.jsonl` | Un mensaje de posiciones por línea, 5 por segundo, 18.000 líneas (24 MB, fuera de git) |
| `anclajes.jsonl` | Un anclaje por línea: cada persona enseña su QR en la puerta al llegar |
| `verdad.json` | Lo que solo sabe el simulador: parejas con segundos, tramos de cada persona en cada corrillo y tiempos |
| `encuentros.json` | Lo que saca el detector, una fila por pareja |
| `comparacion.json` | Detector frente a verdad, con los dos modos del detector |
| `cifras.json` | Cifras del organizador (con el detector y con la verdad) y cómo es el evento |
| `caso_R066_R051.md` | Ignacio y Andrés, paso a paso |
| `resumen.md` | Todo lo anterior en una página |
| `valor.json` | El número del organizador: qué conversaciones valían la pena y cuántas pasaron (`valor.py`) |
| `valor_comparacion.md` y `.json` | Reglas fijas frente a Claude, con ejemplos (`valor_comparar.py`) |

**El número del organizador.** `valor.py` lee la lista que hizo Claude antes del evento (`app/motor/salida/valor_claude.json`, ver `app/motor/NOTAS.md`) y cuenta con `encuentros.json` cuáles pasaron. No llama a la API. `valor.py --reglas` vuelve a las cinco reglas fijas de antes (41 de 135). `probar_valor.py` son las pruebas, también sin API.

## Los formatos

Sin cambios. Detalles que no fijaba `docs/arquitectura.md`:

- `posiciones.jsonl` y `anclajes.jsonl`: un JSON por línea. `fuente` es `"simulador"`.
- El evento empieza el domingo 13-dic a las 19:00 (hora de Madrid) y dura una hora. `t` va en segundos Unix.
- `pista` es un número al azar entre 1 y 999. No dice quién es; para eso están los anclajes (`origen` `"puerta"`, o `"qr"` cuando alguien recupera el nombre tras un corte).
- `encuentros.json` es una lista de filas con el formato de docs/arquitectura.md, ordenada por segundos.
- El detector acepta los anclajes en un archivo aparte o mezclados en el mismo flujo que las posiciones (una línea con `persona` es un anclaje). Así el servidor puede mandar las dos cosas por el mismo canal.

## Cómo se mueve la gente

- Llegan por la puerta escalonadas (la mitad en los primeros 3-4 minutos, alguno hasta 25 minutos tarde). Una de cada cuatro se va antes de las 19:57.
- Cada pocos minutos cada persona decide: seguir, irse a otro corrillo, abordar a alguien que está solo, apartarse con un conocido, ir a la barra o quedarse un rato sola. Pesa sobre todo a quién conoce (relaciones.csv: cercanía media pesa el doble que débil). Lo cómoda que se siente haciendo networking (P15) sube las ganas de hablar con desconocidos. Con quien ya llevas mucho rato apetece menos seguir, y así los corrillos se deshacen.
- Un corrillo es un círculo mirando a su centro: 1,1 m entre dos y unos 2 m de lado a lado con seis. No pasa de seis. Entre corrillos vecinos queda medio metro, como en una sala llena (48 personas en 60 m²).
- Las posiciones llevan un balanceo de quien está de pie y 10 cm de error, como las de una cámara.

## ¿Se parece a un evento de verdad?

En la noche por defecto (semilla 7), con la verdad del simulador:

- En corrillo, el 90 % del tiempo que están en la sala.
- **El 74 % de ese tiempo, en un corrillo con al menos un conocido.** En 10 noches más, entre el 70 y el 79 %.
- El 54 % del tiempo compartido, pareja a pareja, es con gente que ya conocían (entre el 49 y el 57 % en las otras 10). Solo 1 de cada 8 parejas posibles se conocía (144 de 1.128).
- Conversación mediana de 6,5 minutos, 6 corrillos por persona y 2,8 personas por corrillo.
- Cada asistente coincide 60 s o más con 7 personas nuevas de media.

Lo que no se parece: nadie se va sin coincidir con alguien nuevo. Es una hora entera en una sala llena; en un evento de verdad alguno se quedaría en la barra con el móvil.

## El detector

Parte de `pruebas/minimo_grupos.py` sin la parte de vídeo, con las reglas de docs/arquitectura.md (0,3 m/s, 2 m, 60 s). Añade dos cosas que hacían falta:

- **Suavizado.** Con 10 cm de error en cada posición, la velocidad de un fotograma a otro sale de 0,7 m/s y nadie parece quieto. Se mira la posición media del último medio segundo y la velocidad sobre un segundo.
- **Modo «seguido»** (por defecto). Los corrillos duran en el tiempo. Para entrar o seguir en uno cuenta la distancia a su centro, no a la persona más cercana. El modo de antes, cada instante por separado, sigue como `--modo enlace`.

Por qué el segundo: en una sala llena, el de espaldas del corrillo vecino está a medio metro. Con «enlace» se cuela en tu grupo y se inventa el doble de parejas que las de verdad.

| Parejas de 60 s o más (verdad: 278) | Seguido | Enlace |
|---|---|---|
| Acierta | 210 | 250 |
| Se inventa | 187 | 425 |
| Se le escapan | 68 | 28 |
| F1 | 0,62 | 0,53 |
| Error en los segundos de las acertadas (mediana) | 16 % | 51 % |
| Cuando dice «no coincidisteis», acierta | 91 % | 94 % |

- Con la sala más holgada (70 cm entre corrillos en vez de 50) sube a F1 0,67, y a 0,68 con un metro: la densidad pesa.
- Con 2 cortes de pista por persona y hora y el nombre recuperado a los 2 minutos, F1 0,64 (es otra noche, porque los cortes cambian el azar del simulador).
- Para comparar: en ConfLab (48 personas en un evento real, 10 cámaras) el acierto medio es 0,51 (`docs/investigacion/competencia.md`). Con un solo punto por cabeza y sin saber hacia dónde mira nadie, no hay mucho más.
- Probado y descartado, porque no mejora: diámetros de 1,4 a 1,8 m, exigir que cada rato juntos dure 20 o 60 s, umbrales de 120 a 300 s y esperar unos segundos antes de meter a alguien en un corrillo.

## Lo que esto cambia para el equipo

1. **«Te faltó conocer» se apoya en el «no coincidisteis», y eso acierta el 91 %.** De cada 10 personas que el detector da como no vistas, 9 de verdad no lo fueron. Es la cifra para el pitch, no el F1.
2. **Las cifras del organizador sacadas del detector exageran lo nuevo.** Con el detector, el tiempo con conocidos sale del 35 % (la verdad es el 54 %) y las personas nuevas por asistente son 12,7 (la verdad es 7,2). La razón: lo que se inventa casi siempre es un desconocido del corrillo de al lado. Propuesta para el informe: decir «coincidisteis», no «hablasteis», y no dar el tiempo con conocidos como cifra fina. La que menos se desvía es «de las parejas que ya se conocían, cuántas coincidieron» (92 frente a 105).
3. **El detector cambia una regla de docs/arquitectura.md**, no un formato: agrupa con «seguido» y no con enlace completo instante a instante. Si alguien prefiere la regla original, `--modo enlace`.
4. **Regla 5 de privacidad aplicada**: una cifra que cuenta personas sale como «menos de 5» si son entre 1 y 4.
5. La vista de la demo puede leer `posiciones.jsonl` y mandarlo a 5 por segundo para tener puntos en vivo sin cámara. No lo he hecho: es de la carpeta de la web.

## Ignacio (R066) y Andrés (R051)

En `salida/caso_R066_R051.md`, con hora, minutos y con quién estuvo cada uno.

- No se conocen. Tienen cuatro conocidos en común en la sala (R020, R053, R067 y R198), y Andrés está en una empresa de la P26 de Ignacio.
- En la semilla 7, Ignacio pasa 46 de sus 56 minutos en corrillo, y todos con algún conocido al lado. Coinciden 5 minutos al principio, en su primer corrillo, con Iker y Noelia, y no vuelven a verse.
- El detector no da esa pareja: se le escapa. Y a Ignacio le pone arriba del todo a Álvaro (R151, 23 min) y a Pilar (R171, 19 min), con los que no estuvo: eran del corrillo de al lado. El detector le deja un 22 % del tiempo con conocidos cuando fue casi todo. Es el fallo del punto 2, visto en una persona.
- En 10 noches más coinciden un minuto o más en 3. En las otras 7, la historia del pitch sale tal cual: los dos pasan la noche con los mismos amigos y no se cruzan.

## Lo que falta o no está probado

- Nadie entra sin QR. Los puntos sin nombre, el detector ya los cuenta para el tamaño del grupo y los deja fuera de los encuentros, pero el simulador no los genera.
- La barra y la puerta dan alguna pareja inventada (gente quieta al lado), y en una sala de verdad habrá más sitios así: mesas, la cola del guardarropa.
- Los números del simulador (pesos, tiempos y tamaños) están ajustados a ojo para que el evento se parezca a uno. No hay datos de eventos reales detrás, más allá de lo que se cuenta arriba.

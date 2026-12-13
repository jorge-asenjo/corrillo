# Reglas fijas frente a Claude: qué conversaciones valían la pena

Generado por `app/simulador/valor_comparar.py`, sin llamar a la API. Misma sala (48 asistentes de Madrid), mismas 984 parejas posibles (las que no se conocían antes) y los mismos encuentros (`encuentros.json`, lo que vio la cámara en la noche simulada). Solo cambia quién decide qué vale.

- **Reglas:** cinco reglas sobre las casillas de la inscripción (`valor.py --reglas`).
- **Claude** (`claude-opus-5-5`, antes del evento y sin ver los encuentros): lee la inscripción de toda la sala, texto libre incluido, y da un veredicto para cada persona frente a cada una de las que no conoce (1968 veredictos, cada pareja desde los dos lados). Una pareja vale si vale para uno de los dos.

## Las cifras

| | Reglas | Claude |
|---|---|---|
| Conversaciones que valían la pena | 135 | 65 |
| Pasaron | 41 (30 %) | 22 (34 %) |
| Pasaron de verdad (lo que solo sabe el simulador) | 30 (22 %) | 17 (26 %) |
| Personas sin ninguna que valiera la pena, antes del evento | menos de 5 | 6 |
| Personas que se fueron sin ninguna de las suyas | 6 | 21 |
| Pendientes por persona, de media | 3,9 | 1,8 |
| Empresa objetivo: valían / pasaron | 45 / 16 | 28 / 10 |
| Trabajo: valían / pasaron | 4 / 2 | 12 / 5 |
| Entrevista: valían / pasaron | 15 / 8 | 21 / 5 |
| Mentoría: valían / pasaron | 43 / 16 | 28 / 11 |
| Negocio: valían / pasaron | 55 / 13 | 5 / 2 |

Una conversación puede valer por más de un motivo, así que la suma por motivo pasa del total.

## En qué coinciden y en qué no

- **Las dos dicen que vale:** 38. En 24 de ellas el motivo no es el mismo.
- **Solo Claude (lo que las reglas no ven):** 27. De sectores distintos: 27 (las reglas de trabajo, entrevista y mentoría piden el mismo sector; lo que buscan está en el texto libre). Por motivo: mentoría 17, entrevista 8, trabajo 3.
- **Solo las reglas (lo que Claude descarta):** 97. Por el motivo que daban las reglas: negocio 49, mentoría 33, empresa objetivo 16, entrevista 14, trabajo 3. 18 las daban solo por «mentoría», que en las reglas es «busca mentor y son del mismo sector».

### Un ejemplo de lo que encuentra Claude

**Álvaro M. (Consultor de selección en boutique de headhunting de perfiles comerciales) y Rubén C. (Account executive en software para inmobiliarias).** Las reglas no la ven. No pasó en la noche simulada.

  - Para Álvaro M.: vale, alta (trabajo). «Álvaro coloca AEs de software; Rubén es AE en SaaS de alquileres y quiere saltar a un SaaS más tech con más ticket.»
  - Para Rubén C.: vale, alta (trabajo, mentoría). «Rubén quiere saltar a un SaaS de más ticket y saber si su perfil encaja; Álvaro busca AEs para software ahora y pasó de KYC a SDR y AE, carrera no lineal.»

### Un ejemplo de lo que descarta Claude

**Ignacio R. (Psicólogo sanitario) y Joaquín G. (Responsable de comunicación en una fundación).** Las reglas la daban por buena por negocio: Ignacio R. marcó «Conseguir clientes» y Joaquín G. marcó «Dar trabajo o encargos».

Claude:
  - Para Ignacio R.: no vale. «Comunicación en fundación; no deriva pacientes.»
  - Para Joaquín G.: no vale. «Ignacio es psicólogo; sin relación con comunicación.»

### La historia del pitch: Ignacio y Andrés

- Reglas: vale, por empresa objetivo, mentoría.
- Claude: vale, alta, por empresa objetivo, negocio.
  - Para Andrés V.: no vale. «Psicólogo que busca derivaciones; a Andrés no le ayuda a salir de la consulta.»
  - Para Ignacio R.: vale, alta (negocio, empresa objetivo). «Ignacio busca médicos de familia que le deriven pacientes; Andrés es médico de familia en un centro de salud de Madrid, ve 40-50 pacientes al día.»
- ¿Pasó? No: según la cámara, no coincidieron.

## ¿Sale lo mismo si se lo pides otra vez?

Otra pasada entera, con el mismo prompt y la misma sala, guardada aparte (`python -m app.motor.valor --repeticion`). No cuenta para el número: el número sale de la primera, que se hace una vez antes del evento y se congela.

- Veredictos iguales (vale o no vale): 1959 de 1968 (99,5 %).
- Parejas que valen: 65 en la primera y 62 en la segunda; 61 en las dos. Pasaron 22 y 21.
- De las 15 de nivel alto, repiten 15. Lo que cambia está en el borde, en las de nivel medio.
- Ignacio y Andrés: valen en las dos.

## Lo que cuesta

Todo lo pedido a Claude para esta lista, pruebas incluidas: 3,65 $ en 49 llamadas (0 reintentos por validación), unos 0,08 $ por persona. Salida: 140.312 tokens; la sala entera va en la caché (1.994.688 tokens leídos de ella). La última pasada, 29 personas en 181 s con 8 a la vez. Se hace una vez antes del evento y se guarda; las cuentas de después no llaman a Claude.

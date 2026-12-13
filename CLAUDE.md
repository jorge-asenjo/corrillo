# Vision Network: instrucciones para Claude Code

Lo construimos en 48 horas con varias sesiones de Claude Code en paralelo, una por pieza. Este archivo es lo que lee cada sesión al empezar.

## Antes de tocar una pieza

1. Lee el `NOTAS.md` de su carpeta. Es el relevo entre sesiones: cómo se ejecuta, qué se decidió y por qué, qué está medido y qué falta.
2. Si tu cambio toca a otra pieza, lee también su `NOTAS.md`. Los formatos que comparten las piezas están en `docs/arquitectura.md`.
3. Al acabar, apunta en ese `NOTAS.md` lo que has cambiado, lo que has medido y lo que queda.

## Las piezas

| Carpeta | Qué hace | Claude |
|---|---|---|
| `app/simulador/` | Noche simulada con las 48 personas de Madrid del kit, y el detector de corrillos medido contra la verdad | No |
| `app/vision/` | Cámara cenital: detección, seguimiento y calibración a metros del suelo | No |
| `app/motor/` | Qué conversaciones valían la pena antes del evento y, al acabar, a quién le faltó conocer a cada uno | Sí (`llm.py`) |
| `app/aviso/` | Aviso en directo: el vigía ve quién lleva un rato solo y Claude decide si avisar y a quién | Sí (`decidir.py`) |
| `app/nova/` | Búsqueda en Nova Recruiter por su MCP de lo que no había en la sala | Sí (`buscar.py`) |
| `app/web/` | Servidor y pantallas: sala, móvil del asistente y organizador | El chat del organizador |
| `app/tarjetas/` | Tarjetas con marcador para que la cámara ponga nombre a quien quiere | No |

## Reglas

- **Lo exacto, en código. Claude escribe y ordena.** Quién queda fuera, los hechos de cada pareja y el mínimo de 5 personas en las cifras están en `app/motor/reglas.py`, sin IA. Claude devuelve salida estructurada que se valida con el esquema y con comprobaciones propias. Si falla, se reintenta explicándole el fallo, y nunca se rellena a mano.
- **Lo grabado se reproduce por huella.** Las respuestas de Claude se guardan en `salida/` con la huella de lo que vio, y la demo funciona sin red. Si cambias `app/simulador/simulador.py`, `app/simulador/detector.py`, `app/aviso/vigia.py` o un prompt, cambian las huellas y hay que volver a pasar la noche con Claude. No lo hagas sin decidirlo con el equipo.
- **Versiones fijadas.** Con otro numpy, la noche simulada sale distinta. Instala `requirements.txt` tal cual y no actualices paquetes.
- **Privacidad.** Sin caras, sin audio y sin vídeo guardado. El nombre, solo de quien enseña su tarjeta. Al organizador, solo cifras de 5 personas o más.
- **Secretos, en `.env`** (ver `.env.example`). Nunca en el código ni en git.
- **Coste.** Cada llamada a Claude apunta tokens y dólares en el `llamadas.jsonl` de su pieza.

## Comprobar antes de subir (sin claves)

```
python -m pytest
python -m app.motor comprobar
python -m app.aviso comprobar        # tiene que decir «0 sin grabar»
python app/web/servidor.py --puerto 8010
```

## Cómo trabajamos

- Una sesión por pieza, cada una en su clon y en su rama, y solo con sus archivos. Pull request con una sección «Comprobado» y fusión cuando las comprobaciones pasan.
- Commits pequeños, en español: «Pieza: qué cambia».
- Para revisar, sesiones nuevas sin el contexto de quien lo hizo y con la rúbrica del jurado, puntuando como jueces estrictos. Con lo que encuentran se reparte la siguiente ronda.

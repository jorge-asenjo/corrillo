"""La llamada a Claude del aviso en directo: prompt, salida estructurada, validación, reintento, coste y grabación.

Se usa `pedir` de app/motor/llm.py (la misma tubería que el motor). Lo que devuelve Claude pasa por el
esquema y por comprobaciones propias; si falla, se reintenta diciéndole por qué y, si sigue fallando,
no se avisa. Nunca se rellena a mano.

La grabación: cada decisión se guarda con la clave de la foto que vio Claude (vigia.clave). Al reproducir
la noche simulada, la misma foto da la misma clave y se enseña lo grabado, sin red.
"""
import json
import re
import threading
import time
from pathlib import Path

from pydantic import model_validator

from app.motor.esquemas import Estricto
from app.motor.kit import Sala
from app.motor.prompts import ficha
from app.motor.reglas import _DELATA, _ID

from .vigia import PALABRAS_SITIO, Aviso, Resultado

AQUI = Path(__file__).resolve().parent
SALIDA = AQUI / "salida"
GRABACION = SALIDA / "noche.json"
REGISTRO = SALIDA / "llamadas.jsonl"
ESFUERZO = "low"
LARGO_FRASE = 220
MODELO = "claude-opus-5-5"   # el de app/motor/llm.py (preguntar() comprueba que coinciden)


def _llm():
    """app/motor/llm.py importa el SDK de Anthropic, que en el portátil tarda unos 10 s en cargar.
    Se carga solo al llamar a Claude: reproducir lo grabado no lo necesita y la sala no se congela."""
    from app.motor import llm
    assert llm.MODELO == MODELO, f"el modelo de app/motor/llm.py es {llm.MODELO}"
    return llm


class Decision(Estricto):
    avisar: bool
    persona: str | None          # id del candidato, si avisa
    puente: str | None           # id de un conocido de los dos que está en la sala, si lo hay
    frase: str                   # lo que llega al móvil; vacía si no avisa
    por_que: str                 # para el registro: por qué este y por qué ahora, o por qué no

    @model_validator(mode="after")
    def _limpia(self):
        self.frase = self.frase.strip()
        return self


SISTEMA = """\
Trabajas dentro de Vision Network, una herramienta para eventos de networking presenciales. Una cámara \
registra dónde está cada asistente que ha enseñado su tarjeta: solo puntos y tiempos, sin caras, sin audio \
y sin vídeo. Al acabar la noche, cada uno recibe a quién le faltó conocer. Tú haces algo distinto y en el \
momento: alguien lleva un rato solo, o en pareja con alguien que ya conocía, y decides si \
le llega un aviso al móvil con una persona de la sala a la que acercarse ahora.

En cada petición recibes la situación de ese momento: quién es la persona lectora, cuánto lleva así, dónde \
está y quién está con ella; los candidatos, con dónde está cada uno, cómo (sola o en un corrillo de cuántos \
y desde hace cuánto) y a qué distancia; y sus conocidos en la sala. El código ya ha quitado de los \
candidatos a quien conoce, a quien ya ha visto esta noche, a quien no debe salirle por discreción, a quien \
no ha dado permiso para que se diga dónde está y a quien ya le han mandado a otros hace poco. Elige solo \
entre esos ids. Las fichas de toda la sala están debajo, con sus respuestas a la encuesta previa.

## Cuándo avisar

Un aviso interrumpe. Solo merece la pena si hay alguien con un motivo claro y es buen momento.
- El motivo va en cualquiera de los dos sentidos: el candidato tiene lo que la lectora busca, o busca justo \
lo que la lectora es u ofrece. Lo que busca cada uno está en su texto libre (P11, P9, P2), en P10, P26, P22 y \
P23: léelo entero. «Médicos de familia que me deriven pacientes» le sirve a un médico de familia aunque él \
busque otra cosa: le están buscando a él. Si sirve a los dos, mejor. Parecerse en sector o en puesto, sin \
más, no es un motivo.
- El momento: alguien solo, o en un corrillo grande o recién formado, es fácil de abordar; una pareja que \
lleva mucho rato junta, menos. La distancia ayuda, pero pesa más el motivo.
- Si hay un conocido de los dos en la sala (puentes_en_la_sala), y sobre todo si está con el candidato o con \
la lectora, es la forma más fácil de entrar: dilo.
- Si nadie tiene un motivo claro, no avises. No avisar también es una buena respuesta.

## Qué devuelves

- avisar, persona (el id del candidato, o null si no avisas) y puente (el id de uno de sus \
puentes_en_la_sala, o null).
- frase: lo que le llega al móvil. De tú a la lectora, una o dos frases cortas, 200 caracteres como mucho. \
Primero el motivo, con el nombre de pila del candidato («Ignacio busca médicos de familia que le deriven \
pacientes.»). Después dónde está y cómo, con el sitio tal como viene en los datos («Está en la alfombra gris \
del centro, en un corrillo de tres desde hace diez minutos.»). Si hay puente, cómo entrar. Sin adjetivos de \
venta. No le escribas lo que tiene que decir: decide ella. Si no avisas, frase vacía.
- por_que: una o dos frases para el registro: por qué este candidato y por qué ahora, o por qué no avisas.

## Reglas

- Solo lo que está en las fichas y en la situación. No inventes sitios, distancias, cargos ni conocidos.
- Sin ids en los textos: nombres de pila.
- No nombres a nadie más que al candidato y al puente.
- La cámara solo sabe quién está cerca de quién: nunca digas que alguien habla o ha hablado con nadie.
- Discreción: de un candidato con «Discreción: sí» no digas ni insinúes que busca trabajo, que quiere \
cambiar o que está descontento."""


def sistema(sala: Sala) -> str:
    """Instrucciones y fichas de toda la sala: igual en todas las llamadas, así que va en la caché."""
    fichas = "\n\n".join(ficha(sala, pid) for pid in sala.ids)
    return f"{SISTEMA}\n\n## La sala ({len(sala.ids)} personas)\n\n{fichas}"


def _quien(sala: Sala, pid: str) -> str:
    return f"{sala.nombre(pid)} ({pid}, {sala.rol(pid)})"


def _min(m: int) -> str:
    return "menos de un minuto" if m < 1 else ("1 minuto" if m == 1 else f"{m} minutos")


def usuario(sala: Sala, foto: dict) -> str:
    """La foto contada en texto. Todo lo que hay aquí sale del vigía y es exacto."""
    lec = foto["lector"]
    p = lec["id"]
    con = ", ".join(_quien(sala, c) for c in lec["con"])
    lineas = [
        f"Persona lectora: {_quien(sala, p)}. Su ficha está arriba.",
        f"Minuto {foto['minuto']} de la noche. Lleva {_min(lec['en_la_sala_min'])} en la sala y "
        f"{_min(lec['aislada_min'])} sola o en pareja con un conocido.",
        f"Ahora está {lec['sitio']}, " + (f"{lec['estado']}, con {con}." if con else f"{lec['estado']}."),
        f"Avisos que ha recibido esta noche: {lec['avisos_esta_noche']}.",
        "",
        f"Candidatos ({len(foto['candidatos'])}), del más cerca al más lejos:",
    ]
    for c in foto["candidatos"]:
        extra = []
        if c["con_conocidos_tuyos"]:
            extra.append("con " + ", ".join(sala.nombre(x) for x in c["con_conocidos_tuyos"]) + ", que la lectora conoce")
        if c["puentes_en_la_sala"]:
            extra.append("puentes_en_la_sala: " + ", ".join(f"{x} · {sala.nombre(x)}" for x in c["puentes_en_la_sala"]))
        lineas.append(f"- {c['id']} · {sala.nombre(c['id'])} · a {c['distancia_m']} m · {c['sitio']} · "
                      f"{c['estado']} desde hace {_min(c['lleva_min'])}" + ("".join(f" · {e}" for e in extra)))
    if not foto["candidatos"]:
        lineas.append("- (ninguno)")
    lineas += ["", "Sus conocidos en la sala (no son candidatos; sirven para saber con quién está o quién puede presentar):"]
    for c in foto["conocidos_en_la_sala"]:
        lineas.append(f"- {sala.nombre(c['id'])} · a {c['distancia_m']} m · {c['sitio']} · {c['estado']} · "
                      + ("se conocían de antes" if c["de_antes"] else "se han visto esta noche"))
    if not foto["conocidos_en_la_sala"]:
        lineas.append("- (ninguno)")
    return "\n".join(lineas)


# --- Validación (más allá del esquema) ---

_HABLA = re.compile(r"\bhabl", re.IGNORECASE)


def errores(sala: Sala, foto: dict, d: Decision) -> list[str]:
    fallos = []
    if not d.por_que.strip():
        fallos.append("por_que: vacío")
    if not d.avisar:
        if d.persona or d.puente or d.frase:
            fallos.append("avisar es false: persona y puente van a null y la frase vacía")
        return fallos
    cand = {c["id"]: c for c in foto["candidatos"]}
    if d.persona not in cand:
        return fallos + [f"persona: {d.persona} no está entre los candidatos"]
    c = cand[d.persona]
    if d.puente is not None and d.puente not in c["puentes_en_la_sala"]:
        fallos.append(f"puente: {d.puente} no está en puentes_en_la_sala de {d.persona}")
    f = d.frase
    if not f:
        fallos.append("frase: vacía y avisar es true")
    if len(f) > LARGO_FRASE:
        fallos.append(f"frase: {len(f)} caracteres, máximo {LARGO_FRASE}")
    if "\n" in f:
        fallos.append("frase: tiene saltos de línea")
    if _ID.search(f):
        fallos.append("frase: contiene un identificador interno (R000 o E000); usa nombres de pila")
    if sala.pila(d.persona).split()[0].lower() not in f.lower():
        fallos.append(f"frase: no dice el nombre de pila del candidato ({sala.pila(d.persona)})")
    if _HABLA.search(f):
        fallos.append("frase: la cámara no sabe quién habla con quién; no uses «hablar»")
    if sala.discreto(d.persona) and _DELATA.search(f):
        fallos.append(f"frase: {sala.pila(d.persona)} es discreta y la frase da a entender que busca cambio "
                      f"(«{_DELATA.search(f).group(0)}»)")
    permitidos = (c["sitio"] or "") + " " + next((x["sitio"] or "" for x in foto["conocidos_en_la_sala"]
                                                  if x["id"] == d.puente), "")
    for palabra in PALABRAS_SITIO:
        if palabra in f.lower() and palabra not in permitidos.lower():
            fallos.append(f"frase: dice «{palabra}», que no es donde está {sala.pila(d.persona)}"
                          + (" ni el puente" if d.puente else ""))
    # Nadie más con nombre: ni quien no ha dado permiso para que se diga dónde está ni ningún otro.
    # Con mayúscula: «Pilar» es un nombre y «el pilar del centro», un sitio.
    nombrables = {sala.pila(x).split()[0] for x in (d.persona, d.puente, foto["lector"]["id"]) if x}
    for q in sala.ids:
        pila = sala.pila(q).split()[0]
        if pila not in nombrables and re.search(rf"\b{re.escape(pila)}\b", f):
            fallos.append(f"frase: nombra a {sala.pila(q)}, que no es el candidato ni el puente")
            break
    return fallos


# --- La cuenta de cada llamada (la misma forma que la de app/motor/llm.py, en su propio registro) ---

class Cuenta:
    """Suma el uso de los intentos de una decisión y lo apunta en salida/llamadas.jsonl."""
    _cerrojo = threading.Lock()

    def __init__(self) -> None:
        self.uso = {"entrada": 0, "salida": 0, "cache_escritura": 0, "cache_lectura": 0}
        self.intentos = 0

    def sumar(self, paso: str, persona: str, intento: int, usage) -> dict:
        uso = {"entrada": usage.input_tokens or 0, "salida": usage.output_tokens or 0,
               "cache_escritura": usage.cache_creation_input_tokens or 0,
               "cache_lectura": usage.cache_read_input_tokens or 0}
        for k, v in uso.items():
            self.uso[k] += v
        self.intentos += 1
        with self._cerrojo:
            SALIDA.mkdir(exist_ok=True)
            with open(REGISTRO, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), "paso": paso, "persona": persona,
                                     "intento": intento, **uso, "dolares": round(_llm().coste_de(uso), 6)},
                                    ensure_ascii=False) + "\n")
        return uso


def preguntar(sala: Sala, foto: dict, texto_sistema: str | None = None, en_directo=None) -> Resultado:
    """Una decisión de Claude para una foto, validada. Lanza SinCredenciales si no hay forma de llamar."""
    llm = _llm()
    cuenta = Cuenta()
    t0 = time.perf_counter()
    d, errs = llm.pedir(cuenta, "aviso", foto["lector"]["id"], texto_sistema or sistema(sala), usuario(sala, foto),
                    Decision, comprobar=lambda x: errores(sala, foto, x), esfuerzo=ESFUERZO, cache=True,
                    en_directo=en_directo)
    seg = round(time.perf_counter() - t0, 2)
    return Resultado(d.model_dump() if d else None, "directo", errs, seg, round(llm.coste_de(cuenta.uso), 5),
                     {**cuenta.uso, "intentos": cuenta.intentos})


# --- La grabación de la noche simulada ---

class Grabacion:
    """Lo que decidió Claude en cada disparo de la noche simulada, por la clave de su foto."""

    def __init__(self, ruta: Path = GRABACION):
        self.ruta = ruta
        datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
        self.meta = {k: v for k, v in datos.items() if k != "avisos"}
        self.por_clave = {a["clave"]: a for a in datos.get("avisos", [])}

    def buscar(self, aviso: Aviso) -> Resultado | None:
        a = self.por_clave.get(aviso.clave)
        if not a:
            return None
        r = a["resultado"]
        return Resultado(r["decision"], "grabado", r.get("errores", []), r.get("segundos"), r.get("dolares"), r.get("uso"))


def guardar_grabacion(avisos: list[Aviso], sala: Sala, ruta: Path = GRABACION, extra: dict | None = None) -> dict:
    filas = []
    for a in avisos:
        r = a.resultado
        filas.append({"clave": a.clave, "t": a.t, "minuto": a.foto["minuto"], "para": a.para,
                      "foto": a.foto, "resultado": {"decision": r.decision if r else None,
                                                    "errores": r.errores if r else ["sin respuesta"],
                                                    "segundos": r.segundos if r else None,
                                                    "dolares": r.dolares if r else None,
                                                    "uso": r.uso if r else None}})
    hechas = [f for f in filas if f["resultado"]["dolares"] is not None]
    datos = {
        "modelo": MODELO, "esfuerzo": ESFUERZO,
        "prompt": hash_prompt(sala),
        "disparos": len(filas),
        "avisos": filas,
        "resumen": {
            "avisa": sum(1 for f in filas if (f["resultado"]["decision"] or {}).get("avisar")),
            "no_avisa": sum(1 for f in filas if f["resultado"]["decision"] and not f["resultado"]["decision"]["avisar"]),
            "sin_decision": sum(1 for f in filas if not f["resultado"]["decision"]),
            "dolares": round(sum(f["resultado"]["dolares"] for f in hechas), 4),
            "dolares_por_disparo": round(sum(f["resultado"]["dolares"] for f in hechas) / max(1, len(hechas)), 4),
            "segundos_mediana": sorted(f["resultado"]["segundos"] for f in hechas)[len(hechas) // 2] if hechas else None,
        },
        **(extra or {}),
    }
    ruta.parent.mkdir(exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return datos


def hash_prompt(sala: Sala) -> str:
    import hashlib
    return hashlib.sha1(sistema(sala).encode("utf-8")).hexdigest()[:12]

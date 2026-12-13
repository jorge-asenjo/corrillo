"""Lo que tiene que ser exacto: quién queda fuera, el tope, los hechos y las cuentas.

Aquí no hay ninguna llamada a Claude.
"""
import json
import re
from collections import Counter
from pathlib import Path

from .esquemas import Candidato, Encuentro, Recomendacion
from .kit import Sala

TOPE = 6               # nadie sale recomendado a más de TOPE personas
POR_PERSONA = 5        # cada persona recibe como mucho 5
MAX_CANDIDATOS = 8     # los que devuelve Claude antes del tope
MINIMO_AGREGADO = 5    # al organizador, ninguna cifra de menos de 5 personas

Vistos = dict[str, dict[str, Encuentro]]


# --- Encuentros ---

def leer_encuentros(ruta: Path, sala: Sala) -> list[Encuentro]:
    """Valida el archivo y se queda con las parejas en las que los dos tienen nombre en la sala."""
    datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    encuentros = [Encuentro.model_validate(d) for d in datos]
    return [e for e in encuentros if e.a in sala.filas and e.b in sala.filas and e.a != e.b]


def vistos_por_persona(encuentros: list[Encuentro], sala: Sala) -> Vistos:
    vistos: Vistos = {pid: {} for pid in sala.ids}
    for e in encuentros:
        vistos[e.a][e.b] = e
        vistos[e.b][e.a] = e
    return vistos


# --- Quién queda fuera ---

def motivo_fuera(sala: Sala, vistos: Vistos, p: str, q: str) -> str | None:
    """Por qué q no puede salirle a p. None si puede."""
    if p == q:
        return "misma persona"
    if q in sala.conoce[p]:
        return "ya se conocen"
    if q in vistos[p]:
        return "ya coincidieron"
    # Discreción, en los dos sentidos: quien busca cambio no recibe a nadie de su empresa actual
    # y tampoco le sale a nadie de su empresa actual.
    if (sala.discreto(p) or sala.discreto(q)) and sala.actuales(p) & sala.actuales(q):
        return "discreción"
    return None


def elegibles(sala: Sala, vistos: Vistos, p: str) -> list[str]:
    return [q for q in sala.ids if motivo_fuera(sala, vistos, p, q) is None]


def en_comun(sala: Sala, p: str, q: str) -> list[str]:
    """Conocidos de los dos en la sala. A quien es discreto no se le propone como puente un compañero de empresa."""
    comunes = sala.conoce[p] & sala.conoce[q]
    if sala.discreto(p):
        comunes = {c for c in comunes if not (sala.actuales(c) & sala.actuales(p))}
    return sorted(comunes)


# --- Hechos comprobados de una pareja (se los pasamos a Claude ya calculados) ---

ABIERTO = "9999-12"    # etapa sin fecha de fin


def _mes(texto: str, abierto: str) -> str:
    return texto or abierto


def hechos(sala: Sala, p: str, q: str) -> list[str]:
    """Frases exactas sobre q vistas desde p (la persona lectora)."""
    salida = []
    quien = sala.pila(q)
    for e in sala.objetivo(p):
        etapas = [x for x in sala.etapas[q] if x["empresa_id"] == e]
        if etapas:
            ahora = any(x["actual"] == "Sí" for x in etapas)
            salida.append(
                f"{quien} {'está ahora' if ahora else 'estuvo'} en {sala.empresas[e]} "
                f"({etapas[-1]['puesto']}), empresa que la persona lectora tiene en su lista (P26)."
            )
    for e in sala.objetivo(q):
        etapas = [x for x in sala.etapas[p] if x["empresa_id"] == e]
        if etapas:
            ahora = any(x["actual"] == "Sí" for x in etapas)
            salida.append(
                f"La persona lectora {'está ahora' if ahora else 'estuvo'} en {sala.empresas[e]}, "
                f"empresa que {quien} tiene en su lista (P26)."
            )
    solapes: dict[str, tuple[str, str]] = {}      # empresa -> (desde, hasta), juntando etapas
    for x in sala.etapas[p]:
        for y in sala.etapas[q]:
            if not x["empresa_id"] or x["empresa_id"] != y["empresa_id"]:
                continue
            desde = max(x["inicio"], y["inicio"])
            hasta = min(_mes(x["fin"], ABIERTO), _mes(y["fin"], ABIERTO))
            if desde <= hasta:
                previo = solapes.get(x["empresa"], (desde, hasta))
                solapes[x["empresa"]] = (min(previo[0], desde), max(previo[1], hasta))
    for empresa, (desde, hasta) in solapes.items():
        tramo = f"desde {desde}" if hasta == ABIERTO else f"entre {desde} y {hasta}"
        salida.append(f"Trabajaron a la vez en {empresa} ({tramo}) y no consta que se conozcan.")
    comunes = en_comun(sala, p, q)
    if comunes:
        salida.append("Conocidos en común en la sala: " + ", ".join(sala.pila(c) for c in comunes) + ".")
    return salida


# --- Validación de lo que devuelve Claude (más allá del esquema) ---

LARGO_MAX = 320
_ID = re.compile(r"\b[RE]\d{3}\b")
# Lo que no se dice de una persona discreta a un tercero.
_DELATA = re.compile(
    r"busca(?:ndo|r)?\s+(?:un\s+|otro\s+|nuevo\s+)?(?:cambio|trabajo|empleo|salida)"
    r"|cambi(?:ar|o)\s+de\s+(?:trabajo|empresa|empleo|sector)"
    r"|(?:dejar|irse\s+de|salir\s+de|marcharse\s+de)\s+(?:su|la|el)\s+\w+"
    r"|quiere\s+(?:irse|salir|cambiar|dejar)"
    r"|en\s+búsqueda|búsqueda\s+(?:activa|de\s+empleo)|open\s+to\s+work",
    re.IGNORECASE,
)


def errores_texto(campo: str, texto: str) -> list[str]:
    fallos = []
    if not texto.strip():
        fallos.append(f"{campo}: vacío")
    if len(texto) > LARGO_MAX:
        fallos.append(f"{campo}: {len(texto)} caracteres, máximo {LARGO_MAX}")
    if "\n" in texto:
        fallos.append(f"{campo}: tiene saltos de línea")
    if _ID.search(texto):
        fallos.append(f"{campo}: contiene un identificador interno (R000 o E000); usa nombres")
    return fallos


def errores_candidatos(sala: Sala, posibles: list[str], candidatos: list[Candidato]) -> list[str]:
    fallos = []
    if not candidatos and posibles:
        fallos.append("la lista está vacía y hay candidatos posibles")
    if len(candidatos) > MAX_CANDIDATOS:
        fallos.append(f"hay {len(candidatos)} candidatos, máximo {MAX_CANDIDATOS}")
    ids = [c.persona for c in candidatos]
    for repetido in sorted({i for i in ids if ids.count(i) > 1}):
        fallos.append(f"{repetido} está repetido")
    for c in candidatos:
        if c.persona not in posibles:
            fallos.append(f"{c.persona} no está entre los candidatos posibles")
            continue
        for campo in ("tiene_lo_que_buscas", "le_aportas", "te_contestaria", "como_empezar"):
            texto = getattr(c, campo)
            fallos += [f"{c.persona}.{f}" for f in errores_texto(campo, texto)]
            if sala.discreto(c.persona) and _DELATA.search(texto):
                fallos.append(
                    f"{c.persona}.{campo}: {sala.pila(c.persona)} es una persona discreta y el texto "
                    f"da a entender que busca cambio («{_DELATA.search(texto).group(0)}»)"
                )
    return fallos


# --- El tope ---

def aplicar_tope(
    sala: Sala,
    candidatos: dict[str, list[Candidato]],
    tope: int = TOPE,
    por_persona: int = POR_PERSONA,
) -> list[Recomendacion]:
    """Reparte por rondas: primero el primer candidato de cada uno, luego el segundo...

    Dentro de una ronda pasan antes los encajes fuertes y los mutuos. Las de fuerza «baja» no se enseñan.
    """
    orden = {"alta": 0, "media": 1}
    veces: Counter[str] = Counter()
    elegidos: dict[str, list[Candidato]] = {p: [] for p in candidatos}
    for ronda in range(MAX_CANDIDATOS):
        turno = [
            (p, lista[ronda]) for p, lista in candidatos.items()
            if len(lista) > ronda and lista[ronda].fuerza in orden
        ]
        turno.sort(key=lambda t: (orden[t[1].fuerza], not t[1].mutuo, t[0]))
        for p, c in turno:
            if len(elegidos[p]) < por_persona and veces[c.persona] < tope:
                elegidos[p].append(c)
                veces[c.persona] += 1
    salida = []
    for p in sorted(elegidos):
        for puesto, c in enumerate(elegidos[p], start=1):
            salida.append(Recomendacion(
                para=p, persona=c.persona, puesto=puesto,
                tiene_lo_que_buscas=c.tiene_lo_que_buscas, le_aportas=c.le_aportas,
                te_contestaria=c.te_contestaria, en_comun=en_comun(sala, p, c.persona),
                como_empezar=c.como_empezar,
            ))
    return salida


# --- Comprobación final de las reglas sobre lo guardado ---

def incumplimientos(sala: Sala, vistos: Vistos, recomendaciones: list[Recomendacion], tope: int = TOPE) -> list[str]:
    fallos = []
    for r in recomendaciones:
        motivo = motivo_fuera(sala, vistos, r.para, r.persona)
        if motivo:
            fallos.append(f"{r.para} recibe a {r.persona}: {motivo}")
    for persona, n in Counter(r.persona for r in recomendaciones).items():
        if n > tope:
            fallos.append(f"{persona} sale recomendada a {n} personas (tope {tope})")
    for para, n in Counter(r.para for r in recomendaciones).items():
        if n > POR_PERSONA:
            fallos.append(f"{para} recibe {n} recomendaciones (máximo {POR_PERSONA})")
    return fallos


# --- Las cuentas del informe del organizador ---

def agregado(n: int, total: int) -> str:
    """Una cifra de personas, sin bajar de 5 por arriba ni por abajo."""
    if 0 < n < MINIMO_AGREGADO:
        return f"menos de {MINIMO_AGREGADO}"
    if 0 < total - n < MINIMO_AGREGADO:
        return f"más de {total - MINIMO_AGREGADO} de {total}"
    return f"{n} de {total}"


VALOR = Path(__file__).resolve().parents[1] / "simulador" / "salida" / "valor.json"


def leer_valor(ruta: Path = VALOR) -> dict:
    """Las conversaciones que valían la pena según Claude antes del evento (vacío si no están)."""
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def cifras_valor(sala: Sala, vistos: Vistos, recomendaciones: list[Recomendacion], valor: dict) -> dict[str, str]:
    """El número del organizador, con los encuentros de esta noche: cuántas de las conversaciones que
    valían la pena pasaron, quién se fue sin ninguna y cuántas de las que no pasaron se recuperan en el
    «te faltó conocer» (app/motor/lazo.py). «Pasó» se vuelve a mirar aquí con vistos, no se copia."""
    from . import lazo
    pares = [{**p, "paso": p["b"] in vistos[p["a"]]} for p in valor.get("pares", [])
             if p["a"] in sala.filas and p["b"] in sala.filas]
    if not pares:
        return {}
    l = lazo.calcular({"pares": pares}, [r.model_dump() for r in recomendaciones])
    con_alguna = {x for p in pares if p["paso"] for x in (p["a"], p["b"])}
    total = len(sala.ids)
    return {
        "Conversaciones que valían la pena (marcadas por Claude antes del evento) y pasaron (60 s o más en un corrillo)": (
            f"{l['pasaron']} de {l['valian']}"),
        "Personas que se fueron sin ninguna de las conversaciones que valían la pena (contadas las que no tenían ninguna)": agregado(
            total - len(con_alguna), total),
        "De las conversaciones que valían la pena y no pasaron, las que están en el «te faltó conocer» "
        "de alguno de los dos": f"{l['recuperadas']} de {l['no_pasaron']}",
    }


# La leen «Comparar ediciones» (servidor.py) y las ideas del organizador con /tiempo de coincidencia.*conocidos/i.
TIEMPO_CON_CONOCIDOS = ("Parte del tiempo de coincidencia que fue con conocidos, según los encuentros que detectó la "
                        "cámara (se queda corta: cuenta de más a desconocidos del corrillo de al lado)")


def cifras_informe(
    sala: Sala, encuentros: list[Encuentro], vistos: Vistos, recomendaciones: list[Recomendacion],
    valor: dict | None = None,
) -> dict[str, str]:
    """Lo que el informe da al organizador (y lo único que Claude puede citar en sus líneas).

    Primero, el número de la pantalla del organizador (cifras_valor), para que el texto diga lo mismo.

    Todo sale de los encuentros que detectó la cámara. Lo que el detector se inventa casi siempre es un
    desconocido del corrillo de al lado (app/simulador/NOTAS.md, punto 2), así que exagera lo nuevo:
    - el tiempo con conocidos sale bajo (35 % con el detector, 54 % en la verdad del simulador): va,
      porque lo leen «Comparar ediciones» y las ideas del organizador, pero su etiqueta dice que es lo
      que midió la cámara y que se queda corta;
    - «3 o más personas nuevas» (48 de 48) no va: dice que la mezcla fue mejor de lo que fue;
    - va la que menos se desvía: de las parejas que ya se conocían, cuántas coincidieron (92 de 144 con
      el detector, 105 en la verdad).
    """
    total = len(sala.ids)
    conocidas = [e for e in encuentros if e.b in sala.conoce[e.a]]
    nuevas = [e for e in encuentros if e.b not in sala.conoce[e.a]]
    conocidas_en_sala = sum(len(sala.conoce[p]) for p in sala.ids) // 2
    seg_conocidas = sum(e.segundos for e in conocidas)
    seg_total = sum(e.segundos for e in encuentros)
    nuevos_por_persona = {p: sum(1 for q in vistos[p] if q not in sala.conoce[p]) for p in sala.ids}

    # Alguien de una empresa de su P26 en la sala, sin conocerlo
    con_objetivo, lo_vieron = 0, 0
    for p in sala.ids:
        dentro = [
            q for q in sala.ids
            if q != p and q not in sala.conoce[p] and set(sala.objetivo(p)) & set(sala.historial(q))
        ]
        if dentro:
            con_objetivo += 1
            lo_vieron += any(q in vistos[p] for q in dentro)

    por_persona = Counter(r.para for r in recomendaciones)
    pares = {(r.para, r.persona) for r in recomendaciones}
    mutuas = sum(1 for a, b in pares if a < b and (b, a) in pares)

    cifras = {
        "Asistentes": str(total),
        **cifras_valor(sala, vistos, recomendaciones, leer_valor() if valor is None else valor),
        "Parejas que coincidieron un minuto o más": str(len(encuentros)),
        "Parejas que ya se conocían antes del evento y coincidieron": f"{len(conocidas)} de {conocidas_en_sala}",
        "Parejas nuevas": str(len(nuevas)),
        TIEMPO_CON_CONOCIDOS: f"{round(100 * seg_conocidas / seg_total)} %" if seg_total else "sin datos",
        "Personas que no coincidieron con nadie nuevo": agregado(
            sum(1 for n in nuevos_por_persona.values() if n == 0), total),
        "Personas que tenían en la sala a alguien de una empresa donde quieren entrar, sin conocerlo": agregado(
            con_objetivo, total),
        "De esas, las que coincidieron con esa persona": agregado(lo_vieron, con_objetivo),
        "Recomendaciones de «te faltó conocer» en total": str(len(recomendaciones)),
        "Personas que recibieron alguna recomendación": agregado(len(por_persona), total),
        f"Personas que recibieron 4 o {POR_PERSONA} recomendaciones (el máximo es {POR_PERSONA})": agregado(
            sum(1 for n in por_persona.values() if n >= 4), total),
        "Parejas en las que la recomendación va en los dos sentidos": str(mutuas),
    }
    objetivos = Counter(o for p in sala.ids for o in sala.busca(p))
    for objetivo, n in objetivos.most_common():
        if n >= MINIMO_AGREGADO:
            cifras[f"Venían a: {objetivo.lower()}"] = f"{n} de {total}"
    return cifras

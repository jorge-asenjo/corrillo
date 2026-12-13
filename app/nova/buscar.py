"""Lo que no estaba en la sala, en Nova: Claude decide a quién buscar, Nova Recruiter lo busca
por su MCP, y Claude elige a los tres que mejor encajan y dice por qué.

    .venv\\Scripts\\python -m app.nova.buscar R066 R051
    .venv\\Scripts\\python -m app.nova.buscar --todas      (las 48, con 4 hilos)

Solo se usan las herramientas de búsqueda de Nova: nada de listas, campañas ni mensajes.
Guarda el resultado en app/motor/salida/nova_<id>.json, que es lo que enseña el móvil.

Claude sabe quién había en la sala (con quién coincidió y a quién le faltó conocer), para que
Nova busque lo que de verdad faltó y no contradiga lo que el móvil enseña justo encima. Las dos
llamadas pasan por app/motor/llm.pedir: validación, reintento y coste en llamadas.jsonl.
"""
from __future__ import annotations

import json
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pydantic import BaseModel

from app.motor.llm import Cuenta, pedir
from app.nova.mcp import Nova

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "app" / "motor" / "salida"
KIT = RAIZ / "kit" / "json"


class Encargo(BaseModel):
    pedido_a_nova: str    # en inglés, una frase: puestos y ciudad
    falto: str            # en español, una frase: lo que vino a buscar y no había en la sala


class Elegido(BaseModel):
    profile_id: str
    por_que: str


class Eleccion(BaseModel):
    elegidos: list[Elegido]


ENCARGO = """Trabajas para Vision Network, que mide los encuentros de un evento de networking sin caras ni audio.
Te paso lo que un asistente vino a buscar y quién había en la sala esa noche: con quién coincidió
(«con_quien_coincidio») y a quién le faltó conocer («en_la_sala_te_falto_conocer»). A estos últimos ya se los
recomienda Vision Network en su móvil, justo encima de lo que escribas tú.

Nova Recruiter es para lo que no estaba en la sala. Devuelve:
- pedido_a_nova: una frase corta en inglés para el buscador de Nova Recruiter con los puestos que buscaba y su
  ciudad, p. ej. «Psychiatrists or pediatricians in Madrid». Solo puestos y ciudad: ni años, ni sector, ni
  palabras clave. Como mucho tres puestos, los más importantes para lo que busca y que nadie de la sala cubría.
  Si alguien de la sala ya tenía un puesto que busca, no lo pidas.
- falto: una frase de menos de 20 palabras, hablándole de tú, con lo que vino a buscar y no había en la sala.
  No digas que no había nadie de un tipo si en «con_quien_coincidio» o en «en_la_sala_te_falto_conocer» hay alguien
  así. Si lo había, nómbralo por su nombre de pila y di lo que faltó además. Sin adornos ni exclamaciones."""

ELECCION = """De estos perfiles de Nova Recruiter, elige los 3 que mejor encajan con lo que el asistente vino a
buscar y no había en la sala. Para cada uno, «por_que»: una frase de menos de 18 palabras, en español, hablándole
de tú al asistente, concreta (puesto, sitio o experiencia que le sirve). Sin adornos."""

PASO = "nova"
HILOS = 4


def _leer(ruta: Path) -> list[dict]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _persona(pid: str) -> dict:
    perfiles = {p["id"]: p for p in _leer(SALIDA / "perfiles.json")}
    respuestas = {r["id"]: r for r in _leer(KIT / "respuestas.json")}
    resumenes = {r["persona"]: r for r in _leer(SALIDA / "resumenes.json")}
    recs = sorted((r for r in _leer(SALIDA / "recomendaciones.json") if r["para"] == pid), key=lambda r: r["puesto"])
    p, r, s = perfiles[pid], respuestas[pid], resumenes.get(pid, {})
    return {
        "nombre": p["nombre"], "rol": p["rol"], "area": p["area"], "ciudad": r.get("ciudad", ""),
        "vino_a_buscar": p["busca_texto"], "objetivos": p["busca"],
        "lo_que_paso_en_la_sala": s.get("frase", ""),
        "con_quien_coincidio": [{"nombre": c["nombre"], "rol": c["rol"], "minutos": c["minutos"]}
                                for c in s.get("coincidiste", [])],
        "en_la_sala_te_falto_conocer": [
            {"nombre": perfiles.get(x["persona"], {}).get("nombre", x["persona"]),
             "rol": perfiles.get(x["persona"], {}).get("rol", ""),
             "tiene_lo_que_buscas": x.get("tiene_lo_que_buscas", "")} for x in recs],
    }


def _clave(nombre: str) -> str:
    """«Andrés V.» y «andres v» dan lo mismo: sin tildes, sin puntos y en minúsculas."""
    sin_tildes = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.replace(".", " ").lower().split())


def en_la_sala(datos: dict) -> set[str]:
    """Los nombres de quien ya estaba en la sala para este asistente (coincidió o le faltó conocer)."""
    return {_clave(x["nombre"]) for x in datos["con_quien_coincidio"] + datos["en_la_sala_te_falto_conocer"]}


def _claude(cuenta: Cuenta, pid: str, sistema: str, datos: dict, esquema: type[BaseModel], comprobar=None):
    """Por la tubería común: salida estructurada, comprobación, reintento y coste apuntado."""
    objeto, errores = pedir(cuenta, PASO, pid, sistema, json.dumps(datos, ensure_ascii=False), esquema,
                            comprobar, esfuerzo="low")
    if objeto is None:
        raise RuntimeError(f"Claude no dio una respuesta válida para {pid}: {'; '.join(errores)}")
    return objeto


def comprobar_encargo(e: Encargo) -> list[str]:
    fallos = []
    if not e.pedido_a_nova.strip():
        fallos.append("pedido_a_nova está vacío")
    if not e.falto.strip():
        fallos.append("falto está vacío")
    elif len(e.falto.split()) > 24:
        fallos.append(f"falto tiene {len(e.falto.split())} palabras; el tope es 20")
    return fallos


def comprobar_eleccion(candidatos: list[dict]):
    ids = {c["profile_id"] for c in candidatos}
    cuantos = min(3, len(candidatos))

    def comprobar(e: Eleccion) -> list[str]:
        elegidos = [x.profile_id for x in e.elegidos]
        fallos = [f"{x} no está entre los perfiles que te he pasado" for x in elegidos if x not in ids]
        if len(set(elegidos)) != len(elegidos):
            fallos.append("hay un perfil repetido")
        if len(set(elegidos) & ids) < cuantos:
            fallos.append(f"tienen que ser {cuantos} perfiles distintos de la lista")
        fallos += [f"falta el por qué de {x.profile_id}" for x in e.elegidos if not x.por_que.strip()]
        return fallos
    return comprobar


def _criterios_limpios(c: dict) -> dict:
    """De lo que propone el agente de Nova, solo puestos y ubicación."""
    g = c.get("general", {})
    locs = [x if isinstance(x, dict) else {"value": x} for x in g.get("locations", [])]
    return {"general": {"locations": locs, "locationRadius": g.get("locationRadius", {"radiusKm": 50})},
            "roles": {"roles": c.get("roles", {}).get("roles", [])},
            "companies": {}, "languages": {}, "educations": {}}


def _ejecutar(nova: Nova, search_id, intentos: int = 3) -> dict:
    """search_execute, con otra oportunidad si a Nova se le acaba el tiempo («timed out» o «timeout of
    30000ms exceeded»; pasa con varias búsquedas a la vez o con staging cargado)."""
    for intento in range(intentos):
        try:
            return nova.herramienta("search_execute", searchId=search_id, limit=15)
        except RuntimeError as e:
            agotado = any(x in str(e).lower() for x in ("timed out", "timeout"))
            if not agotado or intento == intentos - 1:
                raise
            time.sleep(10 * (intento + 1))
    raise AssertionError("inalcanzable")


def buscar(pid: str, guardar: bool = True) -> dict:
    inicio = time.time()
    cuenta = Cuenta()
    datos = _persona(pid)
    encargo = _claude(cuenta, pid, ENCARGO, datos, Encargo, comprobar_encargo)

    nova = Nova()
    agente = nova.herramienta("agent_search_criteria", message=encargo.pedido_a_nova)
    criterios = _criterios_limpios(agente["criteria"])
    titulo = agente["criteria"].get("general", {}).get("searchName", encargo.pedido_a_nova)[:80]
    nova.herramienta("search_update", searchId=agente["searchId"], title=f"Vision Network · {titulo}",
                     searchCriteria=criterios)
    hallado = _ejecutar(nova, agente["searchId"])
    candidatos = [{"profile_id": str(p["profileId"]), "nombre": p["fullName"], "puesto": p.get("title", ""),
                   "titular": p.get("headline", ""), "ciudad": p.get("location", ""),
                   "empresa": (p.get("latestExperience") or {}).get("company", ""),
                   "anos": p.get("totalYearsOfExperience"), "encaje": p.get("matchPercentage")}
                  for p in hallado.get("data", [])]
    sala = en_la_sala(datos)
    candidatos = [c for c in candidatos if _clave(c["nombre"]) not in sala]   # quien estaba ya sale arriba

    elegidos = []
    if candidatos:
        eleccion = _claude(cuenta, pid, ELECCION, {"asistente": datos, "perfiles": candidatos}, Eleccion,
                           comprobar_eleccion(candidatos))
        por_id = {c["profile_id"]: c for c in candidatos}
        elegidos = [{**{k: por_id[e.profile_id][k] for k in ("nombre", "puesto", "empresa", "ciudad")},
                     "por_que": e.por_que} for e in eleccion.elegidos if e.profile_id in por_id][:3]

    uso = cuenta.resumen()["pasos"].get(PASO, {})
    res = {"persona": pid, "falto": encargo.falto, "pedido_a_nova": encargo.pedido_a_nova,
           "total": hallado.get("search", {}).get("totalResults", len(candidatos)),
           "perfiles": elegidos, "search_id": agente["searchId"], "criterios": criterios,
           "segundos": round(time.time() - inicio), "uso": uso, "dolares": uso.get("dolares", 0.0)}
    if guardar:
        (SALIDA / f"nova_{pid}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def todas() -> list[str]:
    return [r["persona"] for r in _leer(SALIDA / "resumenes.json")]


def _una(pid: str) -> tuple[str, dict | None, str]:
    try:
        return pid, buscar(pid), ""
    except Exception as e:  # una que falle no para las demás: se queda su búsqueda anterior
        return pid, None, f"{type(e).__name__}: {e}"[:300]


if __name__ == "__main__":
    args = sys.argv[1:] or ["R066"]
    ids = todas() if args == ["--todas"] else args
    if len(ids) == 1:
        print(json.dumps(buscar(ids[0]), ensure_ascii=False, indent=1))
        sys.exit(0)
    gastado, fallidas = 0.0, []
    with ThreadPoolExecutor(HILOS) as hilos:
        for pid, res, error in hilos.map(_una, ids):
            if res is None:
                fallidas.append(pid)
                print(f"{pid}  FALLA  {error}", flush=True)
                continue
            gastado += res["dolares"]
            print(f"{pid}  {res['dolares']:.3f} $  {res['segundos']} s  {res['falto']}", flush=True)
    print(f"\n{len(ids) - len(fallidas)} de {len(ids)} buscadas. Claude: {gastado:.2f} $."
          + (f" Fallan: {', '.join(fallidas)}" if fallidas else ""))
    sys.exit(1 if fallidas else 0)

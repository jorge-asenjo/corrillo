"""Lo que no estaba en la sala, en Nova: Claude decide a quién buscar, Nova Recruiter lo busca
por su MCP, y Claude elige a los tres que mejor encajan y dice por qué.

    .venv\\Scripts\\python -m app.nova.buscar R066

Solo se usan las herramientas de búsqueda de Nova: nada de listas, campañas ni mensajes.
Guarda el resultado en app/motor/salida/nova_<id>.json, que es lo que enseña el móvil.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import anthropic
from pydantic import BaseModel

from app.motor.llm import MODELO, cliente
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
Te paso lo que un asistente vino a buscar y con quién coincidió de verdad esa noche.

Devuelve:
- pedido_a_nova: una frase corta en inglés para el buscador de Nova Recruiter con los puestos que buscaba y su
  ciudad, p. ej. «Psychiatrists or pediatricians in Madrid». Solo puestos y ciudad: ni años, ni sector, ni
  palabras clave. Como mucho tres puestos, los más importantes para lo que busca.
- falto: una frase de menos de 20 palabras, hablándole de tú, con lo que vino a buscar y no encontró en la sala.
  Sin adornos ni exclamaciones."""

ELECCION = """De estos perfiles de Nova Recruiter, elige los 3 que mejor encajan con lo que el asistente vino a
buscar. Para cada uno, «por_que»: una frase de menos de 18 palabras, en español, hablándole de tú al asistente,
concreta (puesto, sitio o experiencia que le sirve). Sin adornos."""


def _persona(pid: str) -> dict:
    perfiles = {p["id"]: p for p in json.loads((SALIDA / "perfiles.json").read_text(encoding="utf-8"))}
    respuestas = {r["id"]: r for r in json.loads((KIT / "respuestas.json").read_text(encoding="utf-8"))}
    resumenes = {r["persona"]: r for r in json.loads((SALIDA / "resumenes.json").read_text(encoding="utf-8"))}
    p, r, s = perfiles[pid], respuestas[pid], resumenes.get(pid, {})
    return {
        "nombre": p["nombre"], "rol": p["rol"], "area": p["area"], "ciudad": r.get("ciudad", ""),
        "vino_a_buscar": p["busca_texto"], "objetivos": p["busca"],
        "lo_que_paso_en_la_sala": s.get("frase", ""),
        "con_quien_coincidio": [f'{c["rol"]} ({c["minutos"]} min)' for c in s.get("coincidiste", [])[:12]],
    }


def _claude(sistema: str, datos: dict, esquema: type[BaseModel]) -> tuple[BaseModel, dict]:
    resp = cliente().messages.create(
        model=MODELO, max_tokens=4000, system=sistema,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": anthropic.transform_schema(esquema)}},
        messages=[{"role": "user", "content": json.dumps(datos, ensure_ascii=False)}],
    )
    if resp.stop_reason == "refusal":
        raise RuntimeError(f"Claude no lo hizo: {resp.stop_details}")
    texto = next(b.text for b in resp.content if b.type == "text")
    return esquema.model_validate_json(texto), {"entrada": resp.usage.input_tokens, "salida": resp.usage.output_tokens}


def _criterios_limpios(c: dict) -> dict:
    """De lo que propone el agente de Nova, solo puestos y ubicación."""
    g = c.get("general", {})
    locs = [x if isinstance(x, dict) else {"value": x} for x in g.get("locations", [])]
    return {"general": {"locations": locs, "locationRadius": g.get("locationRadius", {"radiusKm": 50})},
            "roles": {"roles": c.get("roles", {}).get("roles", [])},
            "companies": {}, "languages": {}, "educations": {}}


def buscar(pid: str) -> dict:
    inicio = time.time()
    datos = _persona(pid)
    encargo, uso1 = _claude(ENCARGO, datos, Encargo)

    nova = Nova()
    agente = nova.herramienta("agent_search_criteria", message=encargo.pedido_a_nova)
    criterios = _criterios_limpios(agente["criteria"])
    titulo = agente["criteria"].get("general", {}).get("searchName", encargo.pedido_a_nova)[:80]
    nova.herramienta("search_update", searchId=agente["searchId"], title=f"Vision Network · {titulo}",
                     searchCriteria=criterios)
    hallado = nova.herramienta("search_execute", searchId=agente["searchId"], limit=15)
    candidatos = [{"profile_id": p["profileId"], "nombre": p["fullName"], "puesto": p.get("title", ""),
                   "titular": p.get("headline", ""), "ciudad": p.get("location", ""),
                   "empresa": (p.get("latestExperience") or {}).get("company", ""),
                   "anos": p.get("totalYearsOfExperience"), "encaje": p.get("matchPercentage")}
                  for p in hallado.get("data", [])]

    elegidos, uso2 = [], {}
    if candidatos:
        eleccion, uso2 = _claude(ELECCION, {"asistente": datos, "perfiles": candidatos}, Eleccion)
        por_id = {c["profile_id"]: c for c in candidatos}
        elegidos = [{**{k: por_id[e.profile_id][k] for k in ("nombre", "puesto", "empresa", "ciudad")},
                     "por_que": e.por_que} for e in eleccion.elegidos if e.profile_id in por_id][:3]

    res = {"persona": pid, "falto": encargo.falto, "pedido_a_nova": encargo.pedido_a_nova,
           "total": hallado.get("search", {}).get("totalResults", len(candidatos)),
           "perfiles": elegidos, "search_id": agente["searchId"], "criterios": criterios,
           "segundos": round(time.time() - inicio), "uso": [uso1, uso2]}
    (SALIDA / f"nova_{pid}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    print(json.dumps(buscar(sys.argv[1] if len(sys.argv) > 1 else "R066"), ensure_ascii=False, indent=1))

"""El lazo entre las dos piezas de Claude: la lista de antes del evento y el «te faltó conocer».

Antes del evento, Claude lee las inscripciones y decide qué conversaciones valen la pena
(app/motor/valor.py → app/simulador/salida/valor.json). Al acabar, el motor da a cada uno su
«te faltó conocer» con lo que vio la cámara (recomendaciones.json). Las dos piezas no se ven:
la segunda no sabe qué dijo la primera. Aquí se cruzan, sin llamar a Claude:

- de las conversaciones que valían la pena y no pasaron, cuántas están en el «te faltó conocer»
  de alguno de los dos (las que se recuperan) y, las que no, por qué se quedaron fuera;
- qué recomendaciones estaban ya en la lista de antes (en el móvil salen marcadas y primero).

Una conversación es una pareja sin orden, como en valor.json: vale si vale para uno de los dos,
y se recupera si a cualquiera de los dos le sale el otro.

    python -m app.motor.lazo           # las cifras de toda la sala, sin nombres
    python -m app.motor.lazo R066      # y las de una persona
"""
import json
import sys
from collections import Counter
from pathlib import Path

from .reglas import POR_PERSONA, TOPE as TOPE_N, leer_valor

SALIDA = Path(__file__).resolve().parent / "salida"

# Por qué una conversación que valía la pena y no pasó no está en ningún «te faltó conocer».
TOPE = f"la quitó el tope ({TOPE_N} por persona recomendada, {POR_PERSONA} por lista)"
FLOJA = "Claude la vio floja al cruzarla con la noche"
NO_PROPUESTA = "Claude no la propuso"


def _pareja(a: str, b: str) -> frozenset[str]:
    return frozenset((a, b))


def leer(nombre: str, defecto):
    ruta = SALIDA / nombre
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def entradas() -> tuple[dict, list[dict], dict[str, list[dict]]]:
    """valor.json, recomendaciones.json y los candidatos de Claude antes del tope."""
    return leer_valor(), leer("recomendaciones.json", []), leer("candidatos.json", {}).get("personas", {})


def por_que_fuera(par: dict, candidatos: dict[str, list[dict]]) -> str:
    """Una conversación que valía la pena, no pasó y no le salió a ninguno de los dos: por qué."""
    fuerzas = [c["fuerza"] for x, y in ((par["a"], par["b"]), (par["b"], par["a"]))
               for c in candidatos.get(x, []) if c["persona"] == y]
    if any(f in ("alta", "media") for f in fuerzas):
        return TOPE
    if fuerzas:
        return FLOJA
    return NO_PROPUESTA


def calcular(valor: dict, recomendaciones: list[dict], candidatos: dict[str, list[dict]] | None = None) -> dict:
    """Las cifras del lazo para toda la sala. Solo cuentas, sin nombres ni ids."""
    pares = {_pareja(p["a"], p["b"]): p for p in valor.get("pares", [])}
    recomendadas = {_pareja(r["para"], r["persona"]) for r in recomendaciones}
    no_pasaron = [p for p in pares.values() if not p.get("paso")]
    recuperadas = [p for p in no_pasaron if _pareja(p["a"], p["b"]) in recomendadas]
    fuera = [p for p in no_pasaron if _pareja(p["a"], p["b"]) not in recomendadas]
    en_lista = [r for r in recomendaciones if _pareja(r["para"], r["persona"]) in pares]
    # La lista de antes es por lectora: a quién le valía la pena (porque tiene la clave de esa persona).
    suyas = [r for r in en_lista if r["para"] in pares[_pareja(r["para"], r["persona"])].get("porque", {})]
    return {
        "valian": len(pares),
        "pasaron": len(pares) - len(no_pasaron),
        "no_pasaron": len(no_pasaron),
        "recuperadas": len(recuperadas),
        "pct_recuperadas": round(100 * len(recuperadas) / len(no_pasaron)) if no_pasaron else None,
        "sin_recuperar": len(fuera),
        "sin_recuperar_por": dict(Counter(por_que_fuera(p, candidatos or {}) for p in fuera).most_common()),
        "recomendaciones": len(recomendaciones),
        "recomendaciones_en_lista": len(en_lista),
        "recomendaciones_en_su_lista": len(suyas),
        # Una recomendación es de alguien con quien no coincidiste: ninguna puede ser de las que pasaron.
        "recomendadas_que_pasaron": sum(1 for p in pares.values() if p.get("paso")
                                        and _pareja(p["a"], p["b"]) in recomendadas),
    }


def de_persona(valor: dict, recomendaciones: list[dict], pid: str) -> dict:
    """Para el móvil de pid: qué personas de su «te faltó conocer» estaban en la lista de antes.

    «suya»: le valía la pena a pid; «del_otro»: solo a la otra persona. Va en el orden de los puestos.
    """
    pares = {_pareja(p["a"], p["b"]): p for p in valor.get("pares", [])}
    marcadas = []
    for r in sorted((r for r in recomendaciones if r["para"] == pid), key=lambda r: r["puesto"]):
        par = pares.get(_pareja(pid, r["persona"]))
        if par:
            marcadas.append({"persona": r["persona"], "suya": pid in par.get("porque", {}),
                             "motivos": par.get("motivos", [])})
    return {"persona": pid, "marcadas": marcadas}


def ordenar(recomendaciones: list[dict], marcadas: set[str]) -> list[dict]:
    """El orden del móvil: primero las que estaban en la lista de antes; dentro, el puesto de siempre."""
    return sorted(recomendaciones, key=lambda r: (r["persona"] not in marcadas, r["puesto"]))


def main() -> None:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    valor, recs, candidatos = entradas()
    c = calcular(valor, recs, candidatos)
    print(f"De las {c['valian']} conversaciones que valían la pena, pasaron {c['pasaron']}.")
    print(f"De las {c['no_pasaron']} que no pasaron, {c['recuperadas']} están en el «te faltó conocer» "
          f"de alguno de los dos ({c['pct_recuperadas']} %).")
    for motivo, n in c["sin_recuperar_por"].items():
        print(f"  Fuera, {n}: {motivo}.")
    print(f"De las {c['recomendaciones']} recomendaciones, {c['recomendaciones_en_lista']} estaban en la lista "
          f"de antes del evento ({c['recomendaciones_en_su_lista']} por la persona que la recibe).")
    if len(sys.argv) > 1:
        p = de_persona(valor, recs, sys.argv[1])
        print(f"{sys.argv[1]}: " + (", ".join(m["persona"] for m in p["marcadas"]) or "ninguna") + ".")


if __name__ == "__main__":
    main()

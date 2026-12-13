"""El número del organizador: conversaciones que valían la pena y cuántas pasaron.

Qué parejas valen lo decide Claude antes del evento (app/motor/valor.py): lee la inscripción de toda
la sala y, para cada persona, dice con cuáles de las que no conoce le vale la pena hablar, por qué
motivo y por qué. Una pareja vale si vale para uno de los dos. Los motivos son cinco:
- empresa objetivo: uno está o estuvo en una empresa a la que el otro quiere entrar (P26);
- trabajo: uno quiere cambiar de trabajo o de sector y el otro contrata en lo que busca (o al revés);
- entrevista: uno quiere preparar entrevistas y el otro está o estuvo dentro de donde quiere ir;
- mentoría: el otro ya hizo el camino que uno quiere hacer o domina lo que quiere aprender;
- negocio: clientes, pacientes, derivaciones, socios, proveedores, encargos o inversión.

Este script no llama a Claude: lee lo guardado en app/motor/salida/valor_claude.json. Lo exacto lo
pone el código: quién conoce ya a quién, quién asistió, el mínimo de 5 personas y las cuentas.
Cuenta como «pasó» si la pareja aparece en los encuentros (mismo corrillo un rato).

La versión anterior, con reglas fijas sobre las casillas, sigue aquí (--reglas): para comparar
(valor_comparar.py) y por si hay que volver a ella.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\valor.py            # con lo de Claude, escribe salida/valor.json
    .venv\\Scripts\\python.exe app\\simulador\\valor.py --reglas   # con las reglas fijas
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from kit import cargar

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
JUICIO = RAIZ / "app/motor/salida/valor_claude.json"
MINIMO_PERSONAS = 5

CONTRATA = {"Sí, ahora mismo", "Sí, en los próximos 6 meses"}
CAMBIO = {"Cambiar de trabajo", "Cambiar de sector"}
APRENDER = {"Encontrar mentor/a", "Aprender de gente de mi sector"}
NEGOCIO_BUSCA = {"Conseguir clientes", "Levantar inversión", "Encontrar cofundador/a o socios",
                 "Encontrar proveedores o partners"}
NEGOCIO_OFRECE = {"Invertir o asesorar a startups", "Dar trabajo o encargos"}


def personas(n: int) -> int | str:
    return n if n == 0 or n >= MINIMO_PERSONAS else f"menos de {MINIMO_PERSONAS}"


# --- Qué parejas valen: reglas fijas (la versión anterior) ---

def motivos(px: dict, py: dict, empresa_objetivo: bool) -> list[str]:
    m = set()
    if empresa_objetivo:
        m.add("empresa objetivo")
    for x, y in ((px, py), (py, px)):
        mismo_sector = x["area"] == y["area"]
        if CAMBIO & set(x["busca"]) and y["contrata"] in CONTRATA and mismo_sector:
            m.add("trabajo")
        if ("Preparar entrevistas con alguien de dentro" in x["busca"]
                and "Preparar entrevistas" in y["ofrece"] and mismo_sector):
            m.add("entrevista")
        if APRENDER & set(x["busca"]) and mismo_sector:
            m.add("mentoría")
        if NEGOCIO_BUSCA & set(x["busca"]) and NEGOCIO_OFRECE & set(y["ofrece"]):
            m.add("negocio")
    return sorted(m)


def pares_reglas(P: dict[str, dict], kit) -> list[dict]:
    obj = kit.parejas_empresa_objetivo()
    ids = sorted(P)
    pares = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if kit.se_conocen(a, b):
                continue
            m = motivos(P[a], P[b], frozenset((a, b)) in obj)
            if m:
                pares.append({"a": a, "b": b, "motivos": m})
    return pares


# --- Qué parejas valen: lo que decidió Claude antes del evento ---

class JuicioIncompleto(RuntimeError):
    pass


def leer_juicio(ruta: Path = JUICIO) -> dict:
    if not ruta.exists():
        raise JuicioIncompleto(f"No está {ruta}. Lánzalo con «python -m app.motor.valor» o usa --reglas.")
    return json.loads(ruta.read_text(encoding="utf-8"))


def pares_claude(ids: list[str], kit, juicio: dict) -> list[dict]:
    """Una pareja vale si a uno de los dos le vale la pena (nivel alta o media).

    motivos: los de los dos lados juntos. nivel: el más alto. porque: lo que dijo Claude, por lectora.
    """
    faltan = [p for p in ids if p not in juicio["personas"]]
    if faltan or juicio.get("marcas"):
        raise JuicioIncompleto(f"Faltan veredictos de {faltan or list(juicio['marcas'])}: "
                               "relanza «python -m app.motor.valor» o usa --reglas. No se rellena a mano.")
    vale = {}
    for lectora in ids:
        for v in juicio["personas"][lectora]["veredictos"]:
            if v["nivel"] != "no":
                vale[(lectora, v["persona"])] = v
    pares = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if kit.se_conocen(a, b):        # ya excluido antes de Claude; se vuelve a mirar aquí
                continue
            lados = {x: vale[(x, y)] for x, y in ((a, b), (b, a)) if (x, y) in vale}
            if not lados:
                continue
            pares.append({
                "a": a, "b": b,
                "motivos": sorted({m for v in lados.values() for m in v["motivos"]}),
                "nivel": "alta" if any(v["nivel"] == "alta" for v in lados.values()) else "media",
                "mutua": len(lados) == 2,
                "porque": {x: v["porque"] for x, v in lados.items()},
            })
    return pares


# --- Las cuentas (iguales para las dos versiones) ---

def calcular(perfiles: list[dict], encuentros: list[dict], asistentes: set[str],
             fuente: str = "claude", juicio: dict | None = None) -> dict:
    kit = cargar()
    P = {p["id"]: p for p in perfiles if p["id"] in asistentes}
    ids = sorted(P)
    if fuente == "reglas":
        pares = pares_reglas(P, kit)
    else:
        pares = pares_claude(ids, kit, juicio if juicio is not None else leer_juicio())

    vistos = {frozenset((e["a"], e["b"])): e["segundos"] for e in encuentros}
    for p in pares:
        p["paso"] = frozenset((p["a"], p["b"])) in vistos
    # El orden de las claves que ya leían la pantalla y las diapositivas: a, b, motivos, paso; luego lo nuevo.
    pares = [{"a": p["a"], "b": p["b"], "motivos": p["motivos"], "paso": p["paso"],
              **{k: v for k, v in p.items() if k not in ("a", "b", "motivos", "paso")}} for p in pares]
    pasaron = [p for p in pares if p["paso"]]

    por_persona = defaultdict(int)
    pendientes = defaultdict(int)
    for p in pares:
        for x in (p["a"], p["b"]):
            (por_persona if p["paso"] else pendientes)[x] += 1
    por_motivo = Counter(m for p in pasaron for m in p["motivos"])

    resumen = {
        "asistentes": len(ids),
        "valian_la_pena": len(pares),
        "pasaron": len(pasaron),
        "pct": round(100 * len(pasaron) / len(pares)) if pares else None,
        "pasaron_por_motivo": dict(por_motivo.most_common()),
        "personas_sin_ninguna": personas(sum(1 for x in ids if por_persona[x] == 0)),
        # De esas, las que no tenían en la sala a nadie con quien valiera la pena (ni pasada ni pendiente).
        "personas_sin_ninguna_posible": personas(sum(1 for x in ids if por_persona[x] + pendientes[x] == 0)),
        "personas_con_3_o_mas": personas(sum(1 for x in ids if por_persona[x] >= 3)),
        "pendientes_por_persona_media": round(sum(pendientes[x] for x in ids) / len(ids), 1) if ids else 0,
        "fuente": fuente,
    }
    if fuente == "claude":
        j = juicio if juicio is not None else leer_juicio()
        resumen["modelo"] = j.get("modelo")
        resumen["valian_la_pena_alta"] = sum(1 for p in pares if p["nivel"] == "alta")
    return {"resumen": resumen, "pares": pares}


def entradas() -> tuple[list[dict], list[dict], set[str]]:
    perfiles = json.loads((RAIZ / "app/motor/salida/perfiles.json").read_text(encoding="utf-8"))
    encuentros = json.loads((AQUI / "salida/encuentros.json").read_text(encoding="utf-8"))
    asistentes = {json.loads(l)["persona"]
                  for l in (AQUI / "salida/anclajes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    return perfiles, encuentros, asistentes


def main() -> None:
    a = argparse.ArgumentParser(description="Conversaciones que valían la pena y cuántas pasaron.")
    a.add_argument("--reglas", action="store_true", help="usa las reglas fijas en vez de lo que decidió Claude")
    args = a.parse_args()
    try:
        out = calcular(*entradas(), fuente="reglas" if args.reglas else "claude")
    except JuicioIncompleto as e:
        raise SystemExit(str(e))
    (AQUI / "salida/valor.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["resumen"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

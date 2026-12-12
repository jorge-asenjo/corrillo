"""El número del organizador: conversaciones que valían la pena y cuántas pasaron.

Una pareja «vale» si no se conocían y uno busca lo que el otro tiene, según la inscripción:
- empresa objetivo: uno está o estuvo en una empresa a la que el otro quiere entrar (P26);
- trabajo: uno quiere cambiar de trabajo o de sector y el otro contrata, en el mismo sector;
- entrevista: uno quiere preparar entrevistas con alguien de dentro y el otro lo ofrece, en el mismo sector;
- mentoría: uno busca mentor o aprender de su sector y el otro es de ese sector;
- negocio: uno busca clientes, socios, proveedores o inversión y el otro invierte o da encargos.
Cuenta como «pasó» si la pareja aparece en los encuentros (mismo corrillo un rato).

Son reglas fijas para la demo. En el producto, esta lista la haría Claude antes del evento.
Las cifras que cuentan personas siguen la regla 5 de privacidad: entre 1 y 4 no se dan.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\valor.py            # escribe salida/valor.json
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from kit import cargar

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
MINIMO_PERSONAS = 5

CONTRATA = {"Sí, ahora mismo", "Sí, en los próximos 6 meses"}
CAMBIO = {"Cambiar de trabajo", "Cambiar de sector"}
APRENDER = {"Encontrar mentor/a", "Aprender de gente de mi sector"}
NEGOCIO_BUSCA = {"Conseguir clientes", "Levantar inversión", "Encontrar cofundador/a o socios",
                 "Encontrar proveedores o partners"}
NEGOCIO_OFRECE = {"Invertir o asesorar a startups", "Dar trabajo o encargos"}


def personas(n: int) -> int | str:
    return n if n == 0 or n >= MINIMO_PERSONAS else f"menos de {MINIMO_PERSONAS}"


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


def calcular(perfiles: list[dict], encuentros: list[dict], asistentes: set[str]) -> dict:
    kit = cargar()
    P = {p["id"]: p for p in perfiles if p["id"] in asistentes}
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

    vistos = {frozenset((e["a"], e["b"])): e["segundos"] for e in encuentros}
    pasaron = [p for p in pares if frozenset((p["a"], p["b"])) in vistos]
    for p in pares:
        p["paso"] = frozenset((p["a"], p["b"])) in vistos

    por_persona = defaultdict(int)
    pendientes = defaultdict(int)
    for p in pares:
        for x in (p["a"], p["b"]):
            (por_persona if p["paso"] else pendientes)[x] += 1
    por_motivo = Counter(m for p in pasaron for m in p["motivos"])

    return {
        "resumen": {
            "asistentes": len(ids),
            "valian_la_pena": len(pares),
            "pasaron": len(pasaron),
            "pct": round(100 * len(pasaron) / len(pares)) if pares else None,
            "pasaron_por_motivo": dict(por_motivo.most_common()),
            "personas_sin_ninguna": personas(sum(1 for x in ids if por_persona[x] == 0)),
            "personas_con_3_o_mas": personas(sum(1 for x in ids if por_persona[x] >= 3)),
            "pendientes_por_persona_media": round(sum(pendientes[x] for x in ids) / len(ids), 1) if ids else 0,
        },
        "pares": pares,
    }


def main() -> None:
    perfiles = json.loads((RAIZ / "app/motor/salida/perfiles.json").read_text(encoding="utf-8"))
    encuentros = json.loads((AQUI / "salida/encuentros.json").read_text(encoding="utf-8"))
    asistentes = {json.loads(l)["persona"]
                  for l in (AQUI / "salida/anclajes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    out = calcular(perfiles, encuentros, asistentes)
    (AQUI / "salida/valor.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["resumen"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""Cifras para el informe del organizador. Solo agregados, nunca nombres.

Salen de los encuentros (lo que vería el producto) y del kit (quién conocía a quién y la P26).
Regla 5 de privacidad: una cifra que cuenta personas no se da si son entre 1 y 4.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\cifras.py encuentros.json anclajes.jsonl
"""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

from kit import Kit, cargar

MINIMO_PERSONAS = 5


def personas(n: int) -> int | str:
    return n if n == 0 or n >= MINIMO_PERSONAS else f"menos de {MINIMO_PERSONAS}"


def cifras(encuentros: list[dict], asistentes: set[str], kit: Kit) -> dict:
    enc = [e for e in encuentros if e["a"] in asistentes and e["b"] in asistentes]
    nuevas = [e for e in enc if not kit.se_conocen(e["a"], e["b"])]
    conocidas = [e for e in enc if kit.se_conocen(e["a"], e["b"])]
    seg_total = sum(e["segundos"] for e in enc)
    seg_conocidos = sum(e["segundos"] for e in conocidas)

    nuevas_de = defaultdict(int)
    seg_de, seg_conocidos_de = defaultdict(float), defaultdict(float)
    for e in enc:
        conocen = kit.se_conocen(e["a"], e["b"])
        for x in (e["a"], e["b"]):
            seg_de[x] += e["segundos"]
            if conocen:
                seg_conocidos_de[x] += e["segundos"]
            else:
                nuevas_de[x] += 1
    n_nuevas = [nuevas_de[x] for x in asistentes]
    anclados = [x for x in asistentes if seg_de[x] and seg_conocidos_de[x] / seg_de[x] >= 0.8]

    vistas = {frozenset((e["a"], e["b"])) for e in enc}
    conocidas_en_sala = [p for p in kit.cercania if p <= asistentes]
    oportunidades = [p for p in kit.parejas_empresa_objetivo() if p <= asistentes and p not in kit.cercania]

    return {
        "asistentes_con_nombre": len(asistentes),
        "encuentros": len(enc),
        "encuentros_nuevos": len(nuevas),
        "encuentros_entre_conocidos": len(conocidas),
        "pct_tiempo_con_conocidos": round(100 * seg_conocidos / seg_total) if seg_total else None,
        "personas_sin_nadie_nuevo": personas(sum(1 for n in n_nuevas if n == 0)),
        "personas_80pct_o_mas_con_conocidos": personas(len(anclados)),
        "personas_nuevas_por_asistente": {"media": round(statistics.mean(n_nuevas), 1) if n_nuevas else 0,
                                          "mediana": statistics.median(n_nuevas) if n_nuevas else 0},
        "parejas_que_ya_se_conocian_en_sala": len(conocidas_en_sala),
        "de_ellas_coincidieron": sum(1 for p in conocidas_en_sala if p in vistas),
        "parejas_con_empresa_objetivo_sin_conocerse": len(oportunidades),
        "de_ellas_coincidieron_empresa_objetivo": sum(1 for p in oportunidades if p in vistas),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("encuentros", type=Path)
    ap.add_argument("anclajes", type=Path)
    a = ap.parse_args()
    enc = json.loads(a.encuentros.read_text(encoding="utf-8"))
    asistentes = {json.loads(l)["persona"] for l in a.anclajes.read_text(encoding="utf-8").splitlines() if l.strip()}
    print(json.dumps(cifras(enc, asistentes, cargar()), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

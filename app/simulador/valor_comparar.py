"""Reglas fijas frente a Claude: qué conversaciones valían la pena según cada uno.

Misma sala (los asistentes de Madrid), mismas parejas posibles (las que no se conocían) y mismos
encuentros. Solo cambia quién decide qué vale. No llama a la API: lee app/motor/salida/valor_claude.json.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\valor_comparar.py    # escribe salida/valor_comparacion.md y .json
"""
import json
from collections import Counter
from pathlib import Path

import valor
from kit import cargar

AQUI = Path(__file__).resolve().parent
MOTIVOS = ["empresa objetivo", "trabajo", "entrevista", "mentoría", "negocio"]
# Los ejemplos del pitch: (a, b) con a < b. Si no están en su grupo, se elige otro automáticamente.
EJEMPLO_HISTORIA = ("R051", "R066")
EJEMPLO_ENCUENTRA = ("R151", "R153")    # Álvaro M. y Rubén C.
EJEMPLO_DESCARTA = ("R066", "R081")     # Ignacio R. y Joaquín G.


def coma(x) -> str:
    return str(x).replace(".", ",")


def miles(n: int) -> str:
    return f"{n:,}".replace(",", ".")


def casillas(P: dict, x: str, y: str, nombre: dict) -> list[str]:
    """Por qué las reglas daban la pareja por buena, desde x: las casillas que cruzaron."""
    px, py = P[x], P[y]
    salida = []
    mismo = px["area"] == py["area"]
    if valor.CAMBIO & set(px["busca"]) and py["contrata"] in valor.CONTRATA and mismo:
        salida.append(f"{nombre[x]} quiere cambiar y {nombre[y]} contrata, y los dos son de {px['area']}")
    if "Preparar entrevistas con alguien de dentro" in px["busca"] and "Preparar entrevistas" in py["ofrece"] and mismo:
        salida.append(f"{nombre[x]} quiere preparar entrevistas y {nombre[y]} lo ofrece, y los dos son de {px['area']}")
    if valor.APRENDER & set(px["busca"]) and mismo:
        salida.append(f"{nombre[x]} marcó «{sorted(valor.APRENDER & set(px['busca']))[0]}» y los dos son de {px['area']}")
    if valor.NEGOCIO_BUSCA & set(px["busca"]) and valor.NEGOCIO_OFRECE & set(py["ofrece"]):
        salida.append(f"{nombre[x]} marcó «{sorted(valor.NEGOCIO_BUSCA & set(px['busca']))[0]}» y {nombre[y]} "
                      f"marcó «{sorted(valor.NEGOCIO_OFRECE & set(py['ofrece']))[0]}»")
    return salida


def clave(p: dict) -> tuple[str, str]:
    return p["a"], p["b"]


def sin_ninguna(ids: list[str], pares: list[dict]) -> int:
    con = {x for p in pares for x in (p["a"], p["b"])}
    return sum(1 for x in ids if x not in con)


def veredictos(juicio: dict, a: str, b: str) -> dict[str, dict]:
    """Lo que dijo Claude de la pareja desde cada lado (vale o no)."""
    salida = {}
    for x, y in ((a, b), (b, a)):
        for v in juicio["personas"][x]["veredictos"]:
            if v["persona"] == y:
                salida[x] = v
    return salida


def main() -> None:
    perfiles, encuentros, asistentes = valor.entradas()
    juicio = valor.leer_juicio()
    kit = cargar()
    reglas = valor.calcular(perfiles, encuentros, asistentes, fuente="reglas")
    claude = valor.calcular(perfiles, encuentros, asistentes, fuente="claude", juicio=juicio)
    P = {p["id"]: p for p in perfiles if p["id"] in asistentes}
    ids = sorted(P)
    nombre = {pid: kit.personas[pid].nombre for pid in ids}
    rol = {pid: kit.personas[pid].rol for pid in ids}
    posibles = sum(1 for i, a in enumerate(ids) for b in ids[i + 1:] if not kit.se_conocen(a, b))

    R = {clave(p): p for p in reglas["pares"]}
    C = {clave(p): p for p in claude["pares"]}
    ambas = sorted(R.keys() & C.keys())
    solo_claude = sorted(C.keys() - R.keys())
    solo_reglas = sorted(R.keys() - C.keys())
    cambia_motivo = [k for k in ambas if set(R[k]["motivos"]) != set(C[k]["motivos"])]

    def motivo_tabla(res: dict) -> dict[str, list[int]]:
        t = {m: [0, 0] for m in MOTIVOS}
        for p in res["pares"]:
            for m in p["motivos"]:
                t[m][0] += 1
                t[m][1] += p["paso"]
        return t

    tr, tc = motivo_tabla(reglas), motivo_tabla(claude)

    # Por qué las reglas no ven lo que encuentra Claude: otro sector, o un motivo que no sale de las casillas.
    otro_sector = sum(1 for a, b in solo_claude if P[a]["area"] != P[b]["area"])
    encuentra_motivo = Counter(m for k in solo_claude for m in C[k]["motivos"])
    descarta_motivo = Counter(m for k in solo_reglas for m in R[k]["motivos"])
    # De las que descarta, las que las reglas daban solo por «mentoría» (mismo sector y busca mentor).
    solo_mentoria = sum(1 for k in solo_reglas if R[k]["motivos"] == ["mentoría"])

    def elegir(grupo: list, fijo):
        if fijo and fijo in grupo:
            return fijo
        orden = sorted(grupo, key=lambda k: (C.get(k, {}).get("nivel") != "alta", k))
        return orden[0] if orden else None

    ej_encuentra = elegir(solo_claude, EJEMPLO_ENCUENTRA)
    ej_descarta = elegir(solo_reglas, EJEMPLO_DESCARTA)

    def linea_pareja(k) -> str:
        a, b = k
        return f"{nombre[a]} ({rol[a]}) y {nombre[b]} ({rol[b]})"

    def dijo(k) -> list[str]:
        salida = []
        for x, v in veredictos(juicio, *k).items():
            etiqueta = "vale, " + v["nivel"] + (f" ({', '.join(v['motivos'])})" if v["motivos"] else "") \
                if v["nivel"] != "no" else "no vale"
            salida.append(f"  - Para {nombre[x]}: {etiqueta}. «{v['porque']}»")
        return salida

    rr, rc = reglas["resumen"], claude["resumen"]
    # Lo que pasó de verdad en la noche simulada (verdad.json, cualquier rato en el mismo corrillo).
    verdad = json.loads((AQUI / "salida/verdad.json").read_text(encoding="utf-8"))["parejas"]
    vr = valor.calcular(perfiles, verdad, asistentes, fuente="reglas")["resumen"]
    vc = valor.calcular(perfiles, verdad, asistentes, fuente="claude", juicio=juicio)["resumen"]
    sn_r, sn_c = sin_ninguna(ids, reglas["pares"]), sin_ninguna(ids, claude["pares"])
    coste = juicio.get("ultima_pasada", {})
    md = [
        "# Reglas fijas frente a Claude: qué conversaciones valían la pena",
        "",
        f"Generado por `app/simulador/valor_comparar.py`, sin llamar a la API. Misma sala ({len(ids)} asistentes "
        f"de Madrid), mismas {posibles} parejas posibles (las que no se conocían antes) y los mismos encuentros "
        "(`encuentros.json`, lo que vio la cámara en la noche simulada). Solo cambia quién decide qué vale.",
        "",
        "- **Reglas:** cinco reglas sobre las casillas de la inscripción (`valor.py --reglas`).",
        f"- **Claude** (`{juicio.get('modelo')}`, antes del evento y sin ver los encuentros): lee la inscripción "
        "de toda la sala, texto libre incluido, y da un veredicto para cada persona frente a cada una de las que no "
        f"conoce ({sum(len(d['veredictos']) for d in juicio['personas'].values())} veredictos, cada pareja desde "
        "los dos lados). Una pareja vale si vale para uno de los dos.",
        "",
        "## Las cifras",
        "",
        "| | Reglas | Claude |",
        "|---|---|---|",
        f"| Conversaciones que valían la pena | {rr['valian_la_pena']} | {rc['valian_la_pena']} |",
        f"| Pasaron | {rr['pasaron']} ({rr['pct']} %) | {rc['pasaron']} ({rc['pct']} %) |",
        f"| Pasaron de verdad (lo que solo sabe el simulador) | {vr['pasaron']} ({vr['pct']} %) | {vc['pasaron']} ({vc['pct']} %) |",
        f"| Personas sin ninguna que valiera la pena, antes del evento | {valor.personas(sn_r)} | {valor.personas(sn_c)} |",
        f"| Personas que se fueron sin ninguna de las suyas | {rr['personas_sin_ninguna']} | {rc['personas_sin_ninguna']} |",
        f"| Pendientes por persona, de media | {coma(rr['pendientes_por_persona_media'])} | "
        f"{coma(rc['pendientes_por_persona_media'])} |",
        *[f"| {m[0].upper() + m[1:]}: valían / pasaron | {tr[m][0]} / {tr[m][1]} | {tc[m][0]} / {tc[m][1]} |"
          for m in MOTIVOS],
        "",
        "Una conversación puede valer por más de un motivo, así que la suma por motivo pasa del total.",
        "",
        "## En qué coinciden y en qué no",
        "",
        f"- **Las dos dicen que vale:** {len(ambas)}. En {len(cambia_motivo)} de ellas el motivo no es el mismo.",
        f"- **Solo Claude (lo que las reglas no ven):** {len(solo_claude)}. De sectores distintos: {otro_sector} "
        "(las reglas de trabajo, entrevista y mentoría piden el mismo sector; lo que buscan está en el texto libre). "
        f"Por motivo: {', '.join(f'{m} {n}' for m, n in encuentra_motivo.most_common()) or 'ninguno'}.",
        f"- **Solo las reglas (lo que Claude descarta):** {len(solo_reglas)}. Por el motivo que daban las reglas: "
        f"{', '.join(f'{m} {n}' for m, n in descarta_motivo.most_common()) or 'ninguno'}. "
        f"{solo_mentoria} las daban solo por «mentoría», que en las reglas es «busca mentor y son del mismo sector».",
        "",
    ]
    if ej_encuentra:
        md += ["### Un ejemplo de lo que encuentra Claude", "", f"**{linea_pareja(ej_encuentra)}.** "
               f"Las reglas no la ven. {'Pasó' if C[ej_encuentra]['paso'] else 'No pasó'} en la noche simulada.",
               "", *dijo(ej_encuentra), ""]
    if ej_descarta:
        md += ["### Un ejemplo de lo que descarta Claude", "", f"**{linea_pareja(ej_descarta)}.** "
               f"Las reglas la daban por buena por {', '.join(R[ej_descarta]['motivos'])}: "
               + "; ".join(casillas(P, *ej_descarta, nombre) + casillas(P, *ej_descarta[::-1], nombre)) + ".",
               "", "Claude:", *dijo(ej_descarta), ""]
    k = EJEMPLO_HISTORIA
    if k in R or k in C:
        md += ["### La historia del pitch: Ignacio y Andrés", "",
               f"- Reglas: {'vale, por ' + ', '.join(R[k]['motivos']) if k in R else 'no vale'}.",
               f"- Claude: {'vale, ' + C[k]['nivel'] + ', por ' + ', '.join(C[k]['motivos']) if k in C else 'no vale'}.",
               *dijo(k),
               f"- ¿Pasó? {'Sí' if (C.get(k) or R.get(k))['paso'] else 'No'}: según la cámara, no coincidieron.", ""]
    # ¿Sale lo mismo si se le pide otra vez? Otra pasada entera, igual, guardada aparte (no cuenta para el número).
    repeticion = AQUI.parents[1] / "app/motor/salida/valor_claude_repeticion.json"
    estabilidad = None
    if repeticion.exists():
        otra = json.loads(repeticion.read_text(encoding="utf-8"))
        if len(otra["personas"]) == len(juicio["personas"]) and not otra.get("marcas"):
            C2 = {clave(p): p for p in valor.calcular(perfiles, encuentros, asistentes, fuente="claude", juicio=otra)["pares"]}
            dirigidos = [(x, v["persona"], v["nivel"] != "no") for x, d in juicio["personas"].items() for v in d["veredictos"]]
            segunda = {(x, v["persona"]): v["nivel"] != "no" for x, d in otra["personas"].items() for v in d["veredictos"]}
            iguales = sum(1 for x, y, vale in dirigidos if segunda.get((x, y)) == vale)
            en_las_dos = C.keys() & C2.keys()
            altas = [k for k in C if C[k]["nivel"] == "alta"]
            estabilidad = {
                "veredictos_iguales": iguales, "veredictos": len(dirigidos),
                "parejas_primera": len(C), "parejas_segunda": len(C2), "en_las_dos": len(en_las_dos),
                "altas_que_repiten": sum(1 for k in altas if k in C2), "altas": len(altas),
                "pasaron_segunda": sum(1 for k in C2 if C2[k]["paso"]),
                "historia_en_las_dos": EJEMPLO_HISTORIA in en_las_dos,
            }
            e = estabilidad
            md += ["## ¿Sale lo mismo si se lo pides otra vez?", "",
                   "Otra pasada entera, con el mismo prompt y la misma sala, guardada aparte "
                   "(`python -m app.motor.valor --repeticion`). No cuenta para el número: el número sale de la primera, "
                   "que se hace una vez antes del evento y se congela.", "",
                   f"- Veredictos iguales (vale o no vale): {e['veredictos_iguales']} de {e['veredictos']} "
                   f"({coma(round(100 * e['veredictos_iguales'] / e['veredictos'], 1))} %).",
                   f"- Parejas que valen: {e['parejas_primera']} en la primera y {e['parejas_segunda']} en la segunda; "
                   f"{e['en_las_dos']} en las dos. Pasaron {sum(1 for k in C if C[k]['paso'])} y {e['pasaron_segunda']}.",
                   f"- De las {e['altas']} de nivel alto, repiten {e['altas_que_repiten']}."
                   + (" Lo que cambia está en el borde, en las de nivel medio." if e["altas_que_repiten"] == e["altas"] else ""),
                   f"- Ignacio y Andrés: {'valen en las dos' if e['historia_en_las_dos'] else 'no salen en las dos'}.", ""]

    registro = AQUI.parents[1] / "app/motor/salida/llamadas.jsonl"
    llamadas = [json.loads(l) for l in registro.read_text(encoding="utf-8").splitlines() if l.strip()]
    llamadas = [l for l in llamadas if l["paso"] == "valor"]
    if llamadas:
        dolares = sum(l["dolares"] for l in llamadas)
        md += ["## Lo que cuesta", "",
               f"Todo lo pedido a Claude para esta lista, pruebas incluidas: {coma(round(dolares, 2))} $ en "
               f"{len(llamadas)} llamadas ({sum(l['intento'] > 0 for l in llamadas)} reintentos por validación), "
               f"unos {coma(round(dolares / len(juicio['personas']), 2))} $ por persona. "
               f"Salida: {miles(sum(l['salida'] for l in llamadas))} tokens; la sala entera va en la caché "
               f"({miles(sum(l['cache_lectura'] for l in llamadas))} tokens leídos de ella). "
               f"La última pasada, {coste.get('pasos', {}).get('valor', {}).get('llamadas')} personas en "
               f"{coste.get('segundos')} s con 8 a la vez. Se hace una vez antes del evento y se guarda; "
               "las cuentas de después no llaman a Claude.", ""]
    (AQUI / "salida/valor_comparacion.md").write_text("\n".join(md), encoding="utf-8")
    datos = {
        "reglas": rr, "claude": rc, "parejas_posibles": posibles,
        "verdad": {"reglas": vr, "claude": vc}, "estabilidad": estabilidad,
        "sin_ninguna_antes": {"reglas": sn_r, "claude": sn_c},
        "por_motivo": {"reglas": tr, "claude": tc},
        "ambas": [list(k) for k in ambas], "solo_claude": [list(k) for k in solo_claude],
        "solo_reglas": [list(k) for k in solo_reglas], "cambia_motivo": [list(k) for k in cambia_motivo],
    }
    (AQUI / "salida/valor_comparacion.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()

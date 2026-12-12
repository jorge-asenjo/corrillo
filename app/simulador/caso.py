"""Seguir a dos personas por el evento: con quién estuvo cada una, si llegaron a coincidir
y qué dice el detector. Por defecto, Ignacio (R066) y Andrés (R051).

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\caso.py [R066 R051] [--salida app\\simulador\\salida]
"""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from kit import Kit, cargar

MADRID = timezone(timedelta(hours=1))
SOLAPE_MIN = 20.0


def hora(inicio: float, s: float) -> str:
    return datetime.fromtimestamp(inicio + s, MADRID).strftime("%H:%M")


def corrillos_de(persona: str, verdad: dict) -> list[dict]:
    """Los corrillos de una persona, con quién coincidió en cada uno (20 s o más a la vez)."""
    tramos = verdad["tramos"]
    out = []
    for t in (t for t in tramos if t["persona"] == persona):
        con = {}
        for o in tramos:
            if o["corrillo"] == t["corrillo"] and o["persona"] != persona:
                solape = min(t["hasta"], o["hasta"]) - max(t["desde"], o["desde"])
                if solape >= SOLAPE_MIN:
                    con[o["persona"]] = con.get(o["persona"], 0) + solape
        out.append({**t, "con": con})
    return out


def nombre(kit: Kit, x: str) -> str:
    return f"{kit.personas[x].nombre} ({x})"


def informe(a: str, b: str, verdad: dict, encuentros: list[dict], kit: Kit) -> str:
    ini = verdad["inicio"]
    asis = {x["persona"]: x for x in verdad["asistentes"]}
    comunes = sorted(kit.conocidos(a) & kit.conocidos(b))
    l = [f"# {nombre(kit, a)} y {nombre(kit, b)}", ""]
    l.append(f"- ¿Se conocían antes? {'Sí' if kit.se_conocen(a, b) else 'No'}.")
    l.append(f"- Conocidos en común en la sala: {', '.join(nombre(kit, c) for c in comunes) or 'ninguno'}.")
    l.append(f"- Comparten empresa objetivo (P26): "
             f"{'sí' if frozenset((a, b)) in kit.parejas_empresa_objetivo() else 'no'}.")
    l.append("")

    for x in (a, b):
        info = asis.get(x)
        l.append(f"## {nombre(kit, x)}, {kit.personas[x].rol}")
        if not info:
            l += ["No vino.", ""]
            continue
        sale = hora(ini, info["salida"]) if info["salida"] is not None else "el final"
        l.append(f"Llega a las {hora(ini, info['llegada'])} y se queda hasta {sale}. "
                 f"En corrillo, {info.get('corrillo', 0) // 60} de {info['presente'] // 60} minutos; "
                 f"con algún conocido al lado, {info.get('con_conocido', 0) // 60}.")
        l.append("")
        l.append("Un corrillo puede durar mucho y cambiar de gente: cada nombre lleva los minutos que coincidieron.")
        l.append("")
        l.append("| Hora | Minutos | Con quién |")
        l.append("|---|---|---|")
        for t in corrillos_de(x, verdad):
            gente = sorted(t["con"], key=lambda o: -t["con"][o])
            txt = ", ".join(f"{kit.personas[o].nombre} ({o}, {'conocido' if kit.se_conocen(x, o) else 'nuevo'}, "
                            f"{t['con'][o] / 60:.0f} min)"
                            for o in gente) or "nadie (se queda solo)"
            l.append(f"| {hora(ini, t['desde'])} | {(t['hasta'] - t['desde']) / 60:.0f} | {txt} |")
        l.append("")

    l.append("## ¿Coincidieron?")
    real = next((p for p in verdad["parejas"] if {p["a"], p["b"]} == {a, b}), None)
    det = next((e for e in encuentros if {e["a"], e["b"]} == {a, b}), None)
    l.append(f"- En la verdad del simulador: "
             f"{f'{real['segundos']} s en el mismo corrillo' if real else 'nunca en el mismo corrillo'}.")
    l.append(f"- En encuentros.json: {f'una fila con {det['segundos']} s' if det else 'no hay fila (menos de 60 s juntos o nada)'}.")
    l.append("")
    l.append("Tiempo con cada conocido en común (verdad, minutos):")
    l.append("")
    l.append(f"| Conocido | Con {kit.personas[a].nombre} | Con {kit.personas[b].nombre} |")
    l.append("|---|---|---|")
    seg = {frozenset((p["a"], p["b"])): p["segundos"] for p in verdad["parejas"]}
    for c in comunes:
        l.append(f"| {nombre(kit, c)} | {seg.get(frozenset((a, c)), 0) / 60:.0f} | {seg.get(frozenset((b, c)), 0) / 60:.0f} |")
    l.append("")

    for x in (a, b):
        filas = [e for e in encuentros if x in (e["a"], e["b"])]
        l.append(f"## Lo que dice el detector de {nombre(kit, x)}")
        if not filas:
            l += ["Ningún encuentro.", ""]
            continue
        l.append("")
        l.append("| Con | Minutos | Veces | ¿Se conocían? |")
        l.append("|---|---|---|---|")
        for e in filas:
            o = e["b"] if e["a"] == x else e["a"]
            l.append(f"| {nombre(kit, o)} | {e['segundos'] / 60:.0f} | {e['veces']} | {'sí' if kit.se_conocen(x, o) else 'no'} |")
        seg_x = sum(e["segundos"] for e in filas)
        seg_c = sum(e["segundos"] for e in filas if kit.se_conocen(*(e["a"], e["b"])))
        l.append("")
        l.append(f"Con conocidos, el {100 * seg_c / seg_x:.0f} % de su tiempo en encuentros. "
                 f"Personas nuevas: {sum(1 for e in filas if not kit.se_conocen(e['a'], e['b']))}.")
        l.append("")
    return "\n".join(l)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("personas", nargs="*", default=["R066", "R051"])
    ap.add_argument("--salida", type=Path, default=Path(__file__).parent / "salida")
    a = ap.parse_args()
    verdad = json.loads((a.salida / "verdad.json").read_text(encoding="utf-8"))
    enc = json.loads((a.salida / "encuentros.json").read_text(encoding="utf-8"))
    print(informe(*a.personas[:2], verdad, enc, cargar()))


if __name__ == "__main__":
    main()

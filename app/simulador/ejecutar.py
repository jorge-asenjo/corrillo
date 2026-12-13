"""Todo con una orden: genera el evento, pasa el detector, lo compara con la verdad y saca las cifras.

Uso (desde la carpeta del proyecto):
    .venv\\Scripts\\python.exe app\\simulador\\ejecutar.py [--semilla 7] [--ruido 0.1] [--cortes 0] [--semillas 0]

Deja en app\\simulador\\salida\\:
    posiciones.jsonl   lo que vería la cámara (unas 18.000 líneas, 5 por segundo)
    anclajes.jsonl     quién enseña su QR en la puerta
    verdad.json        quién estuvo en el corrillo de quién y cuánto (solo lo sabe el simulador)
    encuentros.json    lo que saca el detector
    comparacion.json   detector frente a verdad, por parejas
    cifras.json        las cifras del informe del organizador, y cómo de real es el evento
    caso_R066_R051.md  Ignacio y Andrés, paso a paso
    resumen.md         lo anterior en una página
"""
import argparse
import json
import statistics
import time
from pathlib import Path

from caso import informe
from cifras import cifras
from comparar import comparar
from detector import detectar, leer_jsonl
from kit import Kit, cargar
from simulador import simular

AQUI = Path(__file__).parent


def como_es_el_evento(verdad: dict, kit: Kit) -> dict:
    """Lo que dice si el evento se parece a uno de verdad. Sale de la verdad, no del detector."""
    a = verdad["asistentes"]
    pres = sum(x["presente"] for x in a)
    corr = sum(x.get("corrillo", 0) for x in a)
    con = sum(x.get("con_conocido", 0) for x in a)
    par = [p for p in verdad["parejas"] if p["segundos"] >= 60]
    seg = sum(p["segundos"] for p in par)
    seg_c = sum(p["segundos"] for p in par if p["se_conocian"])
    dur = [t["hasta"] - t["desde"] for t in verdad["tramos"]]
    return {
        "pct_presente_en_corrillo": round(100 * corr / pres),
        "pct_corrillo_con_algun_conocido": round(100 * con / corr),
        "pct_tiempo_en_pareja_con_conocidos": round(100 * seg_c / seg),
        "conversacion_mediana_min": round(statistics.median(dur) / 60, 1),
        "corrillos_por_persona": round(len(dur) / len(a), 1),
        "tamano_medio_corrillo": round(sum(x.get("tam_x_seg", 0) for x in a) / corr, 1),   # el que vive cada uno
    }


def resumen(cmp: dict, cmp_enlace: dict, cf: dict, ev: dict, args) -> str:
    d, v = cf["detector"], cf["verdad"]
    return "\n".join([
        f"# Sala simulada · semilla {args.semilla}, ruido {args.ruido} m, cortes {args.cortes}/persona·hora",
        "",
        "## Cómo es el evento (verdad del simulador)",
        f"- En corrillo, el {ev['pct_presente_en_corrillo']} % del tiempo que están en la sala.",
        f"- El {ev['pct_corrillo_con_algun_conocido']} % de ese tiempo, en un corrillo con al menos un conocido.",
        f"- El {ev['pct_tiempo_en_pareja_con_conocidos']} % del tiempo compartido (pareja a pareja) es con gente que ya conocían.",
        f"- Conversación mediana de {ev['conversacion_mediana_min']} min; {ev['corrillos_por_persona']} corrillos por persona; "
        f"corrillos de {ev['tamano_medio_corrillo']} personas de media (contando a cada uno).",
        "",
        "## El detector («seguido») frente a la verdad (parejas de 60 s o más)",
        f"- Verdad: {cmp['parejas_verdad']}. Detector: {cmp['parejas_detector']}.",
        f"- Acierta {cmp['aciertos']}, se inventa {cmp['inventadas']} y se le escapan {cmp['escapadas']}.",
        f"- Precisión {cmp['precision']:.2f}, exhaustividad {cmp['exhaustividad']:.2f}, F1 {cmp['f1']:.2f}. "
        f"Error mediano en los segundos de las acertadas: {100 * (cmp['error_segundos_mediano'] or 0):.0f} %.",
        f"- Cuando no da una pareja (dice «no coincidisteis»), acierta en el {100 * cmp['acierta_cuando_dice_que_no']:.0f} % "
        f"de las {cmp['parejas_posibles'] - cmp['parejas_detector']}.",
        f"- Con el modo «enlace» (el de minimo_grupos.py): acierta {cmp_enlace['aciertos']}, se inventa "
        f"{cmp_enlace['inventadas']}, se le escapan {cmp_enlace['escapadas']}; F1 {cmp_enlace['f1']:.2f}, "
        f"error en segundos {100 * (cmp_enlace['error_segundos_mediano'] or 0):.0f} %.",
        "",
        "## Cifras para el organizador (con el detector; entre paréntesis, la verdad)",
        f"- {d['asistentes_con_nombre']} asistentes con nombre. {d['encuentros']} encuentros ({v['encuentros']}).",
        f"- Nuevos: {d['encuentros_nuevos']} ({v['encuentros_nuevos']}). Entre gente que ya se conocía: "
        f"{d['encuentros_entre_conocidos']} ({v['encuentros_entre_conocidos']}).",
        f"- Tiempo con conocidos: {d['pct_tiempo_con_conocidos']} % ({v['pct_tiempo_con_conocidos']} %).",
        f"- Personas que no conocieron a nadie nuevo: {d['personas_sin_nadie_nuevo']} ({v['personas_sin_nadie_nuevo']}).",
        f"- Personas con el 80 % o más de su tiempo con conocidos: {d['personas_80pct_o_mas_con_conocidos']} "
        f"({v['personas_80pct_o_mas_con_conocidos']}).",
        f"- Personas nuevas por asistente: media {d['personas_nuevas_por_asistente']['media']} "
        f"({v['personas_nuevas_por_asistente']['media']}).",
        f"- De las {d['parejas_con_empresa_objetivo_sin_conocerse']} parejas que no se conocían y donde uno trabaja o "
        f"trabajó en una empresa de la P26 del otro, coincidieron {d['de_ellas_coincidieron_empresa_objetivo']} "
        f"({v['de_ellas_coincidieron_empresa_objetivo']}).",
        "",
        "",
    ])


def main() -> None:
    import sys
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--semilla", type=int, default=7)
    ap.add_argument("--ruido", type=float, default=0.1, help="error de posición en metros (la cámara)")
    ap.add_argument("--cortes", type=float, default=0.0, help="veces por persona y hora que se pierde la pista")
    ap.add_argument("--reanclaje", type=float, default=120.0, help="segundos hasta recuperar el nombre (0 = nunca)")
    ap.add_argument("--semillas", type=int, default=0, help="noches extra, solo con la verdad, para ver cuánto varía")
    ap.add_argument("--salida", type=Path, default=AQUI / "salida")
    args = ap.parse_args()
    out = args.salida
    out.mkdir(parents=True, exist_ok=True)
    kit = cargar()
    t = time.time()

    print("1/4 Simulando la hora de evento...", flush=True)
    verdad = simular(args.semilla, args.ruido, args.cortes, args.reanclaje, out, kit)

    print("2/4 Pasando el detector...", flush=True)
    anclajes = list(leer_jsonl(out / "anclajes.jsonl"))
    enc = detectar(leer_jsonl(out / "posiciones.jsonl"), anclajes, modo="seguido")
    (out / "encuentros.json").write_text(json.dumps(enc, ensure_ascii=False, indent=1), encoding="utf-8")
    enc_enlace = detectar(leer_jsonl(out / "posiciones.jsonl"), anclajes, modo="enlace")

    print("3/4 Comparando y sacando cifras...", flush=True)
    cmp = comparar(verdad, enc)
    cmp_enlace = comparar(verdad, enc_enlace)
    (out / "comparacion.json").write_text(json.dumps({"seguido": cmp, "enlace": cmp_enlace}, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    asistentes = {a["persona"] for a in anclajes}
    enc_verdad = [p for p in verdad["parejas"] if p["segundos"] >= 60]
    ev = como_es_el_evento(verdad, kit)
    cf = {"detector": cifras(enc, asistentes, kit), "verdad": cifras(enc_verdad, asistentes, kit), "evento": ev,
          "detector_enlace": cifras(enc_enlace, asistentes, kit)}
    (out / "cifras.json").write_text(json.dumps(cf, ensure_ascii=False, indent=1), encoding="utf-8")

    print("4/4 Caso de Ignacio y Andrés...", flush=True)
    (out / "caso_R066_R051.md").write_text(informe("R066", "R051", verdad, enc, kit), encoding="utf-8")
    texto = resumen(cmp, cmp_enlace, cf, ev, args)

    if args.semillas:
        print(f"Extra: {args.semillas} noches más, solo la verdad...", flush=True)
        filas, coinciden = [], 0
        for s in range(args.semilla + 1, args.semilla + 1 + args.semillas):
            v = simular(s, 0.0, 0.0, 0.0, None, kit)
            filas.append(como_es_el_evento(v, kit))
            p = next((p for p in v["parejas"] if {p["a"], p["b"]} == {"R066", "R051"}), None)
            coinciden += bool(p and p["segundos"] >= 60)
        rango = lambda k: f"{min(f[k] for f in filas)}-{max(f[k] for f in filas)}"
        texto += "\n".join([
            f"## En {args.semillas} noches más (semillas {args.semilla + 1} a {args.semilla + args.semillas})",
            f"- Con algún conocido en el corrillo: {rango('pct_corrillo_con_algun_conocido')} %. "
            f"Tiempo compartido con conocidos: {rango('pct_tiempo_en_pareja_con_conocidos')} %.",
            f"- Ignacio y Andrés coinciden 60 s o más en {coinciden} de {args.semillas} noches.",
            "",
        ])

    (out / "resumen.md").write_text(texto, encoding="utf-8")
    print()
    print(texto)
    print(f"Hecho en {time.time() - t:.0f} s. Todo en {out}.")


if __name__ == "__main__":
    main()

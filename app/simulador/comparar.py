"""Cuánto acierta el detector: sus encuentros frente a la verdad del simulador, por parejas.

Una pareja es un encuentro de verdad si estuvo 60 s o más en el mismo corrillo.
- Acierta: está en los dos.
- Se inventa: el detector la da y en la verdad no llega a 60 s.
- Se le escapa: está en la verdad y el detector no la da.

Uso:
    .venv\\Scripts\\python.exe app\\simulador\\comparar.py verdad.json encuentros.json
"""
import argparse
import json
import statistics
from pathlib import Path

SEG_MIN = 60


def comparar(verdad: dict, encuentros: list[dict], seg_min: float = SEG_MIN) -> dict:
    real = {(p["a"], p["b"]): p["segundos"] for p in verdad["parejas"]}
    v = {c for c, s in real.items() if s >= seg_min}
    det = {(e["a"], e["b"]): e["segundos"] for e in encuentros if e["segundos"] >= seg_min}
    d = set(det)
    aciertos, inventadas, escapadas = v & d, d - v, v - d
    precision = len(aciertos) / len(d) if d else 0.0
    exhaustividad = len(aciertos) / len(v) if v else 0.0
    f1 = 2 * precision * exhaustividad / (precision + exhaustividad) if aciertos else 0.0
    error = [abs(det[c] - real[c]) / real[c] for c in aciertos]
    # Lo que importa para «te faltó conocer»: cuando el detector no da una pareja, ¿de verdad no coincidieron?
    n = len(verdad["asistentes"])
    no_dadas = n * (n - 1) // 2 - len(d)
    fiable_no = (no_dadas - len(escapadas)) / no_dadas if no_dadas else None

    def ejemplos(parejas, n=5):
        filas = [{"a": a, "b": b, "verdad_s": real.get((a, b), 0), "detector_s": det.get((a, b), 0)} for a, b in parejas]
        return sorted(filas, key=lambda r: -max(r["verdad_s"], r["detector_s"]))[:n]

    return {
        "umbral_s": seg_min,
        "parejas_verdad": len(v),
        "parejas_detector": len(d),
        "aciertos": len(aciertos),
        "inventadas": len(inventadas),
        "escapadas": len(escapadas),
        "precision": round(precision, 3),
        "exhaustividad": round(exhaustividad, 3),
        "f1": round(f1, 3),
        "error_segundos_mediano": round(statistics.median(error), 3) if error else None,
        "parejas_posibles": n * (n - 1) // 2,
        "acierta_cuando_dice_que_no": round(fiable_no, 3) if fiable_no is not None else None,
        "inventadas_que_si_coincidieron_algo": sum(1 for c in inventadas if real.get(c, 0) > 0),
        "ejemplos_inventadas": ejemplos(inventadas),
        "ejemplos_escapadas": ejemplos(escapadas),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("verdad", type=Path)
    ap.add_argument("encuentros", type=Path)
    a = ap.parse_args()
    r = comparar(json.loads(a.verdad.read_text(encoding="utf-8")), json.loads(a.encuentros.read_text(encoding="utf-8")))
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

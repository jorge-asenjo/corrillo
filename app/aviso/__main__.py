"""El aviso en directo. Desde la raíz del proyecto:

    python -m app.aviso ver                 los disparos de la noche simulada, sin llamar a Claude
    python -m app.aviso noche               pasa la noche con Claude y graba lo que decide (salida/noche.json)
    python -m app.aviso comprobar           reproduce la noche con lo grabado: todo disparo tiene su decisión
    python -m app.aviso directo R051 37     una llamada de verdad: la foto de R051 en el minuto 37, ahora
"""
import argparse
import sys
from pathlib import Path

from app.motor.kit import RAIZ, cargar
from app.motor.llm import SinCredenciales

from .decidir import GRABACION, Grabacion, guardar_grabacion, hash_prompt, preguntar, sistema
from .vigia import PENDIENTE, Aviso, Permisos, Resultado, Vigia

sys.path.insert(0, str(RAIZ / "app" / "simulador"))
from detector import Detector, leer_jsonl  # noqa: E402

SIM = RAIZ / "app" / "simulador" / "salida"


def mensajes_noche() -> list[dict]:
    """Igual que el servidor de la web: posiciones y anclajes mezclados por tiempo. Las posiciones,
    del .jsonl o, si no está, del .gz que va en git (la misma noche en cualquier máquina)."""
    posiciones = SIM / "posiciones.jsonl"
    if not posiciones.exists():
        posiciones = SIM / "posiciones.jsonl.gz"
    return sorted(list(leer_jsonl(posiciones)) + list(leer_jsonl(SIM / "anclajes.jsonl")),
                  key=lambda m: m["t"])


def pasar_noche(decidir, hasta_min: float | None = None, al_disparar=None):
    """Pasa la noche por el detector y el vigía. Devuelve (detector, vigía) donde se paró."""
    sala = cargar()
    det, vig = Detector(), Vigia(sala, Permisos.leer(), decidir)
    msgs = mensajes_noche()
    t0 = next(m["t"] for m in msgs if "persona" not in m)
    for m in msgs:
        if "persona" in m:
            det.anclar(m)
            continue
        if hasta_min is not None and m["t"] - t0 > hasta_min * 60:
            break
        det.paso(m)
        for a in vig.paso(det, m):
            if al_disparar:
                al_disparar(a)
    return det, vig


def linea(sala, a: Aviso) -> str:
    r = a.resultado
    d = r.decision if r else None
    quien = f"{sala.nombre(a.para)} ({a.para})"
    cab = f"min {a.foto['minuto']:>2} · {quien:<22} · {a.foto['lector']['estado']:<20} · {len(a.foto['candidatos']):>2} candidatos"
    if not d:
        return f"{cab} · sin decisión ({'; '.join(r.errores) if r else 'pendiente'})"
    if not d["avisar"]:
        return f"{cab} · no avisa: {d['por_que']}"
    return (f"{cab} · → {sala.nombre(d['persona'])}: «{d['frase']}»" + (f"  [{r.segundos} s · {r.dolares} $]" if r.dolares else "")
            + ("  (ya grabado)" if r.fuente == "grabado" else ""))


def main() -> None:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("orden", choices=["ver", "noche", "comprobar", "directo"])
    ap.add_argument("persona", nargs="?", default="R051")
    ap.add_argument("minuto", nargs="?", type=float, default=37.0)
    a = ap.parse_args()
    sala = cargar()

    if a.orden == "ver":
        pasar_noche(lambda av: Resultado({"avisar": False, "persona": None, "puente": None, "frase": "",
                                          "por_que": "(ver: sin Claude)"}, "error"),
                    al_disparar=lambda av: print(linea(sala, av)))
        return

    if a.orden == "noche":
        texto = sistema(sala)
        hechos: list[Aviso] = []
        # Lo ya grabado con el mismo prompt y la misma foto no se vuelve a pagar: se reutiliza.
        previa = Grabacion()
        if previa.meta.get("prompt") != hash_prompt(sala):
            previa.por_clave = {}

        def decidir(av: Aviso):
            if (r := previa.buscar(av)) and r.decision:
                return r
            try:
                return preguntar(sala, av.foto, texto)
            except SinCredenciales:
                raise
            except Exception as e:  # la API falla después de los reintentos del SDK: no se avisa
                return Resultado(None, "error", [f"{type(e).__name__}: {str(e)[:200]}"])

        def apuntar(av: Aviso):
            hechos.append(av)
            print(linea(sala, av), flush=True)
            guardar_grabacion(hechos, sala)
        pasar_noche(decidir, al_disparar=apuntar)
        datos = guardar_grabacion(hechos, sala)
        print(f"\n{datos['disparos']} disparos, {datos['resumen']} → {GRABACION.relative_to(RAIZ)}")
        return

    if a.orden == "comprobar":
        g = Grabacion()
        faltan: list[Aviso] = []

        def desde_grabacion(av: Aviso):
            r = g.buscar(av)
            if r is None:
                faltan.append(av)
                return Resultado(None, "sin red", ["no está en la grabación"])
            return r
        det, vig = pasar_noche(desde_grabacion, al_disparar=lambda av: print(linea(sala, av)))
        print(f"\n{len(vig.avisos)} disparos, {len(faltan)} sin grabar.")
        if g.meta.get("prompt") != hash_prompt(sala):
            print("OJO: el prompt ha cambiado desde la grabación; vuelve a pasar «noche».")
        sys.exit(1 if faltan else 0)

    if a.orden == "directo":
        g = Grabacion()
        det, vig = pasar_noche(lambda av: g.buscar(av) or Resultado(None, "sin red"), hasta_min=a.minuto)
        foto = vig.foto_de(det, a.persona)
        if not foto:
            sys.exit(f"{a.persona} no está en la sala en el minuto {a.minuto:g}.")
        print(f"Minuto {a.minuto:g}: {sala.nombre(a.persona)} {foto['lector']['estado']}, "
              f"{len(foto['candidatos'])} candidatos. Pregunto a Claude…", flush=True)
        r = preguntar(sala, foto, en_directo=lambda tipo, texto: print(texto, end="", flush=True) if tipo == "razona" else None)
        print()
        print(r.decision, r.errores, f"{r.segundos} s", f"{r.dolares} $", r.uso)


if __name__ == "__main__":
    main()

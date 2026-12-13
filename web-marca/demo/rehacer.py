"""Rehace la demo pública (web-marca/demo/) a partir del servidor de la demo.

Guarda en datos/ lo que responde cada ruta /api/... que piden el móvil (R066 y R051) y el organizador,
y copia sus páginas de app/web/estatico/ cambiando las rutas para que funcionen bajo /demo/.
Las llamadas a /api/ las contesta demo-api.js con esos JSON: en la web publicada no hay servidor.

    python app/web/servidor.py --puerto 8034          # y esperar a que prepare la noche
    python web-marca/demo/rehacer.py --servidor http://127.0.0.1:8034
"""
import argparse
import json
import shutil
import time
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
ESTATICO = RAIZ / "app" / "web" / "estatico"
PERSONAS = ("R066", "R051")     # Ignacio y Andrés, el caso de la demo


def rutas() -> list[str]:
    fijas = ["organizador", "lazo", "calor", "ediciones"]
    por_persona = [f"{r}/{p}" for p in PERSONAS for r in ("persona", "nova", "avisos", "presentaciones", "valoracion")]
    return fijas + por_persona + [f"lazo?p={p}" for p in PERSONAS]


def archivo(ruta: str) -> str:
    """El mismo nombre que calcula demo-api.js: persona/R066 → persona-R066, lazo?p=R066 → lazo-R066."""
    camino, _, query = ruta.partition("?")
    nombre = camino.replace("/", "-")
    return nombre + ("-" + query.split("=", 1)[1] if query.startswith("p=") else "")


def pedir(servidor: str, ruta: str):
    with urllib.request.urlopen(f"{servidor}/api/{ruta}", timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def guardar_datos(servidor: str) -> None:
    datos = AQUI / "datos"
    datos.mkdir(exist_ok=True)
    for _ in range(120):                         # la noche tarda en prepararse: sin ella no hay mapa de calor
        try:
            if pedir(servidor, "calor").get("listo"):
                break
        except OSError:                          # aún arrancando
            pass
        time.sleep(2)
    else:
        raise SystemExit("El servidor no ha terminado de preparar la noche")
    nombres = {}
    for ruta in rutas():
        x = pedir(servidor, ruta)
        (datos / f"{archivo(ruta)}.json").write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        if ruta.startswith("persona/"):          # nombre y rol de quien sale en las presentaciones
            for r in x["recomendaciones"] + x["resumen"].get("coincidiste", []):
                nombres[r["persona"]] = {"nombre": r["nombre"], "rol": r.get("rol", "")}
    perfiles = {p["id"]: p for p in json.loads((RAIZ / "app" / "motor" / "salida" / "perfiles.json").read_text(encoding="utf-8"))}
    for p in PERSONAS:
        nombres[p] = {"nombre": perfiles[p]["nombre"], "rol": perfiles[p].get("rol", "")}
    (datos / "nombres.json").write_text(json.dumps(nombres, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"datos/: {len(rutas())} rutas y {len(nombres)} nombres")


def cambiar(texto: str, cambios: list[tuple[str, str]], donde: str) -> str:
    for viejo, nuevo in cambios:
        if viejo not in texto:
            raise SystemExit(f"{donde}: no encuentro «{viejo[:60]}»; revisa rehacer.py")
        texto = texto.replace(viejo, nuevo)
    return texto


def copiar_paginas() -> None:
    destino = AQUI / "estatico"
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "vendor").mkdir(parents=True)
    shutil.copytree(ESTATICO / "logo", destino / "logo")
    shutil.copy2(ESTATICO / "vendor" / "force-graph.min.js", destino / "vendor")
    shutil.copy2(ESTATICO / "base.css", destino)
    shutil.copy2(ESTATICO / "red.js", destino)

    leer = lambda n: (ESTATICO / n).read_text(encoding="utf-8")
    rutas_web = [("/estatico/", "/demo/estatico/")]
    (destino / "movil.js").write_text(cambiar(leer("movil.js"), rutas_web, "movil.js"), encoding="utf-8")
    (destino / "comun.js").write_text(cambiar(leer("comun.js"), [
        ('const PANTALLAS = { "1": "/", "2": "/movil?p=R066&marco=1", "3": "/organizador", "4": "/logs" };',
         'const PANTALLAS = { "1": "/demo/", "2": "/demo/movil.html?p=R066&marco=1", "3": "/demo/organizador.html" };'),
        ('[["1", "Sala"], ["2", "Al salir"], ["3", "Organizador"], ["4", "Logs"]]', '[["1", "Inicio"], ["2", "Al salir"], ["3", "Organizador"]]'),
        ('["1 2 3 4", "Sala, Al salir, Organizador y Logs"]', '["1 2 3", "Inicio de la demo, Al salir y Organizador"]'),
    ], "comun.js"), encoding="utf-8")

    # demo-api.js va lo primero del <head>, antes que cualquier fetch.
    primero = [('<meta charset="utf-8">', '<meta charset="utf-8">\n<script src="/demo/demo-api.js"></script>')]
    (AQUI / "movil.html").write_text(cambiar(leer("movil.html"), primero + rutas_web, "movil.html"), encoding="utf-8")
    (AQUI / "organizador.html").write_text(cambiar(leer("organizador.html"), primero + rutas_web + [
        ('<div class="modelo">Se responde con las cifras de esta pantalla. Sin nombres.</div>',
         '<div class="modelo">En la demo pública las preguntas no están: solo en la demo en directo.</div>'),
    ], "organizador.html"), encoding="utf-8")
    print("páginas copiadas: movil.html, organizador.html y estatico/")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--servidor", default="http://127.0.0.1:8034")
    ap.add_argument("--solo-paginas", action="store_true", help="no pedir nada al servidor; solo copiar las páginas")
    a = ap.parse_args()
    if not a.solo_paginas:
        guardar_datos(a.servidor.rstrip("/"))
    copiar_paginas()

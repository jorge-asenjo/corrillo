"""La sala dibujada desde la Imou, con la gente de las pistas, grabada a vídeo de 25/s.

    python app/web/servidor.py --camara --puerto 8010          # antes, en otra consola
    python -m app.vision.video_digital PISTAS.npz SALIDA.mp4 --desde 19:52:55 --hasta 19:53:55 --foco 2.0,5.5
    python -m app.vision.video_digital PISTAS.npz CARPETA --desde ... --hasta ... --fotos 0,250   # fotogramas sueltos

Abre la sala en un Chromium sin ventana (Playwright) a 1920×1080 con ?vista=camara&grabar=1: la misma
proyección que la cámara, sin el barril de la lente. Cada figura va donde dicen las pistas de video_pistas,
con su postura (de pie, silla o suelo), y el reloj avanza a pasos fijos de 1/25 s (grabadora.js). Las
capturas van directas a ffmpeg: no se guarda ningún fotograma. --foco es hacia dónde miran los que están
sentados o quietos (la charla), en metros del plano. Todo lo que sale va fuera del repo.
"""
import argparse
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from .video_pistas import FPS, a_segundos

TIPOS = {"pie": 0, "silla": 1, "suelo": 2, "puf": 3, "sofa": 4, "estirado": 5, "butaca": 6}   # la postura que entienden grabadora.js y cuerpos.js
URL = "http://localhost:8010/?vista=camara&modo=datos&grabar=1"
OCULTAR = ("header,aside,footer,.hud,#medidor{display:none!important} .mapa{position:fixed!important;inset:0!important;"
           "width:100vw!important;height:100vh!important;margin:0!important} .mapa canvas{width:100vw!important;height:100vh!important}")


def cuadros(npz: Path, desde: float, hasta: float, unir=None, quitar=(), fijas=(), mover=None):
    """Por fotograma de 25/s, desde..hasta: [pista, x, y, postura] de cada pista que está en la sala.
    unir {"46": 24}: la pista 46 es la 24, que se perdió un rato (el hueco se rellena en línea recta).
    quitar [43]: pistas que no son nadie (una persona contada dos veces, alguien fuera de la imagen).
    fijas: pistas colocadas a mano, que nunca se quitan por ir pegadas a otra.
    mover {"8": [x, y]}: dónde está la pista en el primer fotograma; se desplaza entera lo mismo."""
    z = np.load(npz)
    n_pistas = sorted({int(k.split("_")[0]) for k in z.files})
    tq = np.round(np.arange(np.ceil(desde * FPS), np.floor(hasta * FPS) + 1) / FPS, 4)
    P = np.full((len(n_pistas), len(tq), 2), np.nan)
    E = np.zeros((len(n_pistas), len(tq)), int)
    for a, n in enumerate(n_pistas):
        t, xy, post = z[f"{n}_t"], z[f"{n}_xy"], z[f"{n}_postura"]
        i = np.searchsorted(t, tq - 1e-3)
        ok = (i < len(t)) & (np.abs(t[np.minimum(i, len(t) - 1)] - tq) < 1e-3)
        P[a, ok] = xy[i[ok]]
        E[a, ok] = post[i[ok]]
    fila = {n: a for a, n in enumerate(n_pistas)}
    for b, a in (unir or {}).items():
        if int(b) not in fila or int(a) not in fila:
            continue
        a, b = fila[int(a)], fila[int(b)]
        nueva = np.isnan(P[a, :, 0]) & ~np.isnan(P[b, :, 0])
        P[a, nueva], E[a, nueva] = P[b, nueva], E[b, nueva]
        P[b], E[b] = np.nan, 0
        hay = np.flatnonzero(~np.isnan(P[a, :, 0]))
        for k0, k1 in zip(hay[:-1], hay[1:]):
            if k1 - k0 > 1:                                  # el rato perdido, en línea recta y con la postura de antes
                w = (np.arange(k0 + 1, k1) - k0)[:, None] / (k1 - k0)
                P[a, k0 + 1:k1] = P[a, k0] * (1 - w) + P[a, k1] * w
                E[a, k0 + 1:k1] = E[a, k0]
    for n in quitar:
        if int(n) in fila:
            P[fila[int(n)]] = np.nan
    for n, xy in (mover or {}).items():
        if int(n) in fila:
            a = fila[int(n)]
            hay = np.flatnonzero(~np.isnan(P[a, :, 0]))
            if len(hay):
                P[a] += np.asarray(xy, float) - P[a, hay[0]]
    fijas = {fila[int(n)] for n in fijas if int(n) in fila}
    # Dos pistas que van juntas (a menos de 0,45 m la mayor parte del rato) son la misma persona contada dos
    # veces: mientras coinciden, queda la más larga.
    largo = (~np.isnan(P[:, :, 0])).sum(1)
    for a in range(len(n_pistas)):
        for b in range(len(n_pistas)):
            if a == b or a in fijas or largo[a] > largo[b] or (largo[a] == largo[b] and a > b):
                continue
            ambos = ~np.isnan(P[a, :, 0]) & ~np.isnan(P[b, :, 0])
            if ambos.sum() < 10:
                continue
            d = np.hypot(*(P[a, ambos] - P[b, ambos]).T)
            if (d < 0.45).mean() > 0.5:
                quita = ambos.copy()
                quita[ambos] = d < 0.7
                P[a, quita] = np.nan
    out = [[] for _ in tq]
    for a, n in enumerate(n_pistas):
        for k in np.flatnonzero(~np.isnan(P[a, :, 0])):
            out[k].append([n, round(float(P[a, k, 0]), 3), round(float(P[a, k, 1]), 3), int(E[a, k])])
    return out


async def grabar(datos, salida: Path, url: str, fotos=None, crf=16, modelos=None):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = await b.new_page(viewport={"width": 1920, "height": 1080})
        if modelos:                                         # los cuerpos 3D (cuerpos.js), servidos desde fuera del repo
            async def servir(ruta):
                f = Path(modelos) / ruta.request.url.split("/modelos/", 1)[1].split("?")[0]
                await ruta.fulfill(path=str(f)) if f.exists() else await ruta.fulfill(status=404)
            await pg.route("**/modelos/**", servir)
            url += "&cuerpos=1"
        pg.on("console", lambda m: m.type == "error" and print("página:", m.text, flush=True))
        await pg.goto(url)
        await pg.wait_for_function("typeof GRABADORA !== 'undefined' && GRABADORA.listo()", timeout=90000)
        await pg.add_style_tag(content=OCULTAR)
        await pg.wait_for_timeout(2500)                     # la calibración, las figuras y las letras
        await pg.evaluate("d => GRABADORA.cargar(d)", datos)
        n = len(datos["cuadros"])
        if fotos is not None:
            salida.mkdir(parents=True, exist_ok=True)
            for k in fotos:
                await pg.evaluate(f"GRABADORA.ir({k})")
                await pg.screenshot(path=str(salida / f"digital_{k:05d}.png"))
            await b.close()
            return
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(int(FPS)),
                               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
                               "-r", str(int(FPS)), str(salida)], stdin=subprocess.PIPE)
        import time
        t0 = time.time()
        for k in range(n):
            await pg.evaluate(f"GRABADORA.ir({k})")
            ff.stdin.write(await pg.screenshot(type="png"))
            if k % 125 == 0:
                print(f"{k}/{n} fotogramas, {(time.time() - t0) / (k + 1) * 1000:.0f} ms cada uno", flush=True)
        ff.stdin.close()
        ff.wait()
        await b.close()


def corrillos(datos):
    """Los corrillos de cada fotograma, con el Detector del servidor (app/simulador), sobre las posiciones que
    pinta la grabadora: quien está sentado, en su sitio fijo (pos)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulador"))
    from detector import Detector
    det, pos, out = Detector(), datos.get("pos", {}), []
    for k, cuadro in enumerate(datos["cuadros"]):
        puntos = []
        for n, x, y, p in cuadro:
            if p > 0 and str(n) in pos:
                x, y = pos[str(n)]
            puntos.append({"pista": n, "x": x, "y": y})
        det.paso({"t": k / FPS, "puntos": puntos})
        out.append(det.corrillos_ahora())
    return out


# Cuánto se tarda en levantarse (o sentarse) desde cada asiento, en segundos: silla, suelo, puf, sofá, estirado, butaca.
DURA = {1: 2.4, 2: 4.0, 3: 2.8, 4: 2.8, 5: 5.0, 6: 2.8}
# Dónde queda de pie, delante del asiento (m): sobre sus pies, que antes de levantarse se echan hacia atrás.
DELANTE = {1: 0.22, 2: 0.45, 3: 0.3, 4: 0.3, 5: 0.45, 6: 0.3}


def levantar(datos, conf, desde: float):
    """Quién se levanta (o se sienta) y cuándo, para que grabadora.js lo anime como una persona y no de golpe.
    La postura de las pistas va a saltos: los ratos sentado o de pie de menos de 2,5 s no cuentan. Mientras se
    levanta sigue en su asiento; después queda de pie delante de él y echa a andar hacia su pista.
    conf (ajustes «levantar»):
      suelo ["HH:MM:SS", s]: los del suelo que se levantan empiezan a la vez, dentro de esa ventana.
      pistas {"900": "HH:MM:SS"}: cuándo empieza a levantarse alguien (también los extra, que no tienen pista).
      fin {"900": "HH:MM:SS"}: desde cuándo ya no está (sale de la imagen)."""
    cuadros, tipos, pos = datos["cuadros"], datos.get("tipos", {}), datos.get("pos", {})
    foco, angs = datos.get("foco"), datos.get("angulos", {})
    a_k = lambda h: round((a_segundos(h) - desde) * FPS)
    fin = {int(n): a_k(h) for n, h in conf.get("fin", {}).items()}
    filas = {}
    for k in range(len(cuadros)):
        cuadros[k] = [f for f in cuadros[k] if k < fin.get(f[0], 1 << 30)]
        for f in cuadros[k]:
            f += [k, f[3]]                                     # f[4]: el fotograma; f[5]: la postura de la pista
            if f[3] > 0 and str(f[0]) in tipos:
                f[3] = tipos[str(f[0])]
            filas.setdefault(f[0], []).append(f)
    MIN = round(2.5 * FPS)
    grupo = (a_k(conf["suelo"][0]), round(conf["suelo"][1] * FPS)) if conf.get("suelo") else None
    manual = {int(n): a_k(h) for n, h in conf.get("pistas", {}).items()}

    def tramos(sent):
        t, i = [], 0
        while i < len(sent):
            j = i
            while j < len(sent) and sent[j] == sent[i]:
                j += 1
            t.append((i, j, sent[i]))
            i = j
        return t

    eventos = {}
    for n, fs in filas.items():
        sent = [f[3] > 0 for f in fs]
        while True:                                            # los tramos cortos del medio, al estado de al lado
            cortos = [r for r in tramos(sent)[1:-1] if r[1] - r[0] < MIN]
            if not cortos:
                break
            r = min(cortos, key=lambda r: r[1] - r[0])
            sent[r[0]:r[1]] = [not r[2]] * (r[1] - r[0])
        t, lista = tramos(sent), []
        for idx, (i0, i1, s) in enumerate(t):
            if not s:
                for f in fs[i0:i1]:
                    f[3] = 0
                continue
            # Los ajustes a mano (tipo de asiento y sitio) son del primer rato sentado; si se vuelve a sentar,
            # es donde y como dice la pista.
            a_mano = idx == 0
            ps = [f[3] if a_mano else f[5] for f in fs[i0:i1]]
            ps = [v for v in ps if v > 0] or [tipos.get(str(n), 1) if a_mano else 1]
            tipo = max(set(ps), key=ps.count)
            sx, sy = (a_mano and pos.get(str(n))) or np.median([[f[1], f[2]] for f in fs[i0:i1]], axis=0).tolist()
            ang = angs.get(str(n))
            if ang is None:
                ang = float(np.arctan2(foco[1] - sy, foco[0] - sx)) if foco else 0.0
            px, py = sx + np.cos(ang) * DELANTE[tipo], sy + np.sin(ang) * DELANTE[tipo]
            d = round(DURA[tipo] * (0.9 + 0.2 * ((n * 2654435761) % 1000) / 1000) * FPS)
            ultimo, k_ini = idx == len(t) - 1, fs[i0][4]
            sube = not ultimo or n in manual
            if sube:
                k0 = fs[i1][4] - round(0.55 * d) if not ultimo else k_ini
                if n in manual:
                    k0 = manual[n]
                elif grupo and tipo in (2, 5) and k_ini <= grupo[0] + grupo[1]:
                    k0 = grupo[0] + round(grupo[1] * ((n * 40503) % 997) / 997)
                k0 = max(k0, k_ini)
                lista.append([k0, d, 1, tipo, round(sx, 3), round(sy, 3)])
            if idx > 0:
                lista.append([k_ini - round(0.6 * d), d, -1, tipo, round(sx, 3), round(sy, 3)])
            for f in fs[i0:i1]:
                if sube and f[4] >= k0 + d:                    # ya de pie, delante del asiento
                    f[1], f[2], f[3] = round(px, 3), round(py, 3), 0
                else:
                    f[1], f[2], f[3] = round(sx, 3), round(sy, 3), tipo
            if sube and not ultimo:                            # si se levanta más tarde que la pista, sigue sentado hasta entonces
                for f in fs[i1:]:
                    if f[4] >= k0 + d:
                        break
                    f[1], f[2], f[3] = round(sx, 3), round(sy, 3), tipo
        if lista:
            eventos[str(n)] = lista
    for c in cuadros:
        for f in c:
            del f[4:]
    datos["eventos"] = eventos


def preparar(pistas, desde: str, hasta: str, ajustes=None, foco=None, alejar=None):
    """Lo que se le pasa a GRABADORA.cargar: los fotogramas y los ajustes a mano del vídeo.
    alejar "HH:MM:SS,segundos": desde cuándo y en cuánto pasa la cámara de la Imou a la vista de la demo,
    donde se encienden los corrillos y las líneas."""
    aj = json.loads(Path(ajustes).read_text(encoding="utf-8")) if ajustes else {}
    fijas = set(aj.get("pos", {})) | set(aj.get("mover", {}))
    datos = {"fps": FPS, "cuadros": cuadros(Path(pistas), a_segundos(desde), a_segundos(hasta),
                                            aj.get("unir"), aj.get("quitar", ()), fijas, aj.get("mover"))}
    if aj:
        datos["tipos"] = {k: TIPOS[v] for k, v in aj.get("tipos", {}).items()}
        datos["pos"] = aj.get("pos", {})
        datos["ropa"] = aj.get("ropa", {})                               # [arriba, abajo] de lo que llevan de verdad
        datos["angulos"] = dict(aj.get("angulos", {}))                  # hacia dónde mira cada pista (rad), si se sabe
        datos["inclina"] = dict(aj.get("inclina", {}))                  # cabeza y hombros echados [dx, dy] m, como la persona real
        datos["talla"] = dict(aj.get("talla", {}))                      # estatura (1 = 1,63 m a la cabeza), medida en la imagen
        datos["piernas"] = dict(aj.get("piernas", {}))                  # rodillas y pies de los sentados, medidos en la imagen
        datos["piernas_pie"] = dict(aj.get("piernas_pie", {}))          # y de los que están quietos de pie
        datos["inclina_cabeza"] = dict(aj.get("inclina_cabeza", {}))    # la cabeza aparte de los hombros [dx, dy, dz] m
        datos["ancho"] = dict(aj.get("ancho", {}))                      # media anchura de hombros (m), medida en la imagen
        for i, (x, y, tipo, *resto) in enumerate(aj.get("extra", [])):   # quien no tiene pista (tapado o cortado por el borde)
            for c in datos["cuadros"]:
                c.append([900 + i, x, y, TIPOS[tipo]])
            if resto:
                datos["angulos"][str(900 + i)] = resto[0]
            if len(resto) > 1:
                datos["inclina"][str(900 + i)] = resto[1]
    if foco:
        datos["foco"] = [float(v) for v in foco.split(",")]
    if aj.get("levantar") is not None:
        levantar(datos, aj["levantar"], a_segundos(desde))
    if alejar:
        t, dur = alejar.split(",")
        k0 = round((a_segundos(t) - a_segundos(desde)) * FPS)
        datos["alejar"] = [k0, k0 + round(float(dur) * FPS)]
        datos["corrillos"] = corrillos(datos)
    return datos


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pistas", help="el .npz de video_pistas")
    ap.add_argument("salida", help="el .mp4 (o la carpeta, con --fotos)")
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta", required=True)
    ap.add_argument("--foco", help="x,y en metros: hacia dónde miran los sentados")
    ap.add_argument("--fotos", help="solo estos fotogramas (números desde --desde), como PNG")
    ap.add_argument("--url", default=URL)
    ap.add_argument("--crf", type=int, default=16)
    ap.add_argument("--ajustes", help="JSON hecho a mano para un vídeo: tipos de asiento, sitios corregidos, gente que falta, "
                                      "pistas que unir y pistas que quitar")
    ap.add_argument("--alejar", help="HH:MM:SS,segundos: la cámara se aleja a la vista de la demo y se encienden los corrillos")
    ap.add_argument("--modelos", help="carpeta con los modelos de Quaternius (anim.glb y los cuerpos): personas en 3D")
    a = ap.parse_args()
    datos = preparar(a.pistas, a.desde, a.hasta, a.ajustes, a.foco, a.alejar)
    print(f"{len(datos['cuadros'])} fotogramas, hasta {max(map(len, datos['cuadros']))} personas a la vez", flush=True)
    fotos = [int(v) for v in a.fotos.split(",")] if a.fotos else None
    asyncio.run(grabar(datos, Path(a.salida), a.url, fotos, a.crf, a.modelos))


if __name__ == "__main__":
    main()

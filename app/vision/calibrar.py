"""Ajusta el modelo de la cámara a puntos medidos en la sala y lo guarda en calibracion.json.

  .venv\\Scripts\\python -m app.vision.calibrar            # ajusta con puntos.json y enseña el error de cada punto

puntos.json tiene:
- "puntos": un punto de la sala con sus metros (x, y, z) y dónde sale en la imagen (u, v, a 2880×1620).
- "aristas": una arista vertical (un pilar) en (x, y) y dos píxeles de su línea en la imagen (u0, v0, u1, v1).
- "personas": alguien de pie en (x, y), con los píxeles de sus pies (u, v) y, si se sabe, su altura y lo alto
  de su cabeza (vc). Salen de «python -m app.vision.calibrar persona X Y [ALTURA]».
Las medidas de la cámara de casa.json (posición y altura) entran como previas con su margen.
"""
import json
import sys
import time

import numpy as np
from scipy.optimize import least_squares

from .geometria import AQUI, NOMBRES, Camara, casa

PUNTOS = AQUI / "puntos.json"
W, H = 2880, 1620


def leer():
    return json.loads(PUNTOS.read_text(encoding="utf-8")) if PUNTOS.exists() else {}


def residuos(v, datos, previa, sig):
    cam = Camara.desde_vector(v, W, H)
    r = []
    for p in datos.get("puntos", []):
        uv = cam.proyectar([p["x"], p["y"], p.get("z", 0.0)])[0]
        r += list((uv - [p["u"], p["v"]]) / p.get("px", 6.0))
    for a in datos.get("aristas", []):
        d = np.array([a["u1"] - a["u0"], a["v1"] - a["v0"]], float)
        n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        for z in (0.0, 1.0, 2.0, 2.6):
            uv = cam.proyectar([a["x"], a["y"], z])[0]
            r.append(float(np.dot(uv - [a["u0"], a["v0"]], n)) / 6.0)
    for p in datos.get("personas", []):
        uv = cam.proyectar([p["x"], p["y"], 0.0])[0]
        r += list((uv - [p["u"], p["v"]]) / 12.0)
        if p.get("altura") and p.get("vc"):
            uv = cam.proyectar([p["x"], p["y"], p["altura"]])[0]
            r.append((uv[1] - p["vc"]) / 12.0)
    for tanda in datos.get("andando", []):
        # Alguien de altura conocida andando: la cabeza tiene que caer justo encima de los pies, a su altura.
        m = np.array(tanda["muestras"], float)
        if len(m):
            pies = cam.a_plano(m[:, [0, 1]], 0.0)
            P = np.column_stack([pies, np.full(len(m), tanda["altura"])])
            uv = cam.proyectar(P)
            r += list((uv[:, 1] - m[:, 2]) / 10.0)
            r += list((uv[:, 0] - m[:, 0]) / 25.0)
    r += list((v - previa) / sig)
    return np.nan_to_num(np.array(r), nan=1e3)


def ajustar(datos):
    c = casa()["camara"]
    f0 = (W / 2) / np.tan(np.radians(c["fov"] / 2))
    previa = np.array([c["x"], c["y"], c["z"], c["rumbo"], c["picado"], 0.0, f0, 0.0, 0.0])
    sig = np.array([0.08, 0.08, 0.05, 40, 20, 8, 600, 0.3, 1e-3])
    mejor = None
    for rumbo in (20, 30, 40, 50):                 # varios arranques: el ajuste no es convexo
        for picado in (10, 18, 26):
            v0 = previa.copy()
            v0[3], v0[4] = rumbo, picado
            s = least_squares(residuos, v0, args=(datos, previa, sig), method="trf", loss="soft_l1", f_scale=2.0)
            if mejor is None or s.cost < mejor.cost:
                mejor = s
    return Camara.desde_vector(mejor.x, W, H), mejor


def informe(cam, datos):
    print("Parámetros:", {k: round(cam.p[k], 3) for k in NOMBRES})
    print(f"FOV horizontal ≈ {2 * np.degrees(np.arctan(W / 2 / cam.p['f'])):.1f}°")
    errs = []
    for p in datos.get("puntos", []) + datos.get("personas", []):
        uv = cam.proyectar([p["x"], p["y"], p.get("z", 0.0)])[0]
        xy = cam.a_plano([p["u"], p["v"]], p.get("z", 0.0))[0]
        e = float(np.hypot(*(xy - [p["x"], p["y"]])))
        errs.append(e)
        print(f"  {p.get('nombre', ''):<28} medido ({p['x']:.2f},{p['y']:.2f})  sale ({xy[0]:.2f},{xy[1]:.2f})"
              f"  error {e:.2f} m  ({np.hypot(*(uv - [p['u'], p['v']])):.0f} px)")
    if errs:
        print(f"Error medio en el suelo: {np.mean(errs):.2f} m, máximo {np.max(errs):.2f} m")


def persona(x, y, altura=None, segundos=3.0):
    """Alguien de pie en (x, y): se apuntan sus pies (y su cabeza) de la detección más cercana a donde debería estar."""
    from ultralytics import YOLO

    from .fuente import Lector, url
    from .vision import MODELO
    cam = Camara.cargar(W, H)
    pred = cam.proyectar([x, y, 0])[0]
    modelo = YOLO(str(MODELO))
    lector = Lector(url())
    lector.start()
    n, pies, cab = 0, [], []
    t0 = time.time()
    while time.time() - t0 < segundos + 3:
        img, _, n = lector.esperar(n)
        if img is None:
            continue
        if time.time() - t0 < 1.5 and not pies:
            pass
        r = modelo.predict(img, imgsz=960, classes=[0], conf=0.3, verbose=False)[0]
        cajas = r.boxes.xyxy.cpu().numpy()
        if not len(cajas):
            continue
        piesc = np.stack([(cajas[:, 0] + cajas[:, 2]) / 2, cajas[:, 3]], 1)
        i = int(np.argmin(np.hypot(*(piesc - pred).T))) if not np.isnan(pred).any() else int(np.argmax(cajas[:, 3]))
        pies.append(piesc[i])
        cab.append(cajas[i, 1])
        if len(pies) >= 25:
            break
    lector.parar()
    if not pies:
        sys.exit("No he visto a nadie.")
    pies = np.median(np.array(pies), 0)
    d = leer()
    d.setdefault("personas", []).append({"nombre": f"persona en ({x},{y})", "x": x, "y": y,
                                         "u": round(float(pies[0]), 1), "v": round(float(pies[1]), 1),
                                         **({"altura": altura, "vc": round(float(np.median(cab)), 1)} if altura else {})})
    PUNTOS.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Apuntado: pies en ({pies[0]:.0f}, {pies[1]:.0f}); antes del ajuste, la cámara lo ponía en "
          f"{np.round(cam.a_plano(pies, 0)[0], 2)}")


def andar(altura, segundos=60.0):
    """Una sola persona anda por la zona; se apuntan los píxeles de sus pies y de su cabeza (solo números)."""
    from ultralytics import YOLO

    from .fuente import Lector, url
    from .vision import MODELO, zona_por_defecto
    import cv2
    cam = Camara.cargar(W, H)
    zona = np.array(zona_por_defecto(), np.float32)
    modelo = YOLO(str(MODELO))
    lector = Lector(url())
    lector.start()
    n, muestras, t0, t_ult = 0, [], time.time(), 0.0
    print(f"Grabando números {segundos:.0f} s: que ande una sola persona por la zona.")
    while time.time() - t0 < segundos:
        img, t, n = lector.esperar(n)
        if img is None or t - t_ult < 0.25:
            continue
        r = modelo.predict(img, imgsz=960, classes=[0], conf=0.5, verbose=False)[0]
        buenas = []
        for x1, y1, x2, y2 in r.boxes.xyxy.cpu().numpy():
            if y1 < 8 or y2 > H - 10 or x1 < 10 or x2 > W - 10:
                continue
            xy = cam.a_plano([(x1 + x2) / 2, y2], 0.0)[0]
            if not np.isnan(xy).any() and cv2.pointPolygonTest(zona, (float(xy[0]), float(xy[1])), False) >= 0:
                buenas.append([(x1 + x2) / 2, y2, y1])
        if len(buenas) == 1:
            muestras.append([round(float(v), 1) for v in buenas[0]])
            t_ult = t
            if len(muestras) % 20 == 0:
                print(f"  {len(muestras)} muestras")
    lector.parar()
    d = leer()
    d.setdefault("andando", []).append({"altura": altura, "muestras": muestras})
    PUNTOS.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Apuntadas {len(muestras)} muestras.")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args and args[0] == "persona":
        persona(float(args[1]), float(args[2]), float(args[3]) if len(args) > 3 else None)
        return
    if args and args[0] == "andar":
        andar(float(args[1]), float(args[2]) if len(args) > 2 else 60.0)
        return
    datos = leer()
    cam, sol = ajustar(datos)
    informe(cam, datos)
    if "--probar" not in args:
        cam.guardar({"nota": "Ajustado con app/vision/puntos.json (python -m app.vision.calibrar)",
                     "zona": datos.get("zona")} if datos.get("zona") else
                    {"nota": "Ajustado con app/vision/puntos.json (python -m app.vision.calibrar)"})
        print("Guardado en", (AQUI / "calibracion.json").relative_to(AQUI.parent.parent))


if __name__ == "__main__":
    main()

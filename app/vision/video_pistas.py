"""De las detecciones de video_detectar a pistas en metros: postura, posición, seguimiento y suavizado.

    python -m app.vision.video_pistas ~/corrillo-video/det ~/corrillo-video/pistas
    python -m app.vision.video_pistas DET SALIDA --desde 19:46:30 --hasta 19:47:40

Para el montaje, en diferido y con el vídeo entero delante (vision.py sigue siendo el directo):

1. **Situar cada detección con lo que se vea.** La cabeza (lo alto de la caja), los hombros y las caderas
   de una persona están en una vertical, a alturas conocidas sobre la cadera (0,85 y 0,50 m, por su
   estatura). Con dos o tres de ellas, el rayo de cada una da a la vez la distancia y la altura de la
   cadera: unos 0,9 m de pie, 0,45 en una silla o un sofá, 0,15 en el suelo. Si se ven los tobillos, el
   suelo da la distancia exacta a los pies y, con ella, a qué altura queda la cadera encima de ellos.
2. **Seguir en la imagen**, fotograma a fotograma, por solape de cajas (en el vídeo hay huecos de hasta
   4 s en los que la cámara no mandó imagen: quien está quieto se sigue igual; quien anda, en el paso 3).
3. **Unir tramos en metros**: el final de uno con el principio de otro si da tiempo a llegar andando (tras
   la lámpara o el pilar, tras un hueco del vídeo). Fuera lo corto, lo flojo y lo que cae fuera del suelo.
4. **De pie o sentado** por pista, con lo más probable de todo el recorrido (Viterbi): no cambia por un
   fotograma raro.
5. **Posición final**: de pie, los pies (o la cabeza con la estatura medida de esa pista); sentado, las
   caderas a la altura de su asiento (la mediana de todo el rato sentado). Huecos rellenados y suavizado
   hacia delante y hacia atrás; quien está sentado no se mueve de su sitio.

Sale un .npz para el montaje (por fotograma de 25/s: pistas, posición, postura y la caja de la imagen) y un
CSV con t, pista, x, y y postura. Solo números: ni imágenes ni apariencia (el seguimiento es por posición).
"""
import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from .geometria import Camara, casa

H_IMG, W_IMG = 1620, 2880
FPS = 25.0
# Alturas sobre la cadera de lo alto de la cabeza (la caja llega al pelo) y de los hombros. De pie, las de
# una persona de 1,75 m. Sentado se ven más cortas (espalda echada, cabeza hacia el móvil): medidas el 12-dic
# en 8 personas sentadas en sillas, puf y suelo, con su asiento conocido (0,63-0,78 y 0,31-0,47).
O_PIE = (0.85, 0.52)
O_SENTADO = (0.70, 0.39)
O_CABEZA, O_HOMBROS = O_PIE
POSTURAS = ("pie", "silla", "suelo")
CADERA = {"pie": 0.92, "silla": 0.47, "suelo": 0.14}            # altura típica de la cadera
TOBILLO = 0.07
# Suelo donde puede haber alguien (con holgura): para descartar reflejos y gente al otro lado del cristal.
SUELO = [[-0.3, -0.3], [12.4, -0.3], [12.4, 13.6], [12.6, 13.6], [12.6, 20.0], [4.2, 20.0], [4.2, 10.5], [-0.3, 10.5]]
# La sala (paredes): quien cae fuera se acerca a la cámara por su rayo hasta quedar dentro. Al fondo, la
# pared verde en x ≈ 11,5 (lo que ve la cámara); junto a la tele, casa.json (y = 7,4): quien la cámara pone
# un poco más allá (el ponente) queda delante de la tele, que es donde está.
SALA = [[0.15, 0.15], [11.35, 0.15], [11.35, 9.3], [9.0, 11.1], [9.0, 13.5], [4.55, 13.5], [4.55, 7.25], [0.15, 7.25]]


# ---------------------------------------------------------------- carga

def cargar(carpeta: Path, desde=None, hasta=None):
    """Junta los .npz. Tiempos en segundos del día según el reloj del nombre de cada archivo."""
    ts, cu, ca, co, kp = [], [], [], [], []
    n = 0
    for f in sorted(Path(carpeta).expanduser().glob("*.npz")):
        z = np.load(f)
        b = datetime.fromisoformat(str(z["base"]))
        t = z["t"] + (b.hour * 3600 + b.minute * 60 + b.second)
        if desde is not None and (t[-1] < desde - 30 or t[0] > hasta + 30):
            continue
        ts.append(t), cu.append(z["cuadro"] + n), ca.append(z["caja"]), co.append(z["conf"]), kp.append(z["kp"])
        n += len(t)
    if not ts:
        raise SystemExit("No hay detecciones en ese rato.")
    T = np.concatenate(ts)
    d = {"T": T, "cuadro": np.concatenate(cu), "caja": np.concatenate(ca), "conf": np.concatenate(co),
         "kp": np.concatenate(kp)}
    orden = np.argsort(T, kind="stable")
    if not np.all(orden == np.arange(len(T))):            # por si los trozos no venían en orden
        inv = np.empty_like(orden)
        inv[orden] = np.arange(len(T))
        d["T"] = T[orden]
        d["cuadro"] = inv[d["cuadro"]]
        o2 = np.argsort(d["cuadro"], kind="stable")
        for k in ("cuadro", "caja", "conf", "kp"):
            d[k] = d[k][o2]
    return quitar_repetidas(d)


def quitar_repetidas(d):
    """El detector a veces da dos cajas para la misma persona (el cuerpo entero y medio cuerpo) que no se
    solapan lo bastante para que las junte. Si en un mismo fotograma dos cajas que se tocan tienen la cabeza
    en el mismo sitio, es una sola persona: queda la de más confianza."""
    cab = cabeza_img(d, np.arange(len(d["conf"])))
    caja, conf, cuadro = d["caja"], d["conf"], d["cuadro"]
    alto = caja[:, 3] - caja[:, 1]
    quitar = np.zeros(len(conf), bool)
    cortes = np.flatnonzero(np.diff(cuadro)) + 1
    for g in np.split(np.arange(len(conf)), cortes):
        if len(g) < 2:
            continue
        dd = np.hypot(*(cab[g][:, None, :] - cab[g][None, :, :]).transpose(2, 0, 1))
        lim = 0.1 * np.maximum(alto[g][:, None], alto[g][None, :])
        io = _iou(caja[g], caja[g])
        par = (dd < lim) & (io > 0.15)
        np.fill_diagonal(par, False)
        for i, j in zip(*np.nonzero(np.triu(par))):
            a, b = g[i], g[j]
            quitar[b if conf[a] >= conf[b] else a] = True
    if not quitar.any():
        return d
    vale = ~quitar
    nuevo = {k: d[k][vale] for k in ("cuadro", "caja", "conf", "kp")}
    nuevo["T"] = d["T"]
    return nuevo


# ---------------------------------------------------------------- 1. situar cada detección

def _media(kp, vis, idx):
    m = vis[:, idx]
    n = m.sum(1)
    x = (kp[:, idx, 0] * m).sum(1) / np.maximum(n, 1)
    y = (kp[:, idx, 1] * m).sum(1) / np.maximum(n, 1)
    return np.stack([x, y], 1), n > 0


def partes(d):
    kp, caja = d["kp"], d["caja"]
    vis = (kp[:, :, 2] > 0.5) & (kp[:, :, 1] < H_IMG - 8) & (kp[:, :, 0] > 3) & (kp[:, :, 0] < W_IMG - 3)
    cab, cab_ok = _media(kp, vis, [0, 1, 2, 3, 4])
    hom, hom_ok = _media(kp, vis, [5, 6])
    cad, cad_ok = _media(kp, vis, [11, 12])
    rod, rod_ok = _media(kp, vis, [13, 14])
    tob, tob_ok = _media(kp, vis, [15, 16])
    # Lo alto de la cabeza: el borde de arriba de la caja, si la cabeza se ve y la caja no está cortada
    # (por arriba de la imagen o por la lámpara, que deja la caja a la altura de su borde).
    ycab_min = np.where(vis[:, :5], kp[:, :5, 1], np.inf).min(1)
    alto_cab = cab_ok & (caja[:, 1] > 3) & (caja[:, 1] < ycab_min) & (ycab_min - caja[:, 1] < 0.35 * (caja[:, 3] - caja[:, 1]) + 20)
    top = np.stack([cab[:, 0], caja[:, 1]], 1)
    # Un tobillo en el suelo solo vale si la caja no llega al borde de abajo (cortado).
    tob_ok &= caja[:, 3] < H_IMG - 6
    return {"cabeza": (top, alto_cab), "hombros": (hom, hom_ok), "caderas": (cad, cad_ok),
            "rodillas": (rod, rod_ok), "tobillos": (tob, tob_ok), "vis": vis}


def _rayos(cam, uv):
    d = cam.rayos(uv)
    hor = np.hypot(d[:, 0], d[:, 1])
    return -d[:, 2] / hor, np.arctan2(d[:, 1], d[:, 0])          # tangente del picado y rumbo


def _ajuste(tans, oks, offs, sig, Zc):
    """Mínimos cuadrados de (D, h, s): cada parte, D·tan(picado) + h + s·o = altura de la cámara."""
    N = len(sig)
    A = np.zeros((N, 3, 3))
    b = np.zeros((N, 3))
    for nombre, o in zip(("cabeza", "hombros", "caderas"), (*offs, 0.0)):
        ok = oks[nombre]
        t = np.where(ok, tans[nombre], 0.0)
        fila = np.stack([t, np.ones(N), np.full(N, o)], 1)
        ww = ok / sig**2
        A += ww[:, None, None] * fila[:, :, None] * fila[:, None, :]
        b += ww[:, None] * fila * Zc
    # Escala (estatura) 1 ± 0,07, y la cadera, muy flojo, 0,5 ± 0,6 m: con dos partes no se dispara.
    A[:, 2, 2] += 1 / 0.07**2
    b[:, 2] += 1 / 0.07**2
    A[:, 1, 1] += 1 / 0.6**2
    b[:, 1] += 0.5 / 0.6**2
    A[:, 0, 0] += 1e-6
    theta = np.linalg.solve(A, b[:, :, None])[:, :, 0]
    cov = np.linalg.inv(A)
    return theta[:, 0], theta[:, 1], theta[:, 2], np.sqrt(np.maximum(cov[:, 1, 1], 0))


def situar(d, cam: Camara):
    """Por detección: distancia horizontal D, altura de la cadera h y escala s que mejor casan cabeza,
    hombros y caderas (con los altos de pie y con los de sentado); y, aparte, la distancia a los
    tobillos y la altura de la cadera sobre ellos."""
    p = partes(d)
    N = len(d["conf"])
    Zc = cam.C[2]
    alto = np.maximum(d["caja"][:, 3] - d["caja"][:, 1], 30)
    nok = np.zeros(N, int)
    tans, rumbos, oks = {}, {}, {}
    for nombre in ("cabeza", "hombros", "caderas"):
        uv, ok = p[nombre]
        t, r = _rayos(cam, uv)
        tans[nombre], rumbos[nombre] = t, r
        oks[nombre] = ok & np.isfinite(t)
        nok += oks[nombre]
    # Ruido de cada ecuación: ~5 px de articulación, en metros a la distancia de la persona (≥ 4 cm).
    sig = np.maximum(0.04, 5.0 / alto * 1.2)
    D, h, s, sig_h = _ajuste(tans, oks, O_PIE, sig, Zc)
    D_s, h_s, s_s, sig_hs = _ajuste(tans, oks, O_SENTADO, sig, Zc)
    # Un ajuste que sale con la cadera a más de 1,3 m o por debajo del suelo, o con una estatura imposible,
    # es que las articulaciones están mal (cortado por el borde, dos personas en una caja): no vale.
    valido = (nok >= 2) & (D > 0.3) & (D < 25) & np.isfinite(D) & (h > -0.4) & (h < 1.3) & (np.abs(s - 1) < 0.3)
    valido_s = (nok >= 2) & (D_s > 0.3) & (D_s < 25) & np.isfinite(D_s) & (h_s > -0.3) & (h_s < 1.0) & \
        (np.abs(s_s - 1) < 0.3)
    sig_D = np.zeros(N)
    # Rumbo del cuerpo: el de las caderas, si no los hombros, si no la cabeza.
    rumbo = np.where(p["caderas"][1], rumbos["caderas"], np.where(p["hombros"][1], rumbos["hombros"], rumbos["cabeza"]))
    xy = cam.C[:2] + D[:, None] * np.stack([np.cos(rumbo), np.sin(rumbo)], 1)
    # Tobillos: los pies en el suelo.
    t_a, r_a = _rayos(cam, p["tobillos"][0])
    Da = (Zc - TOBILLO) / t_a
    ok_a = p["tobillos"][1] & np.isfinite(Da) & (Da > 0.3)
    xy_pies = cam.C[:2] + Da[:, None] * np.stack([np.cos(r_a), np.sin(r_a)], 1)
    # Altura de la cadera (o de los hombros) en la vertical de los pies: ~0,9 de pie, menos sentado.
    h_sobre = np.where(p["caderas"][1], Zc - Da * tans["caderas"],
                       np.where(p["hombros"][1], Zc - Da * tans["hombros"] - O_HOMBROS, np.nan))
    h_sobre = np.where(ok_a, h_sobre, np.nan)
    # Altura de lo alto de la cabeza sobre los pies (para medir la estatura de pie).
    h_cab_pies = np.where(ok_a & p["cabeza"][1], Zc - Da * tans["cabeza"], np.nan)
    return {"D": D, "h": h, "s": s, "sig_h": sig_h, "sig_D": sig_D, "valido": valido, "xy": xy,
            "h_s": h_s, "sig_hs": sig_hs, "valido_s": valido_s,
            "rumbo": rumbo, "pies_ok": ok_a, "xy_pies": xy_pies, "h_sobre": h_sobre, "h_cab_pies": h_cab_pies,
            "tans": tans, "rumbos": rumbos, "partes": p, "nok": nok}


def xy_a_altura(cam, s_, partes_ok, alturas):
    """Posición de la vertical del cuerpo con cada parte a su altura (media de las que se vean)."""
    acc = np.zeros((len(alturas["caderas"]), 2))
    w = np.zeros(len(alturas["caderas"]))
    for nombre, peso in (("caderas", 1.0), ("hombros", 1.0), ("cabeza", 0.7)):
        t, r = s_["tans"][nombre], s_["rumbos"][nombre]
        ok = partes_ok[nombre] & np.isfinite(t)
        Di = (cam.C[2] - alturas[nombre]) / np.where(ok, t, 1.0)
        ok &= (Di > 0.2) & (Di < 30)
        pts = cam.C[:2] + Di[:, None] * np.stack([np.cos(r), np.sin(r)], 1)
        acc += np.where(ok[:, None], pts * peso, 0)
        w += ok * peso
    with np.errstate(invalid="ignore", divide="ignore"):
        return acc / w[:, None], w > 0


# ---------------------------------------------------------------- 2. seguir en la imagen

def _iou(a, b):
    x1 = np.maximum(a[:, None, 0], b[None, :, 0]); y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2]); y2 = np.minimum(a[:, None, 3], b[None, :, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    aa = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]); bb = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return inter / (aa[:, None] + bb[None, :] - inter + 1e-9)


def borde(caja):
    """Cajas cortadas por el borde izquierdo, derecho o de abajo: gente cerca de la cámara, a medias."""
    return (caja[:, 0] < 4) | (caja[:, 2] > W_IMG - 4) | (caja[:, 3] > H_IMG - 4)


def tramos(d, conf_alta=0.35, conf_min=0.15, hueco_max=4.5, conf_borde=0.25):
    """Tramos en la imagen: cada detección recibe el número de su tramo (-1 si no entra en ninguno).
    En el borde, donde se ve media persona, el detector duda más: ahí basta con menos confianza."""
    T, cuadro, caja, conf = d["T"], d["cuadro"], d["caja"], d["conf"]
    en_borde = borde(caja)
    nF = len(T)
    asig = np.full(len(conf), -1)
    por_cuadro = np.split(np.arange(len(conf)), np.searchsorted(cuadro, np.arange(1, nF)))
    act = []            # [id, caja, t, vel]
    sig = 0
    for f in range(nF):
        t = T[f]
        idx = por_cuadro[f]
        idx = idx[conf[idx] >= conf_min]
        act = [a for a in act if t - a[2] <= hueco_max]
        libres = list(range(len(act)))
        quedan = list(idx)
        for paso in (0, 1):
            dets = [i for i in quedan if (conf[i] >= conf_alta) == (paso == 0)]
            if not dets or not libres:
                continue
            P = np.array([act[k][1] + act[k][3] * min(t - act[k][2], 0.5) for k in libres])
            B = caja[dets]
            io = _iou(P, B)
            dt = np.array([t - act[k][2] for k in libres])
            umbral = np.where(dt <= 0.3, 0.3, 0.5)[:, None] + (0.1 if paso == 1 else 0.0)
            coste = np.where(io >= umbral, 1 - io, 9.0)
            fi, co = linear_sum_assignment(coste)
            usados_k, usados_d = set(), set()
            for i, j in zip(fi, co):
                if coste[i, j] >= 9.0:
                    continue
                k = libres[i]
                a = act[k]
                det = dets[j]
                dtt = max(t - a[2], 1e-3)
                v = (caja[det] - a[1]) / dtt
                a[3] = 0.6 * a[3] + 0.4 * v if dtt < 0.3 else np.zeros(4)
                a[1], a[2] = caja[det].copy(), t
                asig[det] = a[0]
                usados_k.add(i), usados_d.add(det)
            libres = [k for ii, k in enumerate(libres) if ii not in usados_k]
            quedan = [i for i in quedan if i not in usados_d]
        for i in quedan:
            if conf[i] >= (conf_borde if en_borde[i] else conf_alta):
                act.append([sig, caja[i].copy(), t, np.zeros(4)])
                asig[i] = sig
                sig += 1
    return asig


# ---------------------------------------------------------------- 3. unir tramos en metros

def _dentro(pol, xy):
    from matplotlib.path import Path as MPath
    return MPath(np.array(pol)).contains_points(xy)


def resumen_tramos(d, sit, asig):
    """Para cada tramo: tiempos, posición al empezar y al acabar (robusta) y velocidad."""
    T = d["T"][d["cuadro"]]
    xy = np.where(sit["pies_ok"][:, None] & (sit["h_sobre"] > 0.7)[:, None], sit["xy_pies"], sit["xy"])
    ok = sit["valido"] | sit["pies_ok"]
    res = {}
    for k in np.unique(asig[asig >= 0]):
        idx = np.flatnonzero((asig == k) & ok)
        if len(idx) == 0:
            continue
        tt, pp = T[idx], xy[idx]
        o = np.argsort(tt)
        tt, pp = tt[o], pp[o]
        n = min(len(tt), 8)
        ini, fin = np.median(pp[:n], 0), np.median(pp[-n:], 0)
        v = np.zeros(2)
        m = tt >= tt[-1] - 1.0
        if m.sum() >= 5 and tt[m][-1] - tt[m][0] > 0.4:
            v = np.polyfit(tt[m] - tt[-1], pp[m], 1)[0]
            vn = np.hypot(*v)
            v = v * min(1.0, 1.6 / max(vn, 1e-6))
        vi = np.zeros(2)
        m = tt <= tt[0] + 1.0
        if m.sum() >= 5 and tt[m][-1] - tt[m][0] > 0.4:
            vi = np.polyfit(tt[m] - tt[0], pp[m], 1)[0]
            vn = np.hypot(*vi)
            vi = vi * min(1.0, 1.6 / max(vn, 1e-6))
        cj = d["caja"][idx][o]
        # En la imagen, que mide mejor si alguien se mueve: centro de la caja en altos de persona por segundo.
        alto = max(float(np.median(cj[:, 3] - cj[:, 1])), 40.0)
        cen = np.stack([(cj[:, 0] + cj[:, 2]) / 2, (cj[:, 1] + cj[:, 3]) / 2], 1) / alto

        def vel_img(m):
            if m.sum() < 5 or tt[m][-1] - tt[m][0] < 0.4:
                return 0.0
            return float(np.hypot(*np.polyfit(tt[m], cen[m], 1)[0]))
        res[k] = {"t0": tt[0], "t1": tt[-1], "ini": ini, "fin": fin, "v": v, "vi": vi, "n": len(idx),
                  "conf": float(np.mean(d["conf"][idx])),
                  "caja_ini": np.median(cj[:n], 0), "caja_fin": np.median(cj[-n:], 0),
                  "anda_fin": vel_img(tt >= tt[-1] - 1.0) > 0.25, "anda_ini": vel_img(tt <= tt[0] + 1.0) > 0.25}
    return res


def unir(res, hueco_max=8.0, hueco_quieto=40.0, n_corto=12):
    """Encadena tramos: el final de uno con el principio de otro (húngaro, por distancia y tiempo).
    Primero los tramos largos entre sí; los cortos (n < n_corto), que suelen ser falsos o de otro, al final.
    Quien está quieto (sentado) puede pasar mucho rato tapado: se une si reaparece en el mismo sitio."""
    ks = sorted(res, key=lambda k: res[k]["t0"])
    sig = {k: None for k in ks}
    ant = {k: None for k in ks}
    for ronda in range(4):
        fines = [k for k in ks if sig[k] is None]
        inis = [k for k in ks if ant[k] is None]
        if not fines or not inis:
            break
        C = np.full((len(fines), len(inis)), 1e6)
        t0s = np.array([res[b]["t0"] for b in inis])           # ordenados: solo los que empiezan a tiempo
        for i, a in enumerate(fines):
            A = res[a]
            j0, j1 = np.searchsorted(t0s, [A["t1"] - 0.2, A["t1"] + hueco_quieto], side="right")
            for j in range(j0, j1):
                b = inis[j]
                B = res[b]
                dt = B["t0"] - A["t1"]
                if a == b or dt <= -0.2 or dt > hueco_quieto:
                    continue
                if ronda < 2 and (A["n"] < n_corto or B["n"] < n_corto):
                    continue
                dtc = max(dt, 0.0)
                # Andando: sigue más o menos en línea recta (la predicción de uno o la del otro).
                dist = min(np.hypot(*(A["fin"] + A["v"] * dtc - B["ini"])),
                           np.hypot(*(B["ini"] - B["vi"] * dtc - A["fin"])))
                lim = 0.7 + 0.6 * dtc
                # En la imagen: de lo alto de la caja al final a lo alto al principio, en altos de persona.
                ca, cb = A["caja_fin"], B["caja_ini"]
                alto = max(ca[3] - ca[1], cb[3] - cb[1], 40)
                d_img = np.hypot((ca[0] + ca[2] - cb[0] - cb[2]) / 2, ca[1] - cb[1]) / alto
                lim_img = 0.5 + 0.6 * dtc
                quietos = not A["anda_fin"] and not B["anda_ini"]
                if quietos:
                    # Quieto antes y quieto después (sentados, el público): o es el mismo sitio, o es otro.
                    lim, lim_img = 0.5 + 0.15 * min(dtc, 2), 0.35 + 0.05 * min(dtc, 2)
                if dt > hueco_max:
                    ha, hb = ca[3] - ca[1], cb[3] - cb[1]
                    if not quietos or d_img > 0.3 or not 0.75 < ha / max(hb, 1) < 1.33:
                        continue
                if dist <= lim and d_img <= lim_img:
                    C[i, j] = dist + 0.12 * dtc + 0.3 * d_img
        fi, co = linear_sum_assignment(C)
        nuevo = False
        for i, j in zip(fi, co):
            if C[i, j] < 1e6:
                a, b = fines[i], inis[j]
                # sin ciclos: b no puede ser ya antecesor de a
                x, ciclo = a, False
                while x is not None:
                    if x == b:
                        ciclo = True
                        break
                    x = ant[x]
                if ciclo:
                    continue
                sig[a], ant[b] = b, a
                nuevo = True
        if not nuevo:
            break
    cadenas = []
    for k in ks:
        if ant[k] is None:
            c, x = [], k
            while x is not None:
                c.append(x)
                x = sig[x]
            cadenas.append(c)
    return cadenas


# ---------------------------------------------------------------- 4. postura (Viterbi)

def emisiones(sit, idx, caja=None):
    """Log-verosimilitud de cada postura en cada detección."""
    L = np.zeros((len(idx), 3))
    peso = np.ones(len(idx))
    if caja is not None:                       # cortado por el borde de la imagen: lo que se ve engaña
        c = caja[idx]
        peso = np.where(borde(c), 0.3, 1.0)
    # De pie: el ajuste con los altos de pie tiene que dar la cadera a ~0,92. Sentado: el ajuste con los
    # altos de sentado, a la altura de una silla o del suelo.
    for j, (clave, mu, sp) in enumerate((("", 0.92, 0.12), ("_s", 0.47, 0.12), ("_s", 0.15, 0.11))):
        h = sit["h" + clave][idx]
        sh = sit["sig_h" + ("s" if clave else "")][idx]
        val = sit["valido" + clave][idx]
        s2 = sp**2 + np.minimum(sh, 0.6) ** 2
        L[:, j] += np.where(val, -0.5 * (h - mu) ** 2 / s2 - 0.5 * np.log(s2), 0.0)
    hs = sit["h_sobre"][idx]
    ok = np.isfinite(hs)
    for j, (mu, sp) in enumerate(((0.92, 0.10), (0.58, 0.16), (0.40, 0.18))):
        L[:, j] += np.where(ok, -0.5 * (hs - mu) ** 2 / sp**2 - np.log(sp), 0.0)
    # Sin nada que mirar (cortado por el borde): más bien sentado en una silla o un sofá.
    nada = ~sit["valido"][idx] & ~ok
    L[nada, 1] += 0.3
    return L * peso[:, None]


def viterbi(L, t, cambio=10.0):
    """Estados por detección, con un coste fijo por cambio de postura (no cambia por un fotograma).
    Las pruebas de fotogramas seguidos no son independientes: cada uno cuenta poco y con tope, así que
    para cambiar hace falta ~1 s de pruebas claras."""
    n = len(L)
    if n == 0:
        return np.zeros(0, int)
    L = np.maximum(L - L.max(1, keepdims=True), -3.0) * 0.25
    tr = np.full((3, 3), -cambio)
    np.fill_diagonal(tr, 0.0)
    tr[1, 2] = tr[2, 1] = -cambio * 1.5                          # de silla a suelo, raro
    V = L[0].copy()
    back = np.zeros((n, 3), int)
    for i in range(1, n):
        M = V[:, None] + tr
        back[i] = M.argmax(0)
        V = M.max(0) + L[i]
    est = np.zeros(n, int)
    est[-1] = V.argmax()
    for i in range(n - 1, 0, -1):
        est[i - 1] = back[i, est[i]]
    return est


# ---------------------------------------------------------------- 5. posición final y suavizado

def rts(tq, z, r, q=0.6):
    """Suavizado hacia delante y hacia atrás (Kalman de velocidad constante) en la rejilla tq.
    z: medidas (NaN donde no hay), r: su desviación (m)."""
    n = len(tq)
    x = np.zeros((n, 4)); P = np.zeros((n, 4, 4))
    xp = np.zeros((n, 4)); Pp = np.zeros((n, 4, 4))
    primero = np.flatnonzero(np.isfinite(z[:, 0]))[0]
    xc = np.array([z[primero, 0], z[primero, 1], 0, 0.0])
    Pc = np.diag([1.0, 1.0, 1.0, 1.0])
    Hm = np.array([[1, 0, 0, 0], [0, 1, 0, 0.0]])
    for i in range(n):
        dt = tq[i] - tq[i - 1] if i else 0.0
        F = np.eye(4); F[0, 2] = F[1, 3] = dt
        Q = q**2 * np.array([[dt**3 / 3, 0, dt**2 / 2, 0], [0, dt**3 / 3, 0, dt**2 / 2],
                             [dt**2 / 2, 0, dt, 0], [0, dt**2 / 2, 0, dt]])
        xc = F @ xc; Pc = F @ Pc @ F.T + Q
        xp[i], Pp[i] = xc, Pc
        if np.isfinite(z[i, 0]):
            R = np.eye(2) * r[i] ** 2
            S = Hm @ Pc @ Hm.T + R
            K = Pc @ Hm.T @ np.linalg.inv(S)
            inn = z[i] - Hm @ xc
            if inn @ np.linalg.solve(S, inn) < 30:          # medida absurda: fuera
                xc = xc + K @ inn
                Pc = (np.eye(4) - K @ Hm) @ Pc
        x[i], P[i] = xc, Pc
    xs = x.copy()
    for i in range(n - 2, -1, -1):
        dt = tq[i + 1] - tq[i]
        F = np.eye(4); F[0, 2] = F[1, 3] = dt
        G = P[i] @ F.T @ np.linalg.inv(Pp[i + 1])
        xs[i] = x[i] + G @ (xs[i + 1] - xp[i + 1])
    return xs[:, :2]


def cabeza_img(d, idx):
    """Punto de la cabeza en la imagen: la cara si se ve, si no el centro de los hombros, si no la caja."""
    kp = d["kp"][idx]
    c = d["caja"][idx]
    out = np.stack([(c[:, 0] + c[:, 2]) / 2, c[:, 1] + 0.08 * (c[:, 3] - c[:, 1])], 1)
    hecho = np.zeros(len(idx), bool)
    for sel in ([0, 1, 2, 3, 4], [5, 6]):                      # primero la cara, luego los hombros
        v = kp[:, sel, 2] > 0.5
        n = v.sum(1)
        m = (n > 0) & ~hecho
        out[m] = (kp[m][:, sel, :2] * v[m][:, :, None]).sum(1) / n[m][:, None]
        hecho |= m
    return out


def quitar_dobles(d, pistas, min_comun=8, frac=0.6):
    """Dos pistas a la vez sobre la misma persona (una caja entera y otra de medio cuerpo, que el detector no
    juntó): si en la mayoría de los fotogramas en que salen las dos tienen la cabeza en el mismo sitio de la
    imagen, la que tiene menos detecciones sobra."""
    cuadro = d["cuadro"]
    alto = d["caja"][:, 3] - d["caja"][:, 1]
    info = []
    for idx in pistas:
        info.append((dict(zip(cuadro[idx].tolist(), idx.tolist())), cabeza_img(d, idx)))
    fuera = set()
    orden = sorted(range(len(pistas)), key=lambda i: -len(pistas[i]))
    for a in range(len(orden)):
        i = orden[a]
        if i in fuera:
            continue
        mi, hi = info[i]
        pos_i = {f: k for k, f in enumerate(cuadro[pistas[i]].tolist())}
        for b in range(a + 1, len(orden)):
            j = orden[b]
            if j in fuera:
                continue
            mj, hj = info[j]
            comun = [f for f in mj if f in mi]
            if len(comun) < min_comun:
                continue
            pos_j = {f: k for k, f in enumerate(cuadro[pistas[j]].tolist())}
            iguales = 0
            for f in comun:
                di, dj = mi[f], mj[f]
                dist = np.hypot(*(hi[pos_i[f]] - hj[pos_j[f]]))
                iguales += dist < 0.1 * max(alto[di], alto[dj])
            if iguales >= frac * len(comun) and len(comun) >= 0.5 * len(mj):
                fuera.add(j)
    return [p for k, p in enumerate(pistas) if k not in fuera]


def construir(d, cam, desde=None, hasta=None, dur_min=1.2, conf_min=0.42):
    sit = situar(d, cam)
    asig = tramos(d)
    res = resumen_tramos(d, sit, asig)
    cadenas = unir(res)
    T = d["T"]
    Tdet = T[d["cuadro"]]
    pistas = []
    for c in cadenas:
        idx = np.flatnonzero(np.isin(asig, c))
        idx = idx[np.argsort(Tdet[idx], kind="stable")]
        if len(idx) < 6:
            continue
        dur = Tdet[idx[-1]] - Tdet[idx[0]]
        cf = float(np.mean(d["conf"][idx]))
        cmin = 0.28 if borde(d["caja"][idx]).mean() > 0.7 else conf_min
        if dur < (2.0 if cmin < conf_min else dur_min) or cf < cmin:
            continue
        pistas.append(idx)
    pistas = quitar_dobles(d, pistas)
    salida = []
    for idx in pistas:
        p = posicion_pista(d, cam, sit, idx)
        if p is None:
            continue
        # Fuera lo que cae fuera del suelo casi siempre (reflejos, carteles, gente al otro lado del cristal).
        dentro = _dentro(SUELO, p["xy_det"][np.isfinite(p["xy_det"][:, 0])])
        if dentro.mean() < 0.6:
            continue
        salida.append(p)
    salida.sort(key=lambda p: p["t"][0])
    return salida, sit


def posicion_pista(d, cam, sit, idx):
    Tdet = d["T"][d["cuadro"]][idx]
    # Un mismo fotograma con dos detecciones en la pista (no debería): la más segura.
    _, u = np.unique(Tdet, return_index=True)
    idx, Tdet = idx[u], Tdet[u]
    L = emisiones(sit, idx, d["caja"])
    est = viterbi(L, Tdet)
    p_ok = {k: sit["partes"][k][1][idx] for k in ("cabeza", "hombros", "caderas")}
    sub = {"tans": {k: v[idx] for k, v in sit["tans"].items()}, "rumbos": {k: v[idx] for k, v in sit["rumbos"].items()}}
    # Estatura de la pista (escala s): de los fotogramas de pie con pies y cabeza a la vista.
    hc = sit["h_cab_pies"][idx]
    m = (est == 0) & np.isfinite(hc) & (hc > 1.35) & (hc < 2.15)
    s_pista = float(np.median(hc[m]) / (CADERA["pie"] + O_CABEZA)) if m.sum() >= 5 else 1.0
    s_pista = float(np.clip(s_pista, 0.88, 1.12))
    xy = np.full((len(idx), 2), np.nan)
    r = np.full(len(idx), 0.35)
    # Asiento de cada rato sentado: la mediana de la altura de cadera medida en ese rato.
    h_asiento = np.zeros(len(idx))
    for e, (lo, hi) in ((1, (0.30, 0.60)), (2, (0.06, 0.30))):
        seg = _segmentos(est == e)
        for a, b in seg:
            hh = sit["h_s"][idx[a:b]]
            ok = sit["valido_s"][idx[a:b]]
            h_asiento[a:b] = np.clip(np.median(hh[ok]), lo, hi) if ok.sum() >= 3 else CADERA[POSTURAS[e]]
    alt_c = np.where(est == 0, CADERA["pie"] * s_pista, h_asiento)
    o_c = np.where(est == 0, O_PIE[0] * s_pista, O_SENTADO[0])
    o_h = np.where(est == 0, O_PIE[1] * s_pista, O_SENTADO[1])
    alturas = {"caderas": alt_c, "hombros": alt_c + o_h, "cabeza": alt_c + o_c}
    xy_c, ok_c = xy_a_altura(cam, sub, p_ok, alturas)
    xy[ok_c] = xy_c[ok_c]
    r[ok_c] = np.where(est[ok_c] == 0, 0.3, 0.25)
    pies = sit["pies_ok"][idx] & (est == 0)
    xy[pies] = sit["xy_pies"][idx][pies]
    r[pies] = 0.12
    xy_bruto = xy.copy()
    xy = meter_en_sala(cam, xy)
    if np.isfinite(xy[:, 0]).sum() < 4:
        return None
    # Rejilla de 25/s entre la primera y la última vez que se ve.
    t0, t1 = Tdet[0], Tdet[-1]
    tq = np.round(np.arange(np.ceil(t0 * FPS), np.floor(t1 * FPS) + 1) / FPS, 4)
    if len(tq) < 2:
        return None
    k = np.clip(np.round((Tdet - tq[0]) * FPS).astype(int), 0, len(tq) - 1)
    z = np.full((len(tq), 2), np.nan)
    rr = np.full(len(tq), 0.3)
    z[k], rr[k] = xy, r
    # Medidas sueltas muy lejos de la mediana de su entorno (±1 s): fuera.
    zz = z.copy()
    fin = np.flatnonzero(np.isfinite(z[:, 0]))
    for i in fin:
        w = fin[np.abs(fin - i) <= FPS]
        med = np.median(z[w], 0)
        if np.hypot(*(z[i] - med)) > 0.9:
            zz[i] = np.nan
    if np.isfinite(zz[:, 0]).sum() < 4:
        return None
    postura_q = np.zeros(len(tq), int)
    postura_q[k] = est
    # Rellenar la postura entre detecciones con la más cercana.
    vista = np.zeros(len(tq), bool)
    vista[k] = True
    cerca = np.searchsorted(k, np.arange(len(tq)))
    cerca = np.clip(cerca, 0, len(k) - 1)
    prev = np.clip(cerca - 1, 0, len(k) - 1)
    mejor = np.where(np.abs(k[prev] - np.arange(len(tq))) < np.abs(k[cerca] - np.arange(len(tq))), prev, cerca)
    postura_q = est[mejor]
    sx = rts(tq, zz, rr, q=0.35)
    # Sentado: no se mueve. Cada rato sentado de más de 2 s queda en su sitio (mediana), con 0,6 s de
    # transición a cada lado para que no salte.
    sentado = postura_q > 0
    for a, b in _segmentos(sentado):
        if (b - a) / FPS < 2.0:
            continue
        med = np.nanmedian(zz[a:b], 0)
        if not np.isfinite(med[0]):
            continue
        sx[a:b] = med
        n = int(0.6 * FPS)
        for lado in (range(max(0, a - n), a), range(b, min(len(tq), b + n))):
            for i in lado:
                w = 1 - min(abs(i - a), abs(i - (b - 1))) / n
                sx[i] = w * med + (1 - w) * sx[i]
    # Caja de la imagen por fotograma (interpolada entre detecciones): para el número y para difuminar.
    cajas = np.full((len(tq), 4), np.nan)
    cajas[k] = d["caja"][idx]
    for j in range(4):
        cajas[:, j] = np.interp(tq, tq[k], d["caja"][idx][:, j])
    kps = d["kp"][idx]
    return {"t": tq, "xy": sx, "postura": postura_q, "vista": vista, "caja": cajas, "k": k, "idx": idx,
            "kp": kps, "xy_det": xy_bruto, "s": s_pista, "conf": float(np.mean(d["conf"][idx]))}


def meter_en_sala(cam, xy, margen=0.2):
    """Quien cae fuera de la sala (detrás de una pared) se acerca a la cámara por su rayo hasta quedar
    dentro: casi siempre es una altura mal supuesta, y el rayo sí es bueno."""
    from matplotlib.path import Path as MPath
    sala = MPath(np.array(SALA))
    xy = xy.copy()
    ok = np.isfinite(xy[:, 0])
    fuera = ok & ~sala.contains_points(np.nan_to_num(xy), radius=-1e-6)
    c = cam.C[:2]
    for i in np.flatnonzero(fuera):
        v = xy[i] - c
        d = np.hypot(*v)
        if d < 1e-6:
            continue
        for f in np.linspace(1.0, 0.0, 200):
            p = c + v * f
            if sala.contains_point(p):
                xy[i] = c + v * max(0.0, f - margen / d)
                break
        else:                                  # la cámara queda fuera de la sala (x < 0): contra la pared
            xy[i] = np.clip(xy[i], 0.3, None)
    return xy


def _segmentos(m):
    m = np.asarray(m, bool)
    if not m.any():
        return []
    dm = np.diff(np.r_[0, m.astype(int), 0])
    return list(zip(np.flatnonzero(dm == 1), np.flatnonzero(dm == -1)))


def hms(t):
    t = float(t)
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def a_segundos(hhmmss):
    h, m, s = hhmmss.split(":"); h, m, s = int(h), int(m), float(s)
    return h * 3600 + m * 60 + s


def guardar(pistas, carpeta: Path, nombre="pistas"):
    carpeta.mkdir(parents=True, exist_ok=True)
    with open(carpeta / f"{nombre}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["t", "hora", "pista", "x", "y", "postura", "visto"])
        filas = []
        for n, p in enumerate(pistas, 1):
            for i in range(len(p["t"])):
                filas.append((p["t"][i], n, p["xy"][i, 0], p["xy"][i, 1], p["postura"][i], p["vista"][i]))
        filas.sort()
        for t, n, x, y, e, v in filas:
            w.writerow([f"{t:.2f}", hms(t), n, f"{x:.2f}", f"{y:.2f}", "de pie" if e == 0 else "sentado", int(v)])
    np.savez_compressed(carpeta / f"{nombre}.npz", **{f"{n}_{k}": v for n, p in enumerate(pistas, 1)
                                                       for k, v in p.items() if isinstance(v, np.ndarray)})
    print(f"{len(pistas)} pistas -> {carpeta / nombre}.csv / .npz")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("det")
    ap.add_argument("salida")
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    ap.add_argument("--nombre", default="pistas")
    a = ap.parse_args()
    desde = a_segundos(a.desde) if a.desde else None
    hasta = a_segundos(a.hasta) if a.hasta else None
    d = cargar(Path(a.det), desde, hasta)
    cam = Camara.cargar(W_IMG, H_IMG)
    pistas, _ = construir(d, cam)
    if desde is not None:
        pistas = [p for p in pistas if p["t"][-1] >= desde and p["t"][0] <= hasta]
    guardar(pistas, Path(a.salida).expanduser(), a.nombre)


if __name__ == "__main__":
    main()

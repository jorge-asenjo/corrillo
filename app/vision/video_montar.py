"""Clips para la presentación: la imagen de la cámara junto al plano, con cada persona en su sitio.

    python -m app.vision.video_montar PISTAS.npz SALIDA.mp4 --desde 19:46:30 --hasta 19:47:30
    python -m app.vision.video_montar PISTAS.npz SALIDA.mp4 --desde ... --hasta ... --sin-difuminar
    python -m app.vision.video_montar PISTAS.npz CARPETA --fotos 19:46:31,19:46:33   # fotogramas sueltos

A la izquierda, la cámara (1920×1080) con las caras difuminadas, una marca en el suelo donde el plano
pone a cada persona y su número. A la derecha, el plano de casa.json desde arriba, girado como lo ve la
cámara (lo lejano arriba), con cada persona, su rastro de los últimos segundos y si está de pie o sentada.
Si la cámara no mandó imagen en un rato (la grabación tiene huecos de hasta 4 s), se queda la última y lo
dice; las pistas siguen su camino, ya refinadas con el vídeo entero. Todo va fuera del repo.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .geometria import Camara, casa as _casa_repo

CASA_OTRA = None                          # --casa: otro casa.json (p. ej. con la entrada corregida)


def casa():
    if CASA_OTRA:
        return json.loads(Path(CASA_OTRA).read_text(encoding="utf-8"))
    return _casa_repo()
from .video_pistas import FPS, a_segundos

VIDEOS = Path.home() / "Downloads" / "corrillo"
ANCHO_CAM, ALTO = 1920, 1080
ANCHO_PLANO = 960
FONDO = (16, 18, 17)            # BGR de #111210
TEXTO = (228, 235, 236)
SUAVE = (134, 142, 143)
TENUE = (84, 90, 90)
LINEA = (41, 45, 44)
FUENTE = "/System/Library/Fonts/HelveticaNeue.ttc"
MONO = "/System/Library/Fonts/SFNSMono.ttf"
PALETA = ["#f2b134", "#6fc3b2", "#e5484d", "#7c9df0", "#e98bd1", "#9fd36b", "#f08a4b", "#53c1e6",
          "#c9a6ff", "#f4d35e", "#4fd1a1", "#ff7a90", "#a3b18a", "#ffb4a2", "#8ecae6", "#d4a373",
          "#b5e48c", "#ff99c8", "#90dbf4", "#fcbf49"]


def color(n):
    h = PALETA[(n - 1) % len(PALETA)].lstrip("#")
    return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))      # BGR


def fuente(tam, mono=False):
    return ImageFont.truetype(MONO if mono else FUENTE, tam)


# ---------------------------------------------------------------- pistas

def cargar_pistas(ruta):
    z = np.load(ruta)
    ns = sorted({int(k.split("_")[0]) for k in z.files})
    return [{"n": n, **{k.split("_", 1)[1]: z[k] for k in z.files if k.startswith(f"{n}_")}} for n in ns]


def estado(pistas, t):
    """Quién está a la hora t: número, posición, postura, caja (interpolada) y si se le ve."""
    out = []
    for p in pistas:
        tt = p["t"]
        if t < tt[0] - 1e-6 or t > tt[-1] + 1e-6:
            continue
        i = int(np.clip(np.round((t - tt[0]) * FPS), 0, len(tt) - 1))
        out.append({"n": p["n"], "xy": p["xy"][i], "postura": int(p["postura"][i]), "caja": p["caja"][i],
                    "vista": bool(p["vista"][i]), "i": i, "p": p})
    return out


# ---------------------------------------------------------------- vídeo

class Fuente:
    """Los fotogramas de las grabaciones por hora del día, en orden. Si a esa hora no hay imagen (hueco
    de la grabación), devuelve la última que hubo y cuánto hace."""

    def __init__(self, carpeta=VIDEOS):
        self.videos = []
        for v in sorted(Path(carpeta).expanduser().glob("imou_*.mkv")):
            m = re.search(r"_(\d{2})-(\d{2})-(\d{2})\.mkv$", v.name)
            self.videos.append((int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), v))
        self.cont = None
        self.actual = None             # (t, img)
        self.siguiente = None
        self.it = None
        self.base = None

    def _abrir(self, t):
        import av
        base, v = [x for x in self.videos if x[0] <= t + 0.5][-1]
        if self.cont is not None:
            self.cont.close()
        self.cont = av.open(str(v))
        st = self.cont.streams.video[0]
        st.thread_type = "AUTO"
        self.cont.seek(int(max(0.0, t - base - 0.2) / st.time_base), stream=st, backward=True)
        self.base, self.st, self.v = base, st, v
        self.it = self.cont.decode(st)
        self.actual, self.siguiente = None, None

    def _leer(self):
        try:
            fr = next(self.it)
        except StopIteration:
            return None
        return (self.base + float(fr.pts * self.st.time_base), fr)

    def en(self, t):
        if self.it is None or (self.actual and t < self.actual[0] - 0.05):
            self._abrir(t)
        if self.siguiente is None:
            self.siguiente = self._leer()
        # Si este archivo se acaba antes de t, pasar al siguiente.
        nuevo = [x for x in self.videos if x[0] <= t + 0.02][-1]
        if nuevo[0] != self.base and self.siguiente is None:
            self._abrir(t)
            self.siguiente = self._leer()
        while self.siguiente is not None and self.siguiente[0] <= t + 0.02:
            self.actual = self.siguiente
            self.siguiente = self._leer()
            if self.siguiente is None:
                sig = [x for x in self.videos if x[0] > self.base]
                if sig and sig[0][0] <= t + 0.02:
                    keep = self.actual
                    self._abrir(sig[0][0] + 0.001)
                    self.actual = keep
                    self.siguiente = self._leer()
        if self.actual is None:
            return None, 1e9, None
        ta, fr = self.actual
        if not isinstance(fr, np.ndarray):
            fr = fr.to_ndarray(format="bgr24")
            self.actual = (ta, fr)
        return fr, t - ta, ta


# ---------------------------------------------------------------- caras

def cabezas(dets_kp, dets_caja):
    """Círculos (u, v, r) de cada cabeza, de las articulaciones de la cara o de lo alto de la caja."""
    out = []
    for kp, c in zip(dets_kp, dets_caja):
        x1, y1, x2, y2 = c
        alto = y2 - y1
        cara = kp[:5]
        vis = cara[:, 2] > 0.3
        hom = kp[5:7]
        hv = hom[:, 2] > 0.3
        r = max(14.0, 0.085 * alto)
        if hv.all():
            r = max(r, 0.42 * np.hypot(*(hom[0, :2] - hom[1, :2])))
        if vis.sum() >= 2:
            pts = cara[vis, :2]
            r = max(r, 1.3 * np.ptp(pts[:, 0]), 1.3 * np.ptp(pts[:, 1]))
            u, v = pts[:, 0].mean(), pts[:, 1].mean() - 0.15 * r
        elif hv.any():
            u = hom[hv, 0].mean()
            v = hom[hv, 1].mean() - 1.1 * r
        else:
            u, v = (x1 + x2) / 2, y1 + r
        r = min(r, 0.5 * max(x2 - x1, 1) + 10, 140)
        out.append((u, max(v, y1 + 0.6 * r), r * 1.25))
    return out


def difuminar(img, circulos):
    if not circulos:
        return img
    h, w = img.shape[:2]
    masc = np.zeros((h, w), np.uint8)
    for u, v, r in circulos:
        cv2.ellipse(masc, (int(u), int(v)), (int(r), int(r * 1.2)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    ys, xs = np.nonzero(masc)
    if not len(ys):
        return img
    y0, y1, x0, x1 = max(ys.min() - 40, 0), min(ys.max() + 40, h), max(xs.min() - 40, 0), min(xs.max() + 40, w)
    zona = img[y0:y1, x0:x1]
    peq = cv2.resize(zona, (max(1, (x1 - x0) // 14), max(1, (y1 - y0) // 14)), interpolation=cv2.INTER_AREA)
    bor = cv2.GaussianBlur(cv2.resize(peq, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR), (0, 0), 6)
    m = cv2.GaussianBlur(masc[y0:y1, x0:x1], (0, 0), 3).astype(np.float32)[:, :, None] / 255
    img[y0:y1, x0:x1] = (zona * (1 - m) + bor * m).astype(np.uint8)
    return img


# ---------------------------------------------------------------- plano

class Plano:
    """El plano desde arriba, girado como lo ve la cámara: x (hacia la pared verde) hacia arriba, y (hacia
    la tele) hacia la izquierda. La cámara queda abajo a la derecha."""

    def __init__(self, ancho=ANCHO_PLANO, alto=ALTO, ventana=(-0.6, 12.4, -0.6, 10.6)):
        self.W, self.H = ancho, alto
        x0, x1, y0, y1 = ventana
        margen_arriba, margen_abajo = 110, 120
        esc = min((alto - margen_arriba - margen_abajo) / (x1 - x0), (ancho - 60) / (y1 - y0))
        self.esc = esc
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.ox = ancho / 2 + (y1 + y0) / 2 * esc            # píxel u de y = 0
        self.oy = margen_arriba + x1 * esc                     # píxel v de x = 0
        self.fondo = self._fondo()

    def px(self, xy):
        xy = np.atleast_2d(xy)
        return np.stack([self.ox - xy[:, 1] * self.esc, self.oy - xy[:, 0] * self.esc], 1)

    def _poli(self, img, pts, col, grosor=-1, cerrar=True):
        p = (self.px(np.array(pts)) * 16).astype(np.int32)
        if grosor < 0:
            cv2.fillPoly(img, [p], col, cv2.LINE_AA, shift=4)
        else:
            cv2.polylines(img, [p], cerrar, col, grosor, cv2.LINE_AA, shift=4)

    def _fondo(self):
        c = casa()
        img = np.full((self.H, self.W, 3), FONDO, np.uint8)
        clip = [[self.x0, self.y0], [self.x1, self.y0], [self.x1, self.y1], [self.x0, self.y1]]
        cap = np.zeros_like(img)
        for s in c["suelos"]:
            col = (30, 33, 32) if s["tipo"] == "hormigon" else (26, 28, 28)
            self._poli(cap, s["pol"], col)
        m = np.zeros(img.shape[:2], np.uint8)
        self._poli(m, clip, 255)
        img[m > 0] = np.maximum(img[m > 0], cap[m > 0])
        # rejilla cada metro, muy suave
        for x in range(0, 13):
            self._poli(img, [[x, max(self.y0, 0)], [x, self.y1]], (25, 28, 27), 1, False)
        for y in range(0, 11):
            self._poli(img, [[max(self.x0, 0), y], [self.x1, y]], (25, 28, 27), 1, False)
        for mu in c["muebles"]:
            if "r" in mu:
                x0, y0, x1, y1 = mu["r"]
                pol = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
                if mu["t"] == "alfombra":
                    self._poli(img, pol, (38, 42, 41))
                else:
                    self._poli(img, pol, (44, 48, 47))
                    self._poli(img, pol, (64, 70, 69), 1)
            else:
                r = mu.get("radio", 0.3)
                ctr = self.px([mu["x"], mu["y"]])[0]
                cv2.circle(img, tuple((ctr * 16).astype(int)), int(r * self.esc * 16), (52, 57, 56), -1, cv2.LINE_AA, 4)
        for mu in c["muros"]:
            self._poli(img, [mu["de"], mu["a"]], (150, 156, 156), 4, False)
        for p in c["pilares"]:
            w, d = p.get("w", 0.45) / 2, p.get("d", 0.45) / 2
            pol = [[p["x"] - w, p["y"] - d], [p["x"] + w, p["y"] - d], [p["x"] + w, p["y"] + d], [p["x"] - w, p["y"] + d]]
            self._poli(img, pol, (120, 126, 126) if p.get("medido") else (90, 96, 96))
        # la cámara y lo que ve
        cam = c["camara"]
        cxy = np.array([0.15, 0.15])
        ang = np.radians(cam["rumbo"])
        for da in (-38, 38):
            a = ang + np.radians(da)
            self._poli(img, [cxy, cxy + 2.2 * np.array([np.cos(a), np.sin(a)])], (70, 76, 76), 1, False)
        ctr = self.px(cxy)[0]
        cv2.circle(img, tuple(ctr.astype(int)), 9, (52, 177, 242), -1, cv2.LINE_AA)
        # rótulos
        pil = Image.fromarray(img[:, :, ::-1])
        dr = ImageDraw.Draw(pil)
        f = fuente(17, mono=True)
        for r in c["rotulos"]:
            if not (self.x0 <= r["x"] <= self.x1 and self.y0 <= r["y"] <= self.y1):
                continue
            u, v = self.px([r["x"], r["y"]])[0]
            dr.text((u, v), r["t"], font=f, fill=(110, 112, 108), anchor="mm")
        u, v = ctr
        dr.text((u - 14, v + 18), "CÁMARA", font=f, fill=(242, 177, 52), anchor="ra")
        return np.array(pil)[:, :, ::-1].copy()


# ---------------------------------------------------------------- dibujo

def dibujar_camara(img, cam, gente, rastros=None):
    """Marcas en la imagen: un óvalo en el suelo donde el plano pone a cada uno y su número encima."""
    capa = img.copy()
    etiquetas = []
    for g in gente:
        col = color(g["n"])
        ang = np.linspace(0, 2 * np.pi, 40)
        r = 0.28
        P = np.stack([g["xy"][0] + r * np.cos(ang), g["xy"][1] + r * np.sin(ang), np.zeros_like(ang)], 1)
        uv = cam.proyectar(P)
        if not np.isnan(uv).any():                 # los pies de quien está pegado a la cámara caen fuera
            pts = (uv * 16).astype(np.int32)
            cv2.fillPoly(capa, [pts], col, cv2.LINE_AA, shift=4)
            cv2.polylines(img, [pts], True, col, 3, cv2.LINE_AA, shift=4)
        c = g["caja"]
        etiquetas.append((g["n"], (c[0] + c[2]) / 2, c[1], col, g["postura"]))
    cv2.addWeighted(capa, 0.35, img, 0.65, 0, img)
    return etiquetas


def poner_etiquetas(pil_dr, etiquetas, esc, x_off=0, ancho=None):
    f = fuente(24, mono=True)
    for n, u, v, col, post in etiquetas:
        u, v = u * esc + x_off, v * esc - 18
        txt = str(n)
        w = f.getlength(txt) + 16
        if ancho:                                  # que no se salga de la imagen de la cámara
            u = min(max(u, x_off + w / 2 + 4), x_off + ancho - w / 2 - 4)
        v = max(v, 34)
        rgb = (col[2], col[1], col[0])
        pil_dr.rounded_rectangle([u - w / 2, v - 30, u + w / 2, v], radius=7, fill=rgb)
        pil_dr.text((u, v - 15), txt, font=f, fill=(17, 18, 16), anchor="mm")


def dibujar_plano(plano: Plano, gente, pistas, t, rastro_s=10.0):
    img = plano.fondo.copy()
    for g in gente:
        p = g["p"]
        i = g["i"]
        a = max(0, i - int(rastro_s * FPS))
        tr = p["xy"][a:i + 1]
        if len(tr) >= 2:
            pts = plano.px(tr)
            col = np.array(color(g["n"]), float)
            n = len(pts)
            for j in range(1, n, 2):
                al = (j / n) ** 1.6
                cc = tuple(int(v) for v in (np.array(FONDO) * (1 - al) + col * al))
                cv2.line(img, tuple((pts[j - 1] * 16).astype(int)), tuple((pts[min(j + 1, n - 1)] * 16).astype(int)),
                         cc, 3, cv2.LINE_AA, 4)
    for g in gente:
        u, v = plano.px(g["xy"])[0]
        col = color(g["n"])
        r = int(0.2 * plano.esc)
        c16 = (int(u * 16), int(v * 16))
        if g["postura"] == 0:
            cv2.circle(img, c16, r * 16, col, -1, cv2.LINE_AA, 4)
        else:
            # sentado: un aro hueco, que se distinga de un vistazo del círculo lleno de quien está de pie
            cv2.circle(img, c16, r * 16, FONDO, -1, cv2.LINE_AA, 4)
            cv2.circle(img, c16, (r - 2) * 16, col, 5, cv2.LINE_AA, 4)
    return img


def cabecera(dr, t, plano_x, n_gente, n_pie, hueco):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    f1, f2, f3 = fuente(46, mono=True), fuente(19, mono=True), fuente(20)
    x = plano_x + 34
    dr.text((x, 28), f"{h:02d}:{m:02d}:{int(s):02d}", font=f1, fill=(236, 235, 228))
    dr.text((x + 250, 36), f"{n_gente} PERSONAS", font=f2, fill=(236, 235, 228))
    dr.text((x + 250, 62), f"{n_pie} DE PIE · {n_gente - n_pie} SENTADAS", font=f2, fill=(143, 142, 134))
    # leyenda abajo
    y = ALTO - 62
    dr.ellipse([x, y, x + 22, y + 22], fill=(242, 177, 52))
    dr.text((x + 32, y + 11), "de pie", font=f3, fill=(200, 199, 192), anchor="lm")
    dr.ellipse([x + 130, y, x + 152, y + 22], fill=(17, 18, 16), outline=(242, 177, 52), width=4)
    dr.text((x + 162, y + 11), "sentado", font=f3, fill=(200, 199, 192), anchor="lm")
    dr.line([x + 270, y + 11, x + 320, y + 11], fill=(120, 100, 60), width=3)
    dr.text((x + 330, y + 11), "rastro, 10 s", font=f3, fill=(200, 199, 192), anchor="lm")
    if hueco:
        dr.rounded_rectangle([28, ALTO - 74, 470, ALTO - 30], radius=8, fill=(17, 18, 16))
        dr.text((46, ALTO - 52), "La cámara no mandó imagen: la última", font=fuente(21), fill=(236, 235, 228), anchor="lm")


def componer(img_cam, cam, gente, pistas, t, plano, difumina, caras, hueco, plano_encima=False):
    vista = img_cam.copy()
    if difumina:
        vista = difuminar(vista, caras)
    if plano_encima:                                 # para revisar: el suelo cada metro, paredes y pilares
        from . import vista as v_
        v_.plano(vista, cam, casa())
    etiquetas = dibujar_camara(vista, cam, gente)
    peq = cv2.resize(vista, (ANCHO_CAM, ALTO), interpolation=cv2.INTER_AREA)
    pl = dibujar_plano(plano, gente, pistas, t)
    lienzo = np.concatenate([peq, pl], 1)
    pil = Image.fromarray(lienzo[:, :, ::-1])
    dr = ImageDraw.Draw(pil)
    poner_etiquetas(dr, etiquetas, ANCHO_CAM / img_cam.shape[1], ancho=ANCHO_CAM)
    # números en el plano
    f = fuente(19, mono=True)
    for g in gente:
        u, v = plano.px(g["xy"])[0]
        dr.text((ANCHO_CAM + u, v), str(g["n"]), font=f, fill=(17, 18, 16) if g["postura"] == 0 else tuple(int(x) for x in color(g["n"])[::-1]), anchor="mm")
    n_pie = sum(1 for g in gente if g["postura"] == 0)
    cabecera(dr, t, ANCHO_CAM, len(gente), n_pie, hueco)
    return np.array(pil)[:, :, ::-1]


def caras_en(det, ta):
    """Detecciones crudas del fotograma ta (todas, aunque no estén en una pista): para difuminar."""
    if det is None:
        return []
    i = np.searchsorted(det["T"], ta - 0.002)
    if i >= len(det["T"]) or abs(det["T"][i] - ta) > 0.01:
        return []
    m = det["cuadro"] == i
    return cabezas(det["kp"][m], det["caja"][m])


def renumerar(pistas, t0, t1):
    """Números del 1 en adelante para las pistas que salen en el clip, por orden de aparición."""
    sal = [p for p in pistas if p["t"][-1] >= t0 and p["t"][0] <= t1]
    sal.sort(key=lambda p: (max(p["t"][0], t0), p["xy"][0, 0]))
    for n, p in enumerate(sal, 1):
        p["n"] = n
    return sal


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pistas")
    ap.add_argument("salida")
    ap.add_argument("--desde", required=True)
    ap.add_argument("--hasta")
    ap.add_argument("--fotos", help="horas sueltas (HH:MM:SS[.s], separadas por comas): JPEG en vez de vídeo")
    ap.add_argument("--cada", type=float, help="con --fotos vacío: un JPEG cada tantos segundos")
    ap.add_argument("--sin-difuminar", action="store_true")
    ap.add_argument("--casa", help="otro casa.json para el plano (por defecto, el de app/web)")
    ap.add_argument("--plano-encima", action="store_true", help="para revisar: el plano proyectado en la cámara")
    ap.add_argument("--det", default=str(Path.home() / "corrillo-video" / "det"))
    ap.add_argument("--videos", default=str(VIDEOS))
    ap.add_argument("--crf", type=int, default=15)
    ap.add_argument("--preset", default="slow", help="de x264: slow para los clips, faster para la versión larga")
    a = ap.parse_args()
    global CASA_OTRA
    CASA_OTRA = a.casa

    from .video_pistas import cargar
    t0 = a_segundos(a.desde)
    t1 = a_segundos(a.hasta) if a.hasta else t0 + 30
    pistas = renumerar(cargar_pistas(a.pistas), t0, t1)
    det = cargar(Path(a.det), t0, t1)
    cam = Camara.cargar(2880, 1620)
    plano = Plano()
    fuente_v = Fuente(a.videos)
    if a.fotos or a.cada:
        horas = []
        if a.fotos:
            for h in a.fotos.split(","):
                hh, mm, ss = h.split(":")
                horas.append(int(hh) * 3600 + int(mm) * 60 + float(ss))
        else:
            horas = list(np.arange(t0, t1, a.cada))
        out = Path(a.salida).expanduser()
        out.mkdir(parents=True, exist_ok=True)
        for t in sorted(horas):
            img, hace, ta = fuente_v.en(t)
            if img is None:
                continue
            gente = estado(pistas, t)
            lienzo = componer(img, cam, gente, pistas, t, plano, not a.sin_difuminar, caras_en(det, ta), hace > 0.3,
                              a.plano_encima)
            nombre = out / f"{int(t // 3600):02d}{int(t % 3600 // 60):02d}{t % 60:05.2f}.jpg".replace(".", "_", 1)
            cv2.imwrite(str(nombre), lienzo, [cv2.IMWRITE_JPEG_QUALITY, 88])
        print(f"{len(horas)} fotogramas en {out}")
        return
    ancho = ANCHO_CAM + ANCHO_PLANO
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{ancho}x{ALTO}",
                           "-r", str(int(FPS)), "-i", "-", "-c:v", "libx264", "-preset", a.preset, "-crf", str(a.crf),
                           "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", str(Path(a.salida).expanduser())],
                          stdin=subprocess.PIPE)
    n = 0
    for k in range(int(round((t1 - t0) * FPS))):
        t = t0 + k / FPS
        img, hace, ta = fuente_v.en(t)
        if img is None:
            continue
        gente = estado(pistas, t)
        lienzo = componer(img, cam, gente, pistas, t, plano, not a.sin_difuminar, caras_en(det, ta), hace > 0.3)
        ff.stdin.write(np.ascontiguousarray(lienzo).tobytes())
        n += 1
    ff.stdin.close()
    ff.wait()
    print(f"{n} fotogramas -> {a.salida}")


if __name__ == "__main__":
    main()

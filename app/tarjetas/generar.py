"""Genera las tarjetas de identidad (número grande + marcador ArUco) en un PDF A4.

Una tarjeta por hoja. El marcador se dibuja en vectorial, celda a celda, así que
mide exactamente LADO_MM al imprimir a tamaño real (100 %, sin «ajustar a la página»).

Uso, desde la carpeta de la app y con el .venv del proyecto:
    python app/tarjetas/generar.py                 # IDs 1 a 10 -> app/tarjetas/tarjetas.pdf
    python app/tarjetas/generar.py --desde 11 --hasta 30 --salida otras.pdf
"""
import argparse
from pathlib import Path

import cv2
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

DICCIONARIO = cv2.aruco.DICT_5X5_50
MAX_ID = 49                  # DICT_5X5_50 tiene 50 marcadores, del 0 al 49
LADO_MM = 120.0              # lado del marcador, borde negro incluido
CELDAS = 7                   # 5 de datos + 1 de borde por cada lado
CELDA_MM = LADO_MM / CELDAS  # el margen blanco es, como mínimo, una celda

TARJETA_ANCHO_MM = 170.0
TARJETA_ALTO_MM = 240.0
AGUJERO_MM = 7.0             # marca para el cordón


def celdas_del_marcador(id_marcador):
    """Matriz 7x7 de 0/1 (1 = negro), tal como la dibuja OpenCV."""
    dic = cv2.aruco.getPredefinedDictionary(DICCIONARIO)
    img = cv2.aruco.generateImageMarker(dic, id_marcador, CELDAS)
    return (img < 128).astype(int)


def dibujar_tarjeta(c, id_marcador):
    ancho, alto = A4
    izq = (ancho - TARJETA_ANCHO_MM * mm) / 2
    abajo = (alto - TARJETA_ALTO_MM * mm) / 2
    arriba = abajo + TARJETA_ALTO_MM * mm
    centro_x = ancho / 2

    # línea de corte, fina y discontinua
    c.saveState()
    c.setStrokeGray(0.6)
    c.setLineWidth(0.4)
    c.setDash(3, 3)
    c.rect(izq, abajo, TARJETA_ANCHO_MM * mm, TARJETA_ALTO_MM * mm)
    c.restoreState()

    # marca del agujero del cordón
    c.saveState()
    c.setStrokeGray(0.6)
    c.setLineWidth(0.4)
    c.circle(centro_x, arriba - 9 * mm, AGUJERO_MM / 2 * mm)
    c.restoreState()

    # número grande, centrado
    c.setFillGray(0)
    c.setFont("Helvetica-Bold", 220)
    texto = str(id_marcador)
    base_y = arriba - 76 * mm
    c.drawCentredString(centro_x, base_y, texto)

    # marcador: bloque de 7x7 celdas, su borde exterior es el borde negro
    # entre la base del número y el borde negro queda más de una celda en blanco
    bloque_arriba = arriba - 76 * mm - CELDA_MM * mm - 2 * mm
    x0 = centro_x - LADO_MM * mm / 2
    celdas = celdas_del_marcador(id_marcador)
    c.setFillGray(0)
    for fila in range(CELDAS):
        for col in range(CELDAS):
            if celdas[fila, col]:
                c.rect(
                    x0 + col * CELDA_MM * mm,
                    bloque_arriba - (fila + 1) * CELDA_MM * mm,
                    CELDA_MM * mm,
                    CELDA_MM * mm,
                    stroke=0,
                    fill=1,
                )
    return x0, bloque_arriba


def generar(desde, hasta, salida, caras=2):
    """Con caras=2, cada tarjeta ocupa dos hojas iguales (delante y detrás): las de cordón
    se dan la vuelta solas. A doble cara, girar por el borde largo; a una cara, pegar las
    dos hojas espalda con espalda. Todo va centrado en horizontal, así que las caras casan."""
    c = canvas.Canvas(str(salida), pagesize=A4)
    c.setTitle(f"Tarjetas {desde}-{hasta}")
    for i in range(desde, hasta + 1):
        for _ in range(caras):
            dibujar_tarjeta(c, i)
            c.showPage()
    c.save()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--desde", type=int, default=1)
    p.add_argument("--hasta", type=int, default=10)
    p.add_argument("--salida", type=Path, default=Path(__file__).with_name("tarjetas.pdf"))
    p.add_argument("--una-cara", action="store_true", help="una hoja por tarjeta, sin la de detrás")
    a = p.parse_args()
    if not (0 <= a.desde <= a.hasta <= MAX_ID):
        p.error(f"los IDs van de 0 a {MAX_ID} y desde <= hasta")
    caras = 1 if a.una_cara else 2
    generar(a.desde, a.hasta, a.salida, caras)
    print(f"{a.salida} ({a.hasta - a.desde + 1} tarjetas a {caras} cara(s), marcador de {LADO_MM / 10:g} cm)")


if __name__ == "__main__":
    main()

"""Pruebas del detector de corrillos (detector.py) con posiciones hechas a mano.

No generan la noche ni leen salida/: cada prueba se inventa unas pocas pistas, las pasa por el detector
a 5 mensajes por segundo, como el simulador y la cámara, y mira qué encuentros salen.

Uso, desde la raíz del proyecto:
    python -m pytest app/simulador/probar_detector.py
    python -m unittest app/simulador/probar_detector.py -v
    python app/simulador/probar_detector.py
"""
import json
import math
import random
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI)]

import detector  # noqa: E402

T0 = 1_797_188_400.0      # domingo 13-dic-2026, 19:00 en Madrid
HZ = 5                    # mensajes por segundo, como el simulador


def quieto(x: float, y: float, desde: float = 0.0, hasta: float = math.inf):
    """Una persona parada en (x, y) entre desde y hasta (segundos desde T0)."""
    return lambda s: (x, y) if desde <= s < hasta else None


def tramos(*partes):
    """Une trayectorias: en cada instante vale la primera que da posición."""
    def pos(s):
        for p in partes:
            xy = p(s)
            if xy is not None:
                return xy
        return None
    return pos


def andando(x0: float, y0: float, x1: float, y1: float, desde: float, vel: float = 1.0):
    """De (x0, y0) a (x1, y1) a vel m/s, empezando en desde. Fuera de ese tramo, no da posición."""
    largo = math.hypot(x1 - x0, y1 - y0)
    hasta = desde + largo / vel

    def pos(s):
        if not desde <= s < hasta:
            return None
        f = (s - desde) / (hasta - desde)
        return x0 + f * (x1 - x0), y0 + f * (y1 - y0)
    return pos


def mensajes(pistas: dict[int, object], duracion: float, ruido: float = 0.0, semilla: int = 0) -> list[dict]:
    """Mensajes de posiciones con el formato de docs/arquitectura.md, a HZ por segundo."""
    azar = random.Random(semilla)
    out = []
    for n in range(int(duracion * HZ)):
        s = n / HZ
        puntos = []
        for pista, trayectoria in pistas.items():
            xy = trayectoria(s)
            if xy is None:
                continue
            x, y = xy
            if ruido:
                x, y = x + azar.gauss(0, ruido), y + azar.gauss(0, ruido)
            puntos.append({"pista": pista, "x": round(x, 3), "y": round(y, 3)})
        out.append({"t": round(T0 + s, 3), "fuente": "prueba", "puntos": puntos})
    return out


def anclajes(nombres: dict[int, str]) -> list[dict]:
    return [{"t": T0, "pista": k, "persona": v, "origen": "puerta"} for k, v in nombres.items()]


NOMBRES = {1: "R001", 2: "R002", 3: "R003", 4: "R004", 5: "R005"}


def parejas(encuentros: list[dict]) -> set[tuple[str, str]]:
    return {(e["a"], e["b"]) for e in encuentros}


def pasar(pistas: dict[int, object], duracion: float, **ajustes) -> detector.Detector:
    """Pasa los mensajes por un Detector paso a paso y lo devuelve, para mirar su estado."""
    det = detector.Detector(**ajustes)
    for a in anclajes(NOMBRES):
        det.anclar(a)
    for m in mensajes(pistas, duracion):
        det.paso(m)
    return det


class Encuentro(unittest.TestCase):
    """Dos personas paradas juntas: 60 s acumulados o más es un encuentro; menos, no."""

    def test_mas_de_60_s_juntas_es_encuentro(self):
        enc = detector.detectar(mensajes({1: quieto(0, 0), 2: quieto(1.1, 0)}, 90), anclajes(NOMBRES))
        self.assertEqual(len(enc), 1)
        e = enc[0]
        self.assertEqual((e["a"], e["b"]), ("R001", "R002"))
        # El primer segundo no cuenta: hace falta un segundo de historia para saber que están quietas.
        self.assertGreaterEqual(e["segundos"], 85)
        self.assertLessEqual(e["segundos"], 90)
        self.assertEqual((e["veces"], e["grupo_max"]), (1, 2))

    def test_menos_de_60_s_no_es_encuentro(self):
        enc = detector.detectar(mensajes({1: quieto(0, 0), 2: quieto(1.1, 0)}, 50), anclajes(NOMBRES))
        self.assertEqual(enc, [])

    def test_el_umbral_se_puede_cambiar(self):
        """Lo que no llega a 60 s está contado: sale si se baja el umbral."""
        enc = detector.detectar(mensajes({1: quieto(0, 0), 2: quieto(1.1, 0)}, 50), anclajes(NOMBRES), seg_min=30)
        self.assertEqual(parejas(enc), {("R001", "R002")})
        self.assertGreaterEqual(enc[0]["segundos"], 45)

    def test_los_ratos_separados_se_suman(self):
        """Dos ratos de 40 s, con más de 30 s separados entre medias: 80 s y dos veces."""
        a = quieto(0, 0)
        b = tramos(quieto(1.1, 0, 0, 40), andando(1.1, 0, 11.1, 0, 40), quieto(11.1, 0, 50, 80),
                   andando(11.1, 0, 1.1, 0, 80), quieto(1.1, 0, 90, 131))
        enc = detector.detectar(mensajes({1: a, 2: b}, 131), anclajes(NOMBRES))
        self.assertEqual(parejas(enc), {("R001", "R002")})
        self.assertGreaterEqual(enc[0]["segundos"], 70)
        self.assertLessEqual(enc[0]["segundos"], 82)
        self.assertEqual(enc[0]["veces"], 2)

    def test_lejos_no_es_encuentro(self):
        """Paradas a 3 m no forman corrillo, por mucho que dure."""
        enc = detector.detectar(mensajes({1: quieto(0, 0), 2: quieto(3, 0)}, 120), anclajes(NOMBRES), seg_min=0)
        self.assertEqual(enc, [])

    def test_sin_anclaje_cuenta_para_el_tamano_pero_no_entra(self):
        """Regla 4 de privacidad: una pista sin nombre no sale en ningún encuentro."""
        pistas = {1: quieto(0, 0), 2: quieto(1.1, 0), 9: quieto(0.55, 0.9)}
        enc = detector.detectar(mensajes(pistas, 90), anclajes(NOMBRES))
        self.assertEqual(parejas(enc), {("R001", "R002")})
        self.assertEqual(enc[0]["grupo_max"], 3)


class Paseante(unittest.TestCase):
    """Quien pasa andando al lado de un corrillo no entra en él."""

    PISTAS = {
        1: quieto(0, 0),
        2: quieto(1.1, 0),
        3: andando(-10, 0.6, 10, 0.6, desde=30),     # pasa a 0,6 m de los dos, a 1 m/s
    }

    def test_no_sale_en_los_encuentros(self):
        for modo in ("seguido", "enlace"):
            with self.subTest(modo=modo):
                enc = detector.detectar(mensajes(self.PISTAS, 120), anclajes(NOMBRES), seg_min=0, modo=modo)
                self.assertEqual(parejas(enc), {("R001", "R002")})
                self.assertEqual(enc[0]["grupo_max"], 2)

    def test_no_entra_en_el_corrillo_en_ningun_momento(self):
        det = detector.Detector()
        for a in anclajes(NOMBRES):
            det.anclar(a)
        visto = False
        for m in mensajes(self.PISTAS, 60):
            det.paso(m)
            if any(p["pista"] == 3 for p in m["puntos"]):
                visto = True
                self.assertEqual(det.ultimo.get(3), -1)
                self.assertNotIn(3, det.corrillo_de)
        self.assertTrue(visto)
        self.assertEqual(det.corrillos_ahora(), [[1, 2]])


class CorrilloVecino(unittest.TestCase):
    """Dos corrillos espalda con espalda, a medio metro, como en una sala llena (NOTAS.md).

    A (-0,6) y B (0,6) hablan entre ellos; C (1,1) y D (2,3), también. B y C están a 0,5 m, de espaldas.
    """

    A, B, C, D = (-0.6, 0), (0.6, 0), (1.1, 0), (2.3, 0)

    def pistas(self, llegan_cd: float) -> dict:
        return {1: quieto(*self.A), 2: quieto(*self.B), 3: quieto(*self.C, desde=llegan_cd),
                4: quieto(*self.D, desde=llegan_cd)}

    def test_el_de_espaldas_no_se_cuela_en_modo_seguido(self):
        enc = detector.detectar(mensajes(self.pistas(llegan_cd=5), 150), anclajes(NOMBRES), seg_min=0)
        self.assertEqual(parejas(enc), {("R001", "R002"), ("R003", "R004")})
        self.assertTrue(all(e["grupo_max"] == 2 for e in enc))

    def test_en_modo_enlace_si_se_cuela(self):
        """Lo que justifica el modo «seguido»: con enlace completo, el de espaldas entra en el grupo de al lado."""
        enc = detector.detectar(mensajes(self.pistas(llegan_cd=5), 150), anclajes(NOMBRES), seg_min=0, modo="enlace")
        cruzadas = {p for p in parejas(enc) if (p[0] in ("R001", "R002")) != (p[1] in ("R001", "R002"))}
        self.assertTrue(cruzadas)

    def test_el_que_llega_solo_a_medio_metro_de_espaldas_no_entra(self):
        pistas = {1: quieto(*self.A), 2: quieto(*self.B), 3: quieto(*self.C, desde=10)}
        det = pasar(pistas, 60)
        self.assertEqual(det.ultimo[3], -1)
        self.assertEqual(det.corrillos_ahora(), [[1, 2]])

    def test_el_que_llega_solo_y_se_pone_en_el_circulo_si_entra(self):
        """El contraste: quien se para mirando al centro (a 0,7 m de él) sí entra en el corrillo."""
        pistas = {1: quieto(*self.A), 2: quieto(*self.B), 3: quieto(0, 0.7, desde=10)}
        det = pasar(pistas, 80)
        self.assertEqual(sorted(sorted(c) for c in det.corrillos_ahora()), [[1, 2, 3]])
        enc = det.encuentros(0)
        self.assertEqual(parejas(enc), {("R001", "R002"), ("R001", "R003"), ("R002", "R003")})

    # FALLA: si los cuatro se quedan quietos a la vez (la cámara arranca con la sala ya llena o vuelve
    # tras un corte de todas las pistas), «seguido» forma corrillos nuevos con enlace completo a 1,6 m entre
    # los sueltos. Junta a B y C, los de espaldas (0,5 m), y deja solos a A y D (a 1,7 m del par). Como los
    # corrillos duran, el error se queda toda la noche: B-C sale como encuentro y A-B y C-D no salen.
    @unittest.expectedFailure
    def test_si_llegan_todos_a_la_vez_tampoco_se_cuela(self):
        enc = detector.detectar(mensajes(self.pistas(llegan_cd=0), 150), anclajes(NOMBRES), seg_min=0)
        self.assertEqual(parejas(enc), {("R001", "R002"), ("R003", "R004")})


class CorrilloDeUno(unittest.TestCase):
    """Si en un corrillo queda una sola persona, deja de ser corrillo."""

    def test_si_se_va_el_otro_el_que_queda_no_es_corrillo(self):
        pistas = {1: quieto(0, 0), 2: tramos(quieto(1.1, 0, 0, 30), andando(1.1, 0, 11.1, 0, 30))}
        det = pasar(pistas, 36)
        self.assertEqual(det.ultimo[1], -1)
        self.assertNotIn(1, det.corrillo_de)
        self.assertNotIn(2, det.corrillo_de)
        self.assertEqual(det.corrillos_ahora(), [])

    def test_el_que_queda_deja_de_sumar_tiempo(self):
        pistas = {1: quieto(0, 0), 2: tramos(quieto(1.1, 0, 0, 30), andando(1.1, 0, 11.1, 0, 30), quieto(11.1, 0, 40))}
        enc = detector.detectar(mensajes(pistas, 120), anclajes(NOMBRES), seg_min=0)
        self.assertEqual(parejas(enc), {("R001", "R002")})
        self.assertLessEqual(enc[0]["segundos"], 31)

    def test_de_tres_se_van_dos(self):
        pistas = {
            1: quieto(0, 0),
            2: tramos(quieto(1.1, 0, 0, 30), andando(1.1, 0, 11.1, 0, 30)),
            3: tramos(quieto(0.55, 0.9, 0, 30), andando(0.55, 0.9, 0.55, 10.9, 30)),
        }
        det = pasar(pistas, 36)
        self.assertEqual(det.ultimo[1], -1)
        self.assertEqual(det.corrillos_ahora(), [])

    def test_si_se_pierde_la_pista_del_otro_tambien(self):
        """La pista de B se pierde (sale de la cámara): A ya no está en ningún corrillo."""
        pistas = {1: quieto(0, 0), 2: quieto(1.1, 0, 0, 30), 3: quieto(5, 5)}
        det = pasar(pistas, 32)
        self.assertEqual(det.ultimo[1], -1)
        self.assertEqual(det.corrillos_ahora(), [])


class Determinista(unittest.TestCase):
    """Con la misma entrada sale lo mismo, también con ruido en las posiciones."""

    def sala(self) -> tuple[list[dict], list[dict]]:
        pistas = {
            1: quieto(0, 0), 2: quieto(1.1, 0), 3: quieto(0.55, 0.9, desde=20),
            4: quieto(1.6, 0, 5), 5: quieto(2.8, 0, 5),
            6: andando(-8, 2, 8, 2, desde=40, vel=1.2),
            7: tramos(quieto(6, 6, 0, 70), andando(6, 6, 0.55, -0.8, 70), quieto(0.55, -0.8, 78)),
        }
        nombres = {k: f"R{k:03d}" for k in pistas}
        return mensajes(pistas, 150, ruido=0.1, semilla=7), anclajes(nombres)

    def test_dos_pasadas_dan_lo_mismo(self):
        for modo in ("seguido", "enlace"):
            with self.subTest(modo=modo):
                msgs, anc = self.sala()
                uno = detector.detectar(msgs, anc, seg_min=0, modo=modo)
                msgs2, anc2 = self.sala()
                dos = detector.detectar(msgs2, anc2, seg_min=0, modo=modo)
                self.assertTrue(uno)
                self.assertEqual(json.dumps(uno), json.dumps(dos))

    def test_anclajes_mezclados_en_el_flujo_dan_lo_mismo(self):
        """El servidor puede mandar anclajes y posiciones por el mismo canal: sale lo mismo."""
        msgs, anc = self.sala()
        aparte = detector.detectar(msgs, anc, seg_min=0)
        mezclados = detector.detectar(anc + msgs, (), seg_min=0)
        self.assertEqual(aparte, mezclados)

    def test_no_cambia_la_entrada(self):
        msgs, anc = self.sala()
        antes = json.dumps([msgs, anc])
        detector.detectar(msgs, anc)
        self.assertEqual(json.dumps([msgs, anc]), antes)


if __name__ == "__main__":
    unittest.main(verbosity=2)

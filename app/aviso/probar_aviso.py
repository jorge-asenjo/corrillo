"""Pruebas del aviso en directo. Sin llamar a Claude. Desde la raíz:

    python -m unittest app.aviso.probar_aviso -v
"""
import json
import unittest
from types import SimpleNamespace

from app.motor.kit import cargar

from .decidir import Decision, Grabacion, errores, usuario
from .vigia import MAX_AVISOS, UMBRAL_S, Permisos, Resultado, Vigia, clave, sitio

SALA = cargar()


class Det:
    """Un detector de mentira: pistas con nombre, corrillos y segundos juntos."""

    def __init__(self, nombres: dict[int, str]):
        self.nombre = dict(nombres)
        self.ultimo: dict[int, int] = {}
        self.juntos: dict = {}
        self.vez_actual: dict = {}


def msg(t: float, puntos: dict[int, tuple[float, float]]) -> dict:
    return {"t": t, "puntos": [{"pista": k, "x": x, "y": y} for k, (x, y) in puntos.items()]}


def avisa_a(persona: str, frase: str = "", puente=None):
    def decidir(av):
        return Resultado({"avisar": True, "persona": persona, "puente": puente,
                          "frase": frase or f"{SALA.pila(persona)} está cerca.", "por_que": "prueba"}, "grabado")
    return decidir


NO = lambda av: Resultado({"avisar": False, "persona": None, "puente": None, "frase": "", "por_que": "prueba"}, "grabado")

# Ignacio (R066) y Andrés (R051) no se conocen. Gonzalo (R020) conoce a los dos.
IGNACIO, ANDRES, GONZALO = "R066", "R051", "R020"


def sala_de_tres(permisos=Permisos(), decidir=NO):
    det = Det({1: IGNACIO, 2: ANDRES, 3: GONZALO})
    return det, Vigia(SALA, permisos, decidir)


def correr(det, vig, desde, hasta, puntos, grupos, paso=1.0):
    salen = []
    t = desde
    while t <= hasta:
        det.ultimo = dict(grupos)
        salen += vig.paso(det, msg(t, puntos))
        t += paso
    return salen


POS = {1: (1.0, 1.0), 2: (3.0, 1.0), 3: (3.5, 1.2)}


class Disparador(unittest.TestCase):
    def test_sola_cuatro_minutos_dispara(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S - 1, POS, {1: -1, 2: 7, 3: 7})
        self.assertEqual(salen, [])
        salen = correr(det, vig, UMBRAL_S, UMBRAL_S + 1, POS, {1: -1, 2: 7, 3: 7})
        self.assertIn(IGNACIO, [a.para for a in salen])

    def test_en_pareja_con_un_conocido_cuenta_como_aislada(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S + 1, POS, {1: -1, 2: 7, 3: 7})
        self.assertIn(ANDRES, [a.para for a in salen])        # Andrés con Gonzalo, que ya conocía

    def test_corrillo_de_tres_no_dispara(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S + 60, POS, {1: 7, 2: 7, 3: 7})
        self.assertEqual(salen, [])

    def test_pareja_nueva_no_dispara(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S + 60, POS, {1: 7, 2: 7, 3: -1})
        self.assertNotIn(IGNACIO, [a.para for a in salen])
        self.assertNotIn(ANDRES, [a.para for a in salen])

    def test_pareja_que_se_ha_visto_esta_noche_ya_es_conocida(self):
        det, vig = sala_de_tres()
        det.juntos[(ANDRES, IGNACIO)] = 61.0
        salen = correr(det, vig, 0, UMBRAL_S + 1, POS, {1: 7, 2: 7, 3: -1})
        self.assertIn(IGNACIO, [a.para for a in salen])

    def test_quien_sale_de_la_sala_pierde_la_racha(self):
        det, vig = sala_de_tres()
        correr(det, vig, 0, UMBRAL_S - 10, POS, {1: -1, 2: 7, 3: 7})
        correr(det, vig, UMBRAL_S - 9, UMBRAL_S - 9, {2: POS[2], 3: POS[3]}, {2: 7, 3: 7})
        salen = correr(det, vig, UMBRAL_S - 8, UMBRAL_S + 5, POS, {1: -1, 2: 7, 3: 7})
        self.assertNotIn(IGNACIO, [a.para for a in salen])


class Topes(unittest.TestCase):
    def test_no_avisar_espera_y_no_repite_en_cada_paso(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S + 120, POS, {1: -1, 2: 7, 3: 7})
        self.assertEqual(sum(a.para == IGNACIO for a in salen), 1)

    def test_como_mucho_dos_avisos_por_noche(self):
        det, vig = sala_de_tres(decidir=avisa_a(ANDRES))
        salen = correr(det, vig, 0, 3 * 3600, POS, {1: -1, 2: 7, 3: 7}, paso=5.0)
        recibe = [a for a in salen if a.para == IGNACIO and a.avisa]
        self.assertEqual(len(recibe), MAX_AVISOS)
        self.assertGreaterEqual(recibe[1].t - recibe[0].t, 15 * 60)

    def test_no_se_propone_dos_veces_la_misma_persona(self):
        det, vig = sala_de_tres(decidir=lambda av: avisa_a(ANDRES)(av) if av.para == IGNACIO else NO(av))
        salen = correr(det, vig, 0, 3 * 3600, POS, {1: -1, 2: 7, 3: 7}, paso=5.0)
        fotos = [a.foto for a in salen if a.para == IGNACIO]
        self.assertIn(ANDRES, [c["id"] for c in fotos[0]["candidatos"]])
        self.assertGreater(len(fotos), 1)
        for f in fotos[1:]:
            self.assertNotIn(ANDRES, [c["id"] for c in f["candidatos"]])

    def test_sin_permiso_de_avisos_no_se_pregunta(self):
        det, vig = sala_de_tres(Permisos(sin_avisos={IGNACIO}))
        salen = correr(det, vig, 0, UMBRAL_S + 60, POS, {1: -1, 2: 7, 3: 7})
        self.assertNotIn(IGNACIO, [a.para for a in salen])


class Foto(unittest.TestCase):
    def test_lo_que_ve_claude(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S, POS, {1: -1, 2: 7, 3: 7})
        f = next(a.foto for a in salen if a.para == IGNACIO)
        self.assertEqual(f["lector"]["estado"], "sola")
        self.assertEqual([c["id"] for c in f["candidatos"]], [ANDRES])     # Gonzalo ya lo conoce
        c = f["candidatos"][0]
        self.assertEqual(c["distancia_m"], 2.0)
        self.assertEqual(c["estado"], "en un corrillo de 2")
        self.assertEqual(c["con_conocidos_tuyos"], [GONZALO])
        self.assertEqual(c["puentes_en_la_sala"], [GONZALO])
        self.assertEqual([x["id"] for x in f["conocidos_en_la_sala"]], [GONZALO])
        self.assertNotIn(ANDRES, json.dumps(f["conocidos_en_la_sala"]))
        texto = usuario(SALA, f)
        self.assertIn("Andrés V.", texto)
        self.assertIn("puentes_en_la_sala: R020", texto)

    def test_quien_no_deja_decir_donde_esta_no_es_candidato_ni_puente(self):
        det, vig = sala_de_tres(Permisos(no_ubicable={ANDRES, GONZALO}))
        salen = correr(det, vig, 0, UMBRAL_S, POS, {1: -1, 2: 7, 3: 7})
        f = next(a.foto for a in salen if a.para == IGNACIO)
        self.assertEqual(f["candidatos"], [])
        self.assertEqual(f["conocidos_en_la_sala"], [])

    def test_a_quien_ya_le_han_mandado_gente_hace_poco_no_sale(self):
        det, vig = sala_de_tres()
        vig.objetivo[ANDRES] = [0.0]
        salen = correr(det, vig, 0, UMBRAL_S, POS, {1: -1, 2: 7, 3: 7})
        f = next(a.foto for a in salen if a.para == IGNACIO)
        self.assertEqual(f["candidatos"], [])

    def test_la_misma_foto_da_la_misma_clave(self):
        f1 = {"a": 1, "b": [1, 2]}
        self.assertEqual(clave(f1), clave({"b": [1, 2], "a": 1}))
        self.assertNotEqual(clave(f1), clave({"a": 2, "b": [1, 2]}))

    def test_sitios(self):
        self.assertEqual(sitio(0.68, 3.35), "en el sofá azul de la pared de ladrillo")
        self.assertTrue(sitio(2.5, 2.64).endswith("alfombra gris del centro"))


class Validacion(unittest.TestCase):
    def setUp(self):
        det, vig = sala_de_tres()
        salen = correr(det, vig, 0, UMBRAL_S, POS, {1: -1, 2: 7, 3: 7})
        self.foto = next(a.foto for a in salen if a.para == IGNACIO)
        self.sitio = self.foto["candidatos"][0]["sitio"]

    def d(self, **k):
        base = {"avisar": True, "persona": ANDRES, "puente": GONZALO, "por_que": "Médico de familia.",
                "frase": "Andrés es médico de familia y está a dos metros, con Gonzalo, que os conoce a los dos."}
        return Decision.model_validate({**base, **k})

    def test_buena(self):
        self.assertEqual(errores(SALA, self.foto, self.d()), [])

    def test_persona_fuera_de_la_lista(self):
        self.assertTrue(errores(SALA, self.foto, self.d(persona="R022")))

    def test_puente_que_no_vale(self):
        self.assertTrue(errores(SALA, self.foto, self.d(puente="R053")))

    def test_sin_el_nombre_del_candidato(self):
        self.assertTrue(errores(SALA, self.foto, self.d(frase="Hay un médico de familia a dos metros.")))

    def test_hablar(self):
        self.assertTrue(errores(SALA, self.foto, self.d(frase="Andrés lleva diez minutos hablando con Gonzalo.")))

    def test_ids_en_la_frase(self):
        self.assertTrue(errores(SALA, self.foto, self.d(frase="Andrés (R051) está cerca.")))

    def test_sitio_inventado(self):
        self.assertTrue(errores(SALA, self.foto, self.d(frase="Andrés está junto a la pared verde.")))

    def test_otro_nombre(self):
        self.assertTrue(errores(SALA, self.foto, self.d(frase="Andrés está con Begoña, cerca de ti.")))

    def test_pilar_es_un_sitio_y_no_pilar_c(self):
        foto = json.loads(json.dumps(self.foto))
        foto["candidatos"][0]["sitio"] = "junto al pilar del centro"
        d = self.d(frase="Andrés es médico de familia y está junto al pilar del centro.")
        self.assertEqual(errores(SALA, foto, d), [])

    def test_no_avisar_limpio(self):
        d = Decision.model_validate({"avisar": False, "persona": None, "puente": None, "frase": " ",
                                     "por_que": "Nadie encaja."})
        self.assertEqual(errores(SALA, self.foto, d), [])
        d2 = Decision.model_validate({"avisar": False, "persona": ANDRES, "puente": None, "frase": "",
                                      "por_que": "Nadie encaja."})
        self.assertTrue(errores(SALA, self.foto, d2))

    def test_discreta(self):
        discretos = [p for p in SALA.ids if SALA.discreto(p)]
        q = discretos[0]
        foto = json.loads(json.dumps(self.foto))
        foto["candidatos"][0]["id"] = q
        foto["candidatos"][0]["puentes_en_la_sala"] = []
        d = self.d(persona=q, puente=None, frase=f"{SALA.pila(q)} está buscando trabajo y tiene lo que buscas.")
        self.assertTrue(any("discreta" in e for e in errores(SALA, foto, d)))


class NocheGrabada(unittest.TestCase):
    """La grabación de la noche simulada tiene que cubrir todos los disparos (python -m app.aviso comprobar)."""

    def test_grabacion_valida(self):
        g = Grabacion()
        if not g.por_clave:
            self.skipTest("todavía no hay grabación (python -m app.aviso noche)")
        for a in g.por_clave.values():
            d = a["resultado"]["decision"]
            if d:
                self.assertEqual(errores(SALA, a["foto"], Decision.model_validate(d)), [], a["clave"])


if __name__ == "__main__":
    unittest.main()

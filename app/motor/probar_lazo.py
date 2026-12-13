"""Pruebas de lazo.py: la lista de antes del evento cruzada con el «te faltó conocer». Sin Claude.

    python -m pytest app/motor/probar_lazo.py
    python -m unittest app.motor.probar_lazo -v
"""
import json
import unittest

from app.motor import lazo, reglas


def par(a: str, b: str, paso: bool, porque: tuple[str, ...] = ("a",), motivos=("mentoría",)) -> dict:
    lectoras = {"a": a, "b": b}
    return {"a": a, "b": b, "motivos": list(motivos), "paso": paso,
            "porque": {lectoras[x]: "x" for x in porque}}


def rec(para: str, persona: str, puesto: int = 1) -> dict:
    return {"para": para, "persona": persona, "puesto": puesto}


class Calculo(unittest.TestCase):
    """Con datos hechos a mano: se sabe qué tiene que salir."""

    VALOR = {"pares": [
        par("R001", "R002", paso=True),                 # pasó
        par("R001", "R003", paso=False),                # no pasó; a R001 le sale R003
        par("R002", "R004", paso=False, porque=("b",)),  # no pasó; a R002 le sale R004 (le valía a R004)
        par("R003", "R004", paso=False),                # no pasó y no le sale a nadie: Claude la vio floja
        par("R005", "R006", paso=False),                # no pasó; candidata media, la quitó el tope
        par("R001", "R006", paso=False),                # no pasó; nadie la propuso
    ]}
    RECS = [rec("R001", "R003"), rec("R002", "R004"), rec("R003", "R005"), rec("R001", "R005", 2)]
    CANDIDATOS = {
        "R003": [{"persona": "R004", "fuerza": "baja"}],
        "R006": [{"persona": "R005", "fuerza": "media"}],
    }

    def setUp(self):
        self.c = lazo.calcular(self.VALOR, self.RECS, self.CANDIDATOS)

    def test_cuentas(self):
        c = self.c
        self.assertEqual((c["valian"], c["pasaron"], c["no_pasaron"]), (6, 1, 5))
        self.assertEqual((c["recuperadas"], c["sin_recuperar"], c["pct_recuperadas"]), (2, 3, 40))
        self.assertEqual(c["recuperadas"] + c["sin_recuperar"], c["no_pasaron"])

    def test_por_que_fuera(self):
        self.assertEqual(self.c["sin_recuperar_por"], {lazo.TOPE: 1, lazo.FLOJA: 1, lazo.NO_PROPUESTA: 1})

    def test_recomendaciones_en_la_lista(self):
        """De 4 recomendaciones, 2 estaban en la lista; solo 1 le valía a quien la recibe."""
        self.assertEqual((self.c["recomendaciones"], self.c["recomendaciones_en_lista"],
                          self.c["recomendaciones_en_su_lista"]), (4, 2, 1))

    def test_la_pareja_no_tiene_orden(self):
        """Da igual a cuál de los dos le salga el otro."""
        al_reves = [rec("R003", "R001"), rec("R004", "R002")]
        self.assertEqual(lazo.calcular(self.VALOR, al_reves)["recuperadas"], 2)

    def test_sin_datos(self):
        c = lazo.calcular({}, [])
        self.assertEqual((c["valian"], c["recuperadas"], c["pct_recuperadas"]), (0, 0, None))

    def test_de_persona(self):
        p = lazo.de_persona(self.VALOR, self.RECS, "R001")
        self.assertEqual(p["marcadas"], [{"persona": "R003", "suya": True, "motivos": ["mentoría"]}])
        p = lazo.de_persona(self.VALOR, self.RECS, "R002")
        self.assertEqual([(m["persona"], m["suya"]) for m in p["marcadas"]], [("R004", False)])
        self.assertEqual(lazo.de_persona(self.VALOR, self.RECS, "R009")["marcadas"], [])

    def test_ordenar(self):
        """Las de la lista primero; dentro de cada grupo, el puesto. No se pierde ni se repite ninguna."""
        recs = [rec("R001", x, i) for i, x in enumerate(["R007", "R003", "R008", "R006"], start=1)]
        orden = [r["persona"] for r in lazo.ordenar(recs, {"R006", "R003"})]
        self.assertEqual(orden, ["R003", "R006", "R007", "R008"])
        self.assertEqual([r["persona"] for r in lazo.ordenar(recs, set())], ["R007", "R003", "R008", "R006"])


class LoGuardado(unittest.TestCase):
    """Con valor.json y recomendaciones.json de la noche de la demo."""

    @classmethod
    def setUpClass(cls):
        cls.valor, cls.recs, cls.candidatos = lazo.entradas()
        cls.c = lazo.calcular(cls.valor, cls.recs, cls.candidatos)

    def test_cuadra_con_valor_json(self):
        r = self.valor["resumen"]
        self.assertEqual((self.c["valian"], self.c["pasaron"]), (r["valian_la_pena"], r["pasaron"]))

    def test_cuarenta_de_cuarenta_y_tres(self):
        """De las 43 que no pasaron, 40 están en el «te faltó conocer» de alguno de los dos."""
        self.assertEqual((self.c["recuperadas"], self.c["no_pasaron"]), (40, 43))
        self.assertEqual(sum(self.c["sin_recuperar_por"].values()), 3)

    def test_ninguna_recomendada_paso(self):
        """«Te faltó conocer» es de gente con la que no coincidiste: ninguna de las que pasaron sale."""
        self.assertEqual(self.c["recomendadas_que_pasaron"], 0)

    def test_andres_sigue_el_primero(self):
        """Ignacio (R066): Andrés (R051) estaba en su lista de antes y sigue el primero en el móvil."""
        p = lazo.de_persona(self.valor, self.recs, "R066")
        self.assertIn({"persona": "R051", "suya": True}, [{k: m[k] for k in ("persona", "suya")} for m in p["marcadas"]])
        suyas = [r for r in self.recs if r["para"] == "R066"]
        orden = lazo.ordenar(suyas, {m["persona"] for m in p["marcadas"]})
        self.assertEqual(orden[0]["persona"], "R051")

    def test_el_informe_da_la_misma_cifra(self):
        """El informe del organizador cuenta lo mismo que /api/lazo."""
        informe = json.loads((lazo.SALIDA / "informe.json").read_text(encoding="utf-8"))
        self.assertIn(f"{self.c['recuperadas']} de {self.c['no_pasaron']}", informe["cifras"].values())

    def test_la_api(self):
        from fastapi.testclient import TestClient

        from app.web.servidor import app
        cliente = TestClient(app)
        sala = cliente.get("/api/lazo").json()
        self.assertEqual((sala["recuperadas"], sala["no_pasaron"]), (40, 43))
        self.assertNotIn("persona", sala)           # sin ?p=, solo cifras: nada de ids
        self.assertFalse([v for v in sala.values() if isinstance(v, str) and reglas._ID.search(v)])
        ignacio = cliente.get("/api/lazo", params={"p": "R066"}).json()
        self.assertEqual(ignacio["persona"]["marcadas"][0]["persona"], "R051")


if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Pruebas del número en directo (vivo.py y /api/vivo).

    python -m pytest app/web/probar_vivo.py

Las primeras, con datos de juguete. La última reproduce la noche simulada entera por la misma Noche del
servidor y comprueba que la cifra sube sin bajar nunca, que al final da 22 de 65, como valor.json, y que
los encuentros calculados en directo son los mismos de encuentros.json. Necesita posiciones.jsonl (no va
al repo: lo rehace app/simulador/simulador.py); si no está, se salta.
"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import vivo  # noqa: E402

SIM = RAIZ / "app" / "simulador" / "salida"


def enc(a, b, s=120):
    return {"a": a, "b": b, "segundos": s, "veces": 1, "grupo_max": 2}


class Juguete(unittest.TestCase):
    pares = [{"a": "R001", "b": "R002", "paso": True}, {"a": "R003", "b": "R001", "paso": True},
             {"a": "R004", "b": "R005", "paso": False}]

    def test_sin_encuentros_no_ha_pasado_ninguna(self):
        self.assertEqual(vivo.pasadas(self.pares, []), [False, False, False])
        self.assertEqual(vivo.resumen([False] * 3), {"valian": 3, "pasaron": 0, "pct": 0})

    def test_la_pareja_no_tiene_orden(self):
        # El detector da (R001, R003) y valor.json (R003, R001): es la misma pareja.
        self.assertEqual(vivo.pasadas(self.pares, [enc("R001", "R003")]), [False, True, False])

    def test_cuenta_lo_de_ahora_no_lo_de_final_de_noche(self):
        # valor.json dice que la primera pasó, pero todavía no ha coincidido: no cuenta.
        paso = vivo.pasadas(self.pares, [enc("R004", "R005"), enc("R008", "R009")])
        self.assertEqual(paso, [False, False, True])
        self.assertEqual([p["paso"] for p in vivo.con_paso(self.pares, paso)], paso)
        self.assertEqual([p["paso"] for p in self.pares], [True, True, False])   # sin tocar las originales

    def test_porcentaje_redondeado_como_valor_json(self):
        self.assertEqual(vivo.resumen([True] * 22 + [False] * 43)["pct"], 34)
        self.assertEqual(vivo.resumen([]), {"valian": 0, "pasaron": 0, "pct": 0})

    def test_lineas_encendidas_solo_numeros(self):
        red = {"puntos": 5, "lineas": [[3, 1, True, "mentoría"], [0, 2, False, "trabajo"], [4, 0, True, ""]]}
        self.assertEqual(vivo.lineas_encendidas(red), [[3, 1], [4, 0]])

    def test_minuto(self):
        self.assertEqual(vivo.minuto(1000.0 + 90, 1000.0), 1.5)
        self.assertIsNone(vivo.minuto(None, 1000.0))


@unittest.skipUnless((SIM / "posiciones.jsonl").exists(), "falta posiciones.jsonl (python app/simulador/simulador.py)")
class NocheEntera(unittest.TestCase):
    """La noche simulada, mensaje a mensaje, por la Noche del servidor y su /api/vivo."""

    @classmethod
    def setUpClass(cls):
        import servidor
        cls.S = servidor
        # Sin el hilo que prepara los saltos en el tiempo: aquí no hace falta y tarda.
        with mock.patch.object(servidor.Noche, "preparar", lambda self: None):
            cls.noche = servidor.Noche(50, False)
        servidor.noche = cls.noche
        valor = json.loads((SIM / "valor.json").read_text(encoding="utf-8"))
        cls.pares, cls.r = valor["pares"], valor["resumen"]
        n = cls.noche
        cls.cifras, prox = [], n.t0
        for m in n.mensajes:
            if m["t"] >= prox:                              # la cifra al empezar cada 5 minutos
                cls.cifras.append(vivo.resumen(vivo.pasadas(cls.pares, n.encuentros()))["pasaron"])
                prox += 300
            n.entrar(m)
            n.i += 1
        cls.final = servidor.api_vivo()

    def test_al_final_da_22_de_65(self):
        f = self.final
        self.assertEqual((f["pasaron"], f["valian"], f["pct"]), (22, 65, 34))
        self.assertEqual((f["pasaron"], f["valian"], f["pct"]), (self.r["pasaron"], self.r["valian_la_pena"], self.r["pct"]))
        self.assertTrue(f["fin"])
        self.assertGreaterEqual(f["minuto"], 59.9)

    def test_la_cifra_sube_durante_la_noche(self):
        # A las 19:00, 19:05… 19:55 y al final. Nunca baja: una pareja que ha coincidido ya no se descuenta.
        c = self.cifras + [self.final["pasaron"]]
        self.assertEqual(c, sorted(c), f"la cifra baja en algún momento: {c}")
        self.assertEqual(c, [0, 3, 6, 6, 8, 12, 15, 15, 16, 19, 20, 20, 22])

    def test_mismas_parejas_que_valor_json(self):
        # Las que pasaron en directo son justo las que valor.json marca como pasadas, ya en la red anónima.
        red_final = self.S.red_anonima(self.pares, self.r["asistentes"])
        self.assertEqual(self.final["lineas"], vivo.lineas_encendidas(red_final))
        self.assertEqual(len(self.final["lineas"]), 22)

    def test_mismos_encuentros_que_encuentros_json(self):
        guardados = json.loads((SIM / "encuentros.json").read_text(encoding="utf-8"))
        self.assertEqual(vivo.vistas(self.noche.encuentros()), vivo.vistas(guardados))
        self.assertEqual(len(guardados), 397)


if __name__ == "__main__":
    unittest.main()

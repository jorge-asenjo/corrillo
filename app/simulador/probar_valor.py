"""Pruebas del número del organizador (valor.py) y de los veredictos de Claude (app/motor/valor.py).

No llaman a la API: usan lo guardado en app/motor/salida/valor_claude.json.

Uso, desde la raíz del proyecto:
    .venv\\Scripts\\python.exe app\\simulador\\probar_valor.py
"""
import copy
import json
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ)]

import valor  # noqa: E402
from kit import cargar  # noqa: E402

from app.motor import valor as motor_valor  # noqa: E402
from app.motor.kit import cargar as cargar_sala  # noqa: E402

KIT = cargar()
SALA = cargar_sala()
ENTRADAS = valor.entradas()
JUICIO = valor.leer_juicio()


class Reglas(unittest.TestCase):
    def test_da_lo_mismo_que_antes(self):
        """La versión de reglas sigue disponible y da las cifras de antes (41 de 135)."""
        r = valor.calcular(*ENTRADAS, fuente="reglas")
        self.assertEqual((r["resumen"]["valian_la_pena"], r["resumen"]["pasaron"], r["resumen"]["pct"]), (135, 41, 30))
        self.assertEqual(r["resumen"]["fuente"], "reglas")


class Claude(unittest.TestCase):
    def setUp(self):
        self.out = valor.calcular(*ENTRADAS, fuente="claude", juicio=JUICIO)

    def test_reproducible(self):
        """Lo guardado en valor.json sale igual al recalcularlo desde los veredictos, sin la API."""
        guardado = json.loads((AQUI / "salida/valor.json").read_text(encoding="utf-8"))
        if guardado["resumen"].get("fuente") != "claude":
            self.skipTest("valor.json está con las reglas")
        self.assertEqual(self.out, guardado)

    def test_formato_que_leen_las_pantallas(self):
        claves = {"asistentes", "valian_la_pena", "pasaron", "pct", "pasaron_por_motivo",
                  "personas_sin_ninguna", "personas_con_3_o_mas", "pendientes_por_persona_media"}
        self.assertTrue(claves <= self.out["resumen"].keys())
        for p in self.out["pares"]:
            self.assertEqual(list(p)[:4], ["a", "b", "motivos", "paso"])
            self.assertLess(p["a"], p["b"])
            self.assertTrue(p["motivos"])
            self.assertTrue(set(p["motivos"]) <= set(motor_valor.MOTIVOS))
            self.assertTrue(p["porque"] and set(p["porque"]) <= {p["a"], p["b"]})

    def test_nadie_que_ya_se_conocia(self):
        self.assertFalse([p for p in self.out["pares"] if KIT.se_conocen(p["a"], p["b"])])

    def test_parejas_unicas(self):
        claves = [(p["a"], p["b"]) for p in self.out["pares"]]
        self.assertEqual(len(claves), len(set(claves)))

    def test_cuentas(self):
        r, pares = self.out["resumen"], self.out["pares"]
        self.assertEqual(r["valian_la_pena"], len(pares))
        self.assertEqual(r["pasaron"], sum(p["paso"] for p in pares))
        vistos = {frozenset((e["a"], e["b"])) for e in ENTRADAS[1]}
        self.assertTrue(all(p["paso"] == (frozenset((p["a"], p["b"])) in vistos) for p in pares))

    def test_la_historia(self):
        """Ignacio (R066) y Andrés (R051): vale la pena y no pasó."""
        par = next((p for p in self.out["pares"] if (p["a"], p["b"]) == ("R051", "R066")), None)
        self.assertIsNotNone(par)
        self.assertFalse(par["paso"])
        self.assertIn("R066", par["porque"])

    def test_privacidad(self):
        for n in range(1, valor.MINIMO_PERSONAS):
            self.assertEqual(valor.personas(n), "menos de 5")
        for clave in ("personas_sin_ninguna", "personas_con_3_o_mas"):
            v = self.out["resumen"][clave]
            self.assertTrue(v == 0 or v == "menos de 5" or v >= valor.MINIMO_PERSONAS)

    def test_veredictos_en_orden(self):
        """El repaso sin llamadas: cobertura, validación y entradas iguales a las que vio Claude."""
        self.assertTrue(motor_valor.comprobar(SALA))


class Combinacion(unittest.TestCase):
    """Cómo se juntan los dos lados de una pareja, con veredictos inventados."""

    def juicio(self, veredictos: dict[str, list[dict]]) -> dict:
        j = {"personas": {p: {"veredictos": []} for p in IDS}, "marcas": {}}
        for p, lista in veredictos.items():
            j["personas"][p]["veredictos"] = lista
        return j

    def test_vale_si_vale_para_uno(self):
        a, b = IDS_NUEVOS
        j = self.juicio({a: [{"persona": b, "nivel": "media", "motivos": ["mentoría"], "porque": "x"}],
                         b: [{"persona": a, "nivel": "no", "motivos": [], "porque": "y"}]})
        pares = valor.pares_claude(IDS, KIT, j)
        self.assertEqual(len(pares), 1)
        self.assertEqual((pares[0]["nivel"], pares[0]["mutua"], pares[0]["porque"]), ("media", False, {a: "x"}))

    def test_mutua_junta_motivos(self):
        a, b = IDS_NUEVOS
        j = self.juicio({a: [{"persona": b, "nivel": "media", "motivos": ["mentoría"], "porque": "x"}],
                         b: [{"persona": a, "nivel": "alta", "motivos": ["negocio"], "porque": "y"}]})
        p = valor.pares_claude(IDS, KIT, j)[0]
        self.assertEqual((p["motivos"], p["nivel"], p["mutua"]), (["mentoría", "negocio"], "alta", True))

    def test_no_y_no_no_vale(self):
        a, b = IDS_NUEVOS
        j = self.juicio({a: [{"persona": b, "nivel": "no", "motivos": [], "porque": "x"}]})
        self.assertEqual(valor.pares_claude(IDS, KIT, j), [])

    def test_incompleto_no_se_rellena(self):
        j = copy.deepcopy(JUICIO)
        j["personas"].pop(IDS[0])
        with self.assertRaises(valor.JuicioIncompleto):
            valor.pares_claude(IDS, KIT, j)
        j = copy.deepcopy(JUICIO)
        j["marcas"] = {IDS[0]: ["la API falló"]}
        with self.assertRaises(valor.JuicioIncompleto):
            valor.pares_claude(IDS, KIT, j)


class Validacion(unittest.TestCase):
    """Lo que el código rechaza de una respuesta de Claude (y le hace repetir)."""

    def lista(self, p: str, cambios: dict[str, dict]) -> motor_valor.ListaVeredictos:
        vs = [{"persona": q, "porque": "Sin encaje concreto.", "motivos": [], "nivel": "no"}
              for q in motor_valor.candidatos(SALA, p)]
        for v in vs:
            v.update(cambios.get(v["persona"], {}))
        return motor_valor.ListaVeredictos.model_validate({"veredictos": vs})

    def test_lista_buena(self):
        self.assertEqual(motor_valor.errores(SALA, "R066", self.lista("R066", {})), [])

    def test_falta_sobra_y_repetido(self):
        l = self.lista("R066", {})
        quitado = l.veredictos.pop(0)
        l.veredictos.append(l.veredictos[0])
        l.veredictos.append(motor_valor.Veredicto(persona="R020", porque="x", motivos=[], nivel="no"))  # lo conoce
        texto = " | ".join(motor_valor.errores(SALA, "R066", l))
        self.assertIn(f"falta el veredicto de {quitado.persona}", texto)
        self.assertIn("repetido", texto)
        self.assertIn("R020 no está en la lista", texto)

    def test_empresa_objetivo_sin_hecho(self):
        sin_hecho = next(q for q in motor_valor.candidatos(SALA, "R066") if not motor_valor.en_su_lista(SALA, "R066", q))
        l = self.lista("R066", {sin_hecho: {"nivel": "alta", "motivos": ["empresa objetivo"]}})
        self.assertTrue(any("sin hecho comprobado" in e for e in motor_valor.errores(SALA, "R066", l)))
        con_hecho = self.lista("R066", {"R051": {"nivel": "alta", "motivos": ["empresa objetivo"]}})
        self.assertEqual(motor_valor.errores(SALA, "R066", con_hecho), [])

    def test_nivel_y_motivos_coherentes(self):
        l = self.lista("R066", {"R051": {"nivel": "no", "motivos": ["negocio"]}})
        self.assertTrue(any("nivel «no» con motivos" in e for e in motor_valor.errores(SALA, "R066", l)))
        l = self.lista("R066", {"R051": {"nivel": "media", "motivos": []}})
        self.assertTrue(any("no tiene motivo" in e for e in motor_valor.errores(SALA, "R066", l)))

    def test_textos(self):
        l = self.lista("R066", {"R051": {"porque": "Andrés (R051) " + "x" * 300}})
        errores = " | ".join(motor_valor.errores(SALA, "R066", l))
        self.assertIn("identificador interno", errores)
        self.assertIn("caracteres", errores)

    def test_candidatos_excluyen_conocidos(self):
        for p in SALA.ids:
            self.assertFalse(set(motor_valor.candidatos(SALA, p)) & (SALA.conoce[p] | {p}))

    def test_el_prompt_no_ve_la_noche(self):
        """Claude decide antes del evento: en lo que recibe no hay encuentros ni minutos."""
        texto = motor_valor.usuario(SALA, "R066") + motor_valor.sistema(SALA)
        # Las marcas con las que el motor le pasa los encuentros a Claude en «te faltó conocer».
        for marca in ("En el evento coincidió con", "min, ya se conocían", "min, no se conocían",
                      "no coincidió con nadie", "encuentros.json"):
            self.assertNotIn(marca, texto)


IDS = sorted(p["id"] for p in ENTRADAS[0] if p["id"] in ENTRADAS[2])
IDS_NUEVOS = next((a, b) for i, a in enumerate(IDS) for b in IDS[i + 1:] if not KIT.se_conocen(a, b))

if __name__ == "__main__":
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    unittest.main(verbosity=2)

"""Pruebas de la lectura del kit: app/motor/kit.py y app/simulador/kit.py, con el kit real de kit/.

Comprueba lo que trae el kit (lo que dice kit/LEEME.md y las cuentas de cada tabla, igual en CSV y en
JSON), las 48 de Madrid y que los dos lectores dicen lo mismo de las mismas personas. Sin Claude.

    python -m pytest app/motor/probar_kit.py
    python -m unittest app.motor.probar_kit -v
"""
import csv
import importlib.util
import json
import re
import unittest
from collections import Counter

from app.motor import kit as kit_motor

KIT = kit_motor.RAIZ / "kit"


def _cargar_lector_simulador():
    """app/simulador no es un paquete (sus scripts se lanzan sueltos): se carga kit.py por su ruta."""
    spec = importlib.util.spec_from_file_location("kit_simulador", kit_motor.RAIZ / "app" / "simulador" / "kit.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


kit_sim = _cargar_lector_simulador()


def csv_de(nombre: str) -> list[dict]:
    with open(KIT / "csv" / f"{nombre}.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def json_de(nombre: str) -> list[dict]:
    return json.loads((KIT / "json" / f"{nombre}.json").read_text(encoding="utf-8"))


RESPUESTAS = csv_de("respuestas")
HISTORIAL = csv_de("historial_laboral")
EMPRESAS = csv_de("empresas")
RELACIONES = csv_de("relaciones")
SALA = kit_motor.cargar()
KIT_SIM = kit_sim.cargar()


class ElKit(unittest.TestCase):
    """Lo que trae kit/: las cuentas de cada tabla, lo que dice LEEME.md y el CSV igual que el JSON."""

    def test_cuentas(self):
        self.assertEqual(len(RESPUESTAS), 200)
        self.assertEqual(len(RELACIONES), 415)
        self.assertEqual(len(HISTORIAL), 788)
        self.assertEqual(len(EMPRESAS), 655)

    def test_lo_que_dice_el_leeme(self):
        leeme = (KIT / "LEEME.md").read_text(encoding="utf-8")
        self.assertEqual(int(re.search(r"(\d+) respuestas a una encuesta", leeme).group(1)), len(RESPUESTAS))
        self.assertEqual(int(re.search(r"(\d+) personas aceptan una entrevista", leeme).group(1)),
                         sum(r["p19_acepta_entrevista"] == "Sí" for r in RESPUESTAS))
        self.assertIn("entre estas 200 personas", leeme)

    def test_csv_y_json_traen_lo_mismo(self):
        """LEEME.md: «un CSV por pestaña y un JSON por pestaña, con los mismos datos»."""
        for nombre in ("respuestas", "historial_laboral", "empresas", "relaciones", "cuestionario"):
            with self.subTest(tabla=nombre):
                de_csv, de_json = csv_de(nombre), json_de(nombre)
                self.assertEqual(len(de_csv), len(de_json))
                for a, b in zip(de_csv, de_json):
                    self.assertEqual(list(a), list(b))
                    self.assertEqual(a, {k: "" if v is None else str(v) for k, v in b.items()})

    def test_ids_unicos_y_referencias_que_existen(self):
        ids = [r["id"] for r in RESPUESTAS]
        empresas = [e["empresa_id"] for e in EMPRESAS]
        self.assertEqual(len(set(ids)), 200)
        self.assertEqual(len(set(empresas)), 655)
        for r in RELACIONES:
            self.assertIn(r["persona_a"], ids)
            self.assertIn(r["persona_b"], ids)
            self.assertNotEqual(r["persona_a"], r["persona_b"])
        self.assertEqual(len({frozenset((r["persona_a"], r["persona_b"])) for r in RELACIONES}), 415)
        for h in HISTORIAL:
            self.assertIn(h["persona_id"], ids)
            if h["empresa_id"]:
                self.assertIn(h["empresa_id"], empresas)
        for r in RESPUESTAS:
            for e in re.findall(r"E\d{3}", r["p26_empresas_objetivo"] or ""):
                self.assertIn(e, empresas)

    def test_ciudades(self):
        ciudades = Counter(r["ciudad"] for r in RESPUESTAS)
        self.assertEqual(ciudades["Madrid"], 48)
        self.assertEqual(sum(ciudades.values()), 200)


class LectorMotor(unittest.TestCase):
    """app/motor/kit.py: la sala de Madrid."""

    def test_las_48_de_madrid(self):
        madrid = sorted(r["id"] for r in RESPUESTAS if r["ciudad"] == "Madrid")
        self.assertEqual(SALA.ids, madrid)
        self.assertEqual(len(SALA.ids), 48)

    def test_conoce_es_simetrico_y_dentro_de_la_sala(self):
        for pid, conocidos in SALA.conoce.items():
            self.assertNotIn(pid, conocidos)
            for otro in conocidos:
                self.assertIn(otro, SALA.filas)
                self.assertIn(pid, SALA.conoce[otro])

    def test_conoce_son_las_relaciones_entre_los_de_la_sala(self):
        dentro = {frozenset((r["persona_a"], r["persona_b"])) for r in RELACIONES
                  if r["persona_a"] in SALA.filas and r["persona_b"] in SALA.filas}
        leidas = {frozenset((a, b)) for a, cs in SALA.conoce.items() for b in cs}
        self.assertEqual(leidas, dentro)
        self.assertEqual(len(leidas), 144)        # app/simulador/NOTAS.md: «144 de 1.128» se conocían

    def test_etapas_en_orden_y_todas(self):
        madrid = [h for h in HISTORIAL if h["persona_id"] in SALA.filas]
        self.assertEqual(sum(len(v) for v in SALA.etapas.values()), len(madrid))
        for pid, etapas in SALA.etapas.items():
            ordenes = [int(e["orden"]) for e in etapas]
            self.assertEqual(ordenes, sorted(ordenes))
            self.assertTrue(all(e["persona_id"] == pid for e in etapas))

    def test_historial_y_actuales(self):
        for pid in SALA.ids:
            hist = SALA.historial(pid)
            self.assertEqual(len(hist), len(set(hist)))
            self.assertNotIn("", hist)
            self.assertLessEqual(SALA.actuales(pid), set(hist))
            for e in hist:
                self.assertIn(e, SALA.empresas)

    def test_discrecion(self):
        discretos = {r["id"] for r in RESPUESTAS if r["ciudad"] == "Madrid"
                     and r["p01_situacion_laboral"] == "Empleado/a y buscando cambio"}
        self.assertTrue(discretos)
        self.assertEqual({p for p in SALA.ids if SALA.discreto(p)}, discretos)

    def test_listas_de_la_encuesta(self):
        for pid in SALA.ids:
            for lista in (SALA.busca(pid), SALA.ofrece(pid)):
                self.assertTrue(all(x and x == x.strip() and ";" not in x for x in lista))
            self.assertTrue(all(re.fullmatch(r"E\d{3}", e) for e in SALA.objetivo(pid)))

    def test_ignacio_y_andres(self):
        """El caso de la demo: no se conocen y Andrés está en una empresa de la P26 de Ignacio."""
        self.assertEqual(SALA.pila("R066"), "Ignacio")
        self.assertEqual(SALA.pila("R051"), "Andrés")
        self.assertNotIn("R051", SALA.conoce["R066"])
        self.assertEqual(SALA.conoce["R066"] & SALA.conoce["R051"], {"R020", "R053", "R067", "R198"})
        self.assertTrue(set(SALA.objetivo("R066")) & set(SALA.historial("R051")))

    def test_otra_ciudad(self):
        self.assertEqual(len(kit_motor.cargar("Barcelona").ids), Counter(r["ciudad"] for r in RESPUESTAS)["Barcelona"])
        self.assertEqual(kit_motor.cargar("Atlantis").ids, [])


class LectorSimulador(unittest.TestCase):
    """app/simulador/kit.py: lo que necesitan el simulador y las cifras."""

    def test_las_48_de_madrid(self):
        self.assertEqual(len(KIT_SIM.personas), 48)

    def test_cercania_solo_dentro_de_la_sala(self):
        for pareja, cercania in KIT_SIM.cercania.items():
            self.assertEqual(len(pareja), 2)
            self.assertTrue(pareja <= set(KIT_SIM.personas))
            # simulador.py solo distingue «Media» del resto; la única «Fuerte» del kit no es de Madrid.
            self.assertIn(cercania, {"Débil", "Media"})

    def test_p15_entre_1_y_5(self):
        for p in KIT_SIM.personas.values():
            self.assertIn(p.p15, range(1, 6))

    def test_se_conocen_es_simetrico(self):
        for pareja in KIT_SIM.cercania:
            a, b = sorted(pareja)
            self.assertTrue(KIT_SIM.se_conocen(a, b))
            self.assertTrue(KIT_SIM.se_conocen(b, a))
        self.assertFalse(KIT_SIM.se_conocen("R066", "R051"))

    def test_empresa_objetivo_de_ignacio_y_andres(self):
        self.assertIn(frozenset(("R066", "R051")), KIT_SIM.parejas_empresa_objetivo())


class LosDosLectoresCoinciden(unittest.TestCase):
    """El simulador y el motor leen el kit cada uno a su manera: de las mismas personas dicen lo mismo."""

    def test_mismas_personas(self):
        self.assertEqual(sorted(KIT_SIM.personas), SALA.ids)

    def test_mismos_nombres_y_roles(self):
        for pid, p in KIT_SIM.personas.items():
            self.assertEqual(p.nombre, SALA.nombre(pid))
            self.assertEqual(p.rol, SALA.rol(pid))

    def test_mismos_conocidos(self):
        for pid in SALA.ids:
            self.assertEqual(KIT_SIM.conocidos(pid), SALA.conoce[pid], pid)
        self.assertEqual(len(KIT_SIM.cercania), sum(len(c) for c in SALA.conoce.values()) // 2)

    def test_mismo_historial(self):
        for pid, p in KIT_SIM.personas.items():
            self.assertEqual(p.historial, set(SALA.historial(pid)), pid)

    def test_misma_p26(self):
        for pid, p in KIT_SIM.personas.items():
            self.assertEqual(p.objetivo, set(SALA.objetivo(pid)), pid)

    def test_mismas_parejas_de_empresa_objetivo(self):
        """La P26 que cuenta el simulador (valor por reglas) es la misma que ve el motor."""
        desde_motor = {frozenset((a, b)) for a in SALA.ids for b in SALA.ids
                       if a != b and set(SALA.objetivo(a)) & set(SALA.historial(b))}
        self.assertEqual(KIT_SIM.parejas_empresa_objetivo(), desde_motor)

    def test_coinciden_en_todas_las_ciudades(self):
        for ciudad in sorted({r["ciudad"] for r in RESPUESTAS}):
            with self.subTest(ciudad=ciudad):
                sala, k = kit_motor.cargar(ciudad), kit_sim.cargar(ciudad)
                self.assertEqual(sorted(k.personas), sala.ids)
                for pid in sala.ids:
                    self.assertEqual(k.conocidos(pid), sala.conoce[pid])


if __name__ == "__main__":
    unittest.main(verbosity=2)

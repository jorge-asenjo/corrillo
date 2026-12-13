"""Pruebas de reglas.py: lo que el motor promete que es exacto. Sin llamar a Claude. Desde la raíz:

    python -m pytest app/motor/probar_reglas.py
    python -m unittest app.motor.probar_reglas -v

Las reglas se prueban con una sala pequeña hecha a mano (se sabe qué tiene que salir) y, al final,
sobre lo guardado en app/motor/salida/ (recomendaciones.json e informe.json).
"""
import json
import re
import unittest
from pathlib import Path

from app.motor import reglas
from app.motor.esquemas import Candidato, Encuentro, Recomendacion
from app.motor.kit import DISCRETO, RAIZ, Sala, cargar

TEXTO = "Trabaja en lo que buscas y le vendría bien tu experiencia."


def sala_de_prueba() -> Sala:
    """Seis personas. Dana busca cambio sin que lo sepa su empresa (E001), donde también está Ciro.
    Bea conoce a Dana y a Ciro. Eva estuvo en E001 hace años. Ana y Fito no tienen nada que ver."""
    def fila(pid: str, nombre: str, situacion: str = "Empleado/a") -> dict:
        return {"id": pid, "nombre_ficticio": nombre, "rol_actual": "rol", "p01_situacion_laboral": situacion,
                "p10_objetivos": "", "p22_puede_ayudar": "", "p26_empresas_objetivo": ""}

    def etapa(empresa: str, actual: str, inicio: str = "2020-01", fin: str = "") -> dict:
        return {"empresa_id": empresa, "empresa": f"Empresa {empresa}", "puesto": "puesto",
                "actual": actual, "inicio": inicio, "fin": fin}

    filas = {
        "R001": fila("R001", "Ana A."), "R002": fila("R002", "Bea B."), "R003": fila("R003", "Ciro C."),
        "R004": fila("R004", "Dana D.", DISCRETO), "R005": fila("R005", "Eva E."), "R006": fila("R006", "Fito F."),
    }
    etapas = {pid: [] for pid in filas}
    etapas["R003"] = [etapa("E001", "Sí")]
    etapas["R004"] = [etapa("E001", "Sí")]
    etapas["R005"] = [etapa("E001", "No", "2015-01", "2018-12"), etapa("E002", "Sí", "2019-01")]
    conoce = {pid: set() for pid in filas}
    for a, b in (("R002", "R004"), ("R002", "R003")):
        conoce[a].add(b)
        conoce[b].add(a)
    return Sala(filas, etapas, conoce, {"E001": "Empresa E001", "E002": "Empresa E002"})


def candidato(persona: str, fuerza: str = "media", mutuo: bool = False, texto: str = TEXTO) -> Candidato:
    return Candidato(persona=persona, tiene_lo_que_buscas=texto, le_aportas=TEXTO, te_contestaria=TEXTO,
                     como_empezar=TEXTO, mutuo=mutuo, fuerza=fuerza)


class Discrecion(unittest.TestCase):
    def setUp(self):
        self.sala = sala_de_prueba()
        self.vistos = reglas.vistos_por_persona([], self.sala)

    def test_los_dos_sentidos(self):
        """Dana no recibe a Ciro (su empresa actual) y Ciro tampoco recibe a Dana."""
        self.assertEqual(reglas.motivo_fuera(self.sala, self.vistos, "R004", "R003"), "discreción")
        self.assertEqual(reglas.motivo_fuera(self.sala, self.vistos, "R003", "R004"), "discreción")
        self.assertNotIn("R003", reglas.elegibles(self.sala, self.vistos, "R004"))
        self.assertNotIn("R004", reglas.elegibles(self.sala, self.vistos, "R003"))

    def test_solo_la_empresa_actual(self):
        """Eva estuvo en E001 hace años: no es compañera de Dana y sí puede salirle."""
        self.assertIsNone(reglas.motivo_fuera(self.sala, self.vistos, "R004", "R005"))
        self.assertIsNone(reglas.motivo_fuera(self.sala, self.vistos, "R005", "R004"))

    def test_sin_nadie_discreto_no_aplica(self):
        sala = sala_de_prueba()
        sala.filas["R004"]["p01_situacion_laboral"] = "Empleado/a"
        self.assertIsNone(reglas.motivo_fuera(sala, self.vistos, "R004", "R003"))

    def test_lo_demas_va_antes(self):
        vistos = reglas.vistos_por_persona([Encuentro(a="R001", b="R005", segundos=90, veces=1, grupo_max=2)], self.sala)
        self.assertEqual(reglas.motivo_fuera(self.sala, vistos, "R001", "R001"), "misma persona")
        self.assertEqual(reglas.motivo_fuera(self.sala, vistos, "R002", "R004"), "ya se conocen")
        self.assertEqual(reglas.motivo_fuera(self.sala, vistos, "R005", "R001"), "ya coincidieron")

    def test_no_se_propone_de_puente_a_un_companero(self):
        """Ciro conoce a Dana y a Eva, pero a Dana no se le propone de puente a Ciro, que es de su empresa."""
        for a, b in (("R003", "R004"), ("R003", "R005")):
            self.sala.conoce[a].add(b)
            self.sala.conoce[b].add(a)
        self.assertEqual(reglas.en_comun(self.sala, "R004", "R005"), [])
        self.assertEqual(reglas.en_comun(self.sala, "R005", "R004"), ["R003"])
        for a, b in (("R006", "R004"), ("R006", "R005")):
            self.sala.conoce[a].add(b)
            self.sala.conoce[b].add(a)
        self.assertEqual(reglas.en_comun(self.sala, "R004", "R005"), ["R006"])

    def test_incumplimientos_la_ve(self):
        r = Recomendacion(para="R003", persona="R004", puesto=1, tiene_lo_que_buscas=TEXTO, le_aportas=TEXTO,
                          te_contestaria=TEXTO, en_comun=[], como_empezar=TEXTO)
        self.assertEqual(reglas.incumplimientos(self.sala, self.vistos, [r]), ["R003 recibe a R004: discreción"])


class Delata(unittest.TestCase):
    """Lo que no se le dice a un tercero de una persona discreta (_DELATA)."""

    DELATAN = [
        "Dana busca cambio", "está buscando trabajo", "busca otro empleo", "buscar un trabajo",
        "quiere cambiar de empresa", "pensando en un cambio de sector", "quiere irse pronto",
        "podría dejar su empresa", "salir de la consultora", "está en búsqueda activa", "open to work",
        "en búsqueda de algo nuevo", "BUSCA CAMBIO",
    ]
    NO_DELATAN = [
        "Lleva seis años en la empresa y conoce bien su proceso de selección.",
        "Busca perfiles de datos para su equipo.", "Cambió de sector hace años y lo cuenta bien.",
        "Le interesa conocer a gente de producto.",
    ]

    def test_frases(self):
        for frase in self.DELATAN:
            self.assertRegex(frase, reglas._DELATA)
        for frase in self.NO_DELATAN:
            self.assertNotRegex(frase, reglas._DELATA)

    def test_solo_cuando_la_persona_es_discreta(self):
        sala = sala_de_prueba()
        posibles = ["R004", "R005"]
        malo = [candidato("R004", texto="Dana busca cambio y te puede contar cómo es su empresa por dentro.")]
        fallos = reglas.errores_candidatos(sala, posibles, malo)
        self.assertTrue(any("persona discreta" in f and "busca cambio" in f for f in fallos), fallos)
        igual_de_otra = [candidato("R005", texto="Eva busca cambio y te puede contar cómo es su empresa por dentro.")]
        self.assertEqual(reglas.errores_candidatos(sala, posibles, igual_de_otra), [])


class Textos(unittest.TestCase):
    def test_lista_de_candidatos(self):
        sala = sala_de_prueba()
        posibles = ["R005", "R006"]
        self.assertEqual(reglas.errores_candidatos(sala, posibles, [candidato("R005")]), [])
        fallos = " | ".join(reglas.errores_candidatos(sala, posibles, [
            candidato("R005"), candidato("R005"), candidato("R002"), candidato("R006", texto="Habla con R005."),
        ]))
        self.assertIn("R005 está repetido", fallos)
        self.assertIn("R002 no está entre los candidatos posibles", fallos)
        self.assertIn("identificador interno", fallos)
        self.assertIn("la lista está vacía", " ".join(reglas.errores_candidatos(sala, posibles, [])))
        muchos = [candidato(f"R{i:03d}") for i in range(1, reglas.MAX_CANDIDATOS + 2)]
        self.assertIn(f"máximo {reglas.MAX_CANDIDATOS}", " ".join(reglas.errores_candidatos(sala, posibles, muchos)))

    def test_texto(self):
        self.assertEqual(reglas.errores_texto("x", "Bien."), [])
        self.assertTrue(reglas.errores_texto("x", "  "))
        self.assertTrue(reglas.errores_texto("x", "a" * (reglas.LARGO_MAX + 1)))
        self.assertTrue(reglas.errores_texto("x", "dos\nlíneas"))
        self.assertTrue(reglas.errores_texto("x", "la empresa E001"))


class Tope(unittest.TestCase):
    """Nadie sale a más de TOPE (6) personas y nadie recibe más de POR_PERSONA (5)."""

    def sala(self, n: int) -> Sala:
        filas = {f"R{i:03d}": {"nombre_ficticio": f"P{i} X.", "p01_situacion_laboral": "Empleado/a"}
                 for i in range(1, n + 1)}
        return Sala(filas, {p: [] for p in filas}, {p: set() for p in filas}, {})

    def test_tope_de_6(self):
        """Diez personas quieren a R011 y luego a R012: a cada una le salen 6, ni una más."""
        sala = self.sala(12)
        candidatos = {f"R{i:03d}": [candidato("R011"), candidato("R012")] for i in range(1, 11)}
        recs = reglas.aplicar_tope(sala, candidatos)
        veces = {p: sum(1 for r in recs if r.persona == p) for p in ("R011", "R012")}
        self.assertEqual(veces, {"R011": reglas.TOPE, "R012": reglas.TOPE})
        self.assertEqual(reglas.incumplimientos(sala, reglas.vistos_por_persona([], sala), recs), [])

    def test_incumplimientos_ve_el_tope(self):
        sala = self.sala(12)
        recs = [Recomendacion(para=f"R{i:03d}", persona="R012", puesto=1, tiene_lo_que_buscas=TEXTO,
                              le_aportas=TEXTO, te_contestaria=TEXTO, en_comun=[], como_empezar=TEXTO)
                for i in range(1, reglas.TOPE + 2)]
        self.assertEqual(reglas.incumplimientos(sala, reglas.vistos_por_persona([], sala), recs),
                         [f"R012 sale recomendada a {reglas.TOPE + 1} personas (tope {reglas.TOPE})"])

    def test_cinco_por_persona(self):
        sala = self.sala(10)
        recs = reglas.aplicar_tope(sala, {"R001": [candidato(f"R{i:03d}") for i in range(2, 10)]})
        self.assertEqual([r.persona for r in recs], ["R002", "R003", "R004", "R005", "R006"])
        self.assertEqual([r.puesto for r in recs], [1, 2, 3, 4, 5])

    def test_baja_no_se_ensena(self):
        sala = self.sala(4)
        recs = reglas.aplicar_tope(sala, {"R001": [candidato("R002", "baja"), candidato("R003")]})
        self.assertEqual([(r.persona, r.puesto) for r in recs], [("R003", 1)])

    def test_alta_y_mutuas_primero(self):
        """Si solo queda un hueco, se lo lleva la alta; entre dos medias, la mutua."""
        sala = self.sala(10)
        llenos = {f"R{i:03d}": [candidato("R010")] for i in range(1, 6)}       # 5 de las 6 plazas de R010
        recs = reglas.aplicar_tope(sala, {**llenos, "R007": [candidato("R010", "media")],
                                          "R008": [candidato("R010", "alta")]})
        self.assertIn("R008", {r.para for r in recs if r.persona == "R010"})
        self.assertNotIn("R007", {r.para for r in recs if r.persona == "R010"})
        recs = reglas.aplicar_tope(sala, {**llenos, "R007": [candidato("R010", "media")],
                                          "R008": [candidato("R010", "media", mutuo=True)]})
        self.assertIn("R008", {r.para for r in recs if r.persona == "R010"})
        self.assertNotIn("R007", {r.para for r in recs if r.persona == "R010"})

    def test_incumplimientos_cuenta_los_cinco(self):
        sala = self.sala(10)
        recs = [Recomendacion(para="R001", persona=f"R{i:03d}", puesto=i - 1, tiene_lo_que_buscas=TEXTO,
                              le_aportas=TEXTO, te_contestaria=TEXTO, en_comun=[], como_empezar=TEXTO)
                for i in range(2, 8)]
        self.assertEqual(reglas.incumplimientos(sala, reglas.vistos_por_persona([], sala), recs),
                         [f"R001 recibe 6 recomendaciones (máximo {reglas.POR_PERSONA})"])


class MenosDeCinco(unittest.TestCase):
    """Al organizador, ninguna cifra de personas entre 1 y 4, ni por arriba ni por abajo."""

    def test_agregado(self):
        for n in range(1, reglas.MINIMO_AGREGADO):
            self.assertEqual(reglas.agregado(n, 48), "menos de 5")
            self.assertEqual(reglas.agregado(48 - n, 48), "más de 43 de 48")
        self.assertEqual(reglas.agregado(0, 48), "0 de 48")
        self.assertEqual(reglas.agregado(48, 48), "48 de 48")
        self.assertEqual(reglas.agregado(5, 48), "5 de 48")
        self.assertEqual(reglas.agregado(43, 48), "43 de 48")
        self.assertEqual(reglas.agregado(3, 6), "menos de 5")

    def test_informe_de_la_sala_de_prueba(self):
        """Con 6 personas, toda cifra de personas sale protegida."""
        sala = sala_de_prueba()
        enc = [Encuentro(a="R001", b="R005", segundos=90, veces=1, grupo_max=2)]
        cifras = reglas.cifras_informe(sala, enc, reglas.vistos_por_persona(enc, sala), [], valor={})
        for etiqueta, valor in cifras.items():
            if etiqueta.startswith("Personas"):
                self.assertRegex(valor, r"^(menos de 5|más de \d+ de \d+|0 de \d+)$", etiqueta)


SALA = cargar()
SALIDA = Path(__file__).resolve().parent / "salida"


def guardado(nombre: str):
    return json.loads((SALIDA / nombre).read_text(encoding="utf-8"))


def encuentros_de_la_noche():
    """Los mismos que usa el motor por defecto (python -m app.motor)."""
    enc = reglas.leer_encuentros(RAIZ / "app" / "simulador" / "salida" / "encuentros.json", SALA)
    return enc, reglas.vistos_por_persona(enc, SALA)


class LoGuardado(unittest.TestCase):
    """recomendaciones.json e informe.json cumplen las reglas con los encuentros de la noche."""

    @classmethod
    def setUpClass(cls):
        cls.enc, cls.vistos = encuentros_de_la_noche()
        cls.recs = [Recomendacion.model_validate(r) for r in guardado("recomendaciones.json")]

    def test_reglas(self):
        self.assertEqual(reglas.incumplimientos(SALA, self.vistos, self.recs), [])

    def test_puestos_y_tope(self):
        por_para: dict[str, list[int]] = {}
        for r in self.recs:
            por_para.setdefault(r.para, []).append(r.puesto)
        for para, puestos in por_para.items():
            self.assertEqual(sorted(puestos), list(range(1, len(puestos) + 1)), para)
            self.assertLessEqual(len(puestos), reglas.POR_PERSONA)
        for persona in {r.persona for r in self.recs}:
            self.assertLessEqual(sum(1 for r in self.recs if r.persona == persona), reglas.TOPE)

    def test_textos_y_discrecion(self):
        for r in self.recs:
            for campo in ("tiene_lo_que_buscas", "le_aportas", "te_contestaria", "como_empezar"):
                texto = getattr(r, campo)
                self.assertEqual(reglas.errores_texto(campo, texto), [], f"{r.para}→{r.persona}")
                if SALA.discreto(r.persona):
                    self.assertNotRegex(texto, reglas._DELATA, f"{r.para}→{r.persona}.{campo}")

    def test_en_comun_lo_pone_el_codigo(self):
        for r in self.recs:
            self.assertEqual(r.en_comun, reglas.en_comun(SALA, r.para, r.persona))

    def test_la_historia(self):
        """Andrés (R051) es el primero de Ignacio (R066)."""
        primero = min((r for r in self.recs if r.para == "R066"), key=lambda r: r.puesto)
        self.assertEqual(primero.persona, "R051")

    def test_informe_reproducible(self):
        """Las cifras de informe.json salen igual al recalcularlas con el código de ahora."""
        informe = guardado("informe.json")
        self.assertEqual(informe["cifras"], reglas.cifras_informe(SALA, self.enc, self.vistos, self.recs))

    def test_informe_dice_lo_mismo_que_la_pantalla(self):
        """El número del organizador (valor.json) está en el informe, y no las cifras que la cámara exagera."""
        cifras = guardado("informe.json")["cifras"]
        valor = reglas.leer_valor()["resumen"]
        self.assertIn(f"{valor['pasaron']} de {valor['valian_la_pena']}", cifras.values())
        self.assertIn(reglas.agregado(valor["personas_sin_ninguna"], valor["asistentes"]), cifras.values())
        for etiqueta in cifras:
            self.assertNotRegex(etiqueta, r"3 o más personas nuevas")

    def test_tiempo_con_conocidos_dice_de_donde_sale(self):
        """Lo leen «Comparar ediciones» y las ideas del organizador. Es lo del detector (cifras.json), no la
        verdad del simulador, y la etiqueta lo dice."""
        cifras = guardado("informe.json")["cifras"]
        claves = [k for k in cifras if re.search(r"tiempo de coincidencia.*conocidos", k, re.IGNORECASE)]
        self.assertEqual(claves, [reglas.TIEMPO_CON_CONOCIDOS])
        self.assertIn("detectó la cámara", claves[0])
        sim = json.loads((RAIZ / "app" / "simulador" / "salida" / "cifras.json").read_text(encoding="utf-8"))
        self.assertEqual(cifras[claves[0]], f"{sim['detector']['pct_tiempo_con_conocidos']} %")
        self.assertLess(sim["detector"]["pct_tiempo_con_conocidos"], sim["verdad"]["pct_tiempo_con_conocidos"])

    def test_lineas_solo_con_cifras_dadas(self):
        """Lo que escribió Claude: solo cifras del informe, sin nombres y sin «hablar»."""
        informe = guardado("informe.json")
        self.assertTrue(informe["lineas"])
        permitidos = set(re.findall(r"\d+", "\n".join(f"{k}: {v}" for k, v in informe["cifras"].items())))
        nombres = {SALA.nombre(p) for p in SALA.ids}
        for linea in informe["lineas"]:
            self.assertEqual(reglas.errores_texto("línea", linea), [])
            self.assertTrue(set(re.findall(r"\d+", linea)) <= permitidos, linea)
            self.assertFalse([n for n in nombres if n in linea], linea)
            self.assertNotRegex(linea, re.compile(r"\bhabl", re.IGNORECASE))


if __name__ == "__main__":
    unittest.main(verbosity=2)

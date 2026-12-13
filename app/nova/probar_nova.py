"""Pruebas de la búsqueda en Nova con un Claude y un Nova de mentira: sin red y sin claves. Desde la raíz:

    python -m pytest app/nova/probar_nova.py
"""
import importlib
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from app.motor import llm
from app.nova import buscar, conectar

IGNACIO = "R066"            # psicólogo; en su «te faltó conocer» está Andrés (R051), médico de familia
ANDRES, ALVARO = "Andrés V.", "Álvaro M."   # Andrés le faltó conocer; con Álvaro coincidió 23 min


def mensaje(texto: str | None, stop: str = "end_turn") -> SimpleNamespace:
    contenido = [SimpleNamespace(type="thinking", thinking="...")]
    if texto is not None:
        contenido.append(SimpleNamespace(type="text", text=texto))
    uso = SimpleNamespace(input_tokens=1000, output_tokens=100, cache_creation_input_tokens=0,
                          cache_read_input_tokens=0)
    return SimpleNamespace(stop_reason=stop, content=contenido, usage=uso)


class Flujo:
    def __init__(self, m):
        self.m = m

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def __iter__(self):
        return iter(())

    def get_final_message(self):
        return self.m


class ClaudeFalso:
    """Contesta por paso (encargo o elección) con lo que haya en su cola y apunta lo que le llega."""

    def __init__(self, encargo: list, eleccion: list):
        self.colas = {buscar.ENCARGO: list(encargo), buscar.ELECCION: list(eleccion)}
        self.recibido: dict[str, list[dict]] = {buscar.ENCARGO: [], buscar.ELECCION: []}
        self.messages = self

    def stream(self, system, messages, **_):
        paso = system[0]["text"]
        texto = messages[0]["content"]
        self.recibido[paso].append(json.loads(texto.split("\n\nUn intento anterior")[0]))
        return Flujo(self.colas[paso].pop(0))


def perfil(i: int, nombre: str, puesto: str) -> dict:
    return {"profileId": f"p{i}", "fullName": nombre, "title": puesto, "headline": puesto,
            "location": "Madrid", "latestExperience": {"company": "Clínica"}, "totalYearsOfExperience": 8,
            "matchPercentage": 90}


HALLADOS = [perfil(1, ANDRES, "Médico de familia"), perfil(2, "Álvaro m", "Headhunter"),
            perfil(3, "Ismael B.", "Psiquiatra"), perfil(4, "Lucía G.", "Pediatra"),
            perfil(5, "Marta R.", "Orientadora escolar"), perfil(6, "Pablo T.", "Psicólogo infantil")]


class NovaFalsa:
    agotados = 0              # cuántas veces dice «timed out» search_execute antes de contestar
    ejecuciones_total = 0

    def herramienta(self, nombre, **args):
        if nombre == "agent_search_criteria":
            return {"searchId": 7, "criteria": {"general": {"locations": ["Madrid, Spain"], "searchName": "Prueba"},
                                                "roles": {"roles": [{"value": "Psychiatrist"}]}}}
        if nombre == "search_update":
            return {}
        if nombre == "search_execute":
            NovaFalsa.ejecuciones_total += 1
            if NovaFalsa.ejecuciones_total <= NovaFalsa.agotados:
                raise RuntimeError(["Nova search_execute: Failed to execute search: Search execution timed out",
                                    "Nova search_execute: GET /me/searches/1 failed: timeout of 30000ms exceeded"]
                                   [NovaFalsa.ejecuciones_total % 2])
            return {"data": HALLADOS, "search": {"totalResults": 500}}
        raise AssertionError(f"herramienta inesperada: {nombre}")


ENCARGO_BIEN = json.dumps({"pedido_a_nova": "Psychiatrists, pediatricians or school counselors in Madrid",
                           "falto": "Andrés era el único médico; no había psiquiatras, pediatras ni orientadores."})


def eleccion(*ids: str) -> str:
    return json.dumps({"elegidos": [{"profile_id": i, "por_que": "Te puede derivar casos."} for i in ids]})


class ConFalsos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.registro = Path(self.tmp.name) / "llamadas.jsonl"
        for p in (mock.patch.object(llm, "REGISTRO", self.registro), mock.patch.object(buscar, "Nova", NovaFalsa)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def correr(self, claude: ClaudeFalso) -> dict:
        with mock.patch.object(llm, "cliente", lambda: claude):
            return buscar.buscar(IGNACIO, guardar=False)


class Sala(ConFalsos):
    def test_claude_sabe_quien_habia_en_la_sala(self):
        claude = ClaudeFalso([mensaje(ENCARGO_BIEN)], [mensaje(eleccion("p3", "p4", "p5"))])
        self.correr(claude)
        datos = claude.recibido[buscar.ENCARGO][0]
        faltaron = {x["nombre"]: x["rol"] for x in datos["en_la_sala_te_falto_conocer"]}
        self.assertEqual(faltaron.get(ANDRES), "Médico de familia")
        self.assertIn(ALVARO, [x["nombre"] for x in datos["con_quien_coincidio"]])

    def test_no_propone_a_quien_ya_estaba_en_la_sala(self):
        claude = ClaudeFalso([mensaje(ENCARGO_BIEN)], [mensaje(eleccion("p3", "p4", "p5"))])
        res = self.correr(claude)
        pasados = [p["nombre"] for p in claude.recibido[buscar.ELECCION][0]["perfiles"]]
        self.assertNotIn(ANDRES, pasados)
        self.assertNotIn("Álvaro m", pasados)          # el mismo nombre con otra grafía
        self.assertEqual([p["nombre"] for p in res["perfiles"]], ["Ismael B.", "Lucía G.", "Marta R."])

    def test_si_claude_elige_a_alguien_de_la_sala_se_le_pide_otra_vez(self):
        claude = ClaudeFalso([mensaje(ENCARGO_BIEN)],
                             [mensaje(eleccion("p1", "p3", "p4")), mensaje(eleccion("p3", "p4", "p6"))])
        res = self.correr(claude)
        self.assertEqual(len(claude.recibido[buscar.ELECCION]), 2)
        self.assertNotIn(ANDRES, [p["nombre"] for p in res["perfiles"]])


class Reintento(ConFalsos):
    def test_respuesta_cortada_o_sin_texto_se_reintenta(self):
        claude = ClaudeFalso([mensaje(None), mensaje('{"pedido', stop="max_tokens"), mensaje(ENCARGO_BIEN)],
                             [mensaje("esto no es json"), mensaje(eleccion("p3", "p4", "p5"))])
        res = self.correr(claude)
        self.assertEqual(len(claude.recibido[buscar.ENCARGO]), 3)
        self.assertEqual(len(claude.recibido[buscar.ELECCION]), 2)
        self.assertEqual(len(res["perfiles"]), 3)
        self.assertEqual(res["uso"]["llamadas"], 5)
        self.assertEqual(res["uso"]["reintentos"], 3)

    def test_el_coste_se_apunta_como_el_resto(self):
        claude = ClaudeFalso([mensaje(ENCARGO_BIEN)], [mensaje(eleccion("p3", "p4", "p5"))])
        res = self.correr(claude)
        lineas = [json.loads(l) for l in self.registro.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(l["paso"], l["persona"]) for l in lineas], [("nova", IGNACIO)] * 2)
        self.assertAlmostEqual(res["dolares"], sum(l["dolares"] for l in lineas), places=4)
        self.assertGreater(res["dolares"], 0)

    def test_si_nova_tarda_demasiado_se_le_pide_otra_vez(self):
        claude = ClaudeFalso([mensaje(ENCARGO_BIEN)], [mensaje(eleccion("p3", "p4", "p5"))])
        with mock.patch.object(NovaFalsa, "agotados", 2), mock.patch.object(NovaFalsa, "ejecuciones_total", 0), \
                mock.patch.object(buscar.time, "sleep", lambda s: None):
            res = self.correr(claude)
            self.assertEqual(NovaFalsa.ejecuciones_total, 3)
        self.assertEqual(len(res["perfiles"]), 3)

    def test_si_falla_tres_veces_da_un_error_claro(self):
        claude = ClaudeFalso([mensaje(None)] * 3, [])
        with self.assertRaisesRegex(RuntimeError, "Claude no dio una respuesta válida"):
            self.correr(claude)


class Env(unittest.TestCase):
    LINEAS = ["# claves de la demo", "ANTHROPIC_API_KEY=sk-ant-prueba", "", "OTRA=1",
              "NOVA_CLIENT_ID=cliente", "NOVA_CLIENT_SECRET=secreto", "NOVA_ACCESS_TOKEN=viejo",
              "NOVA_REFRESH_TOKEN=refresco", "NOVA_CADUCA=0"]

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = Path(self.tmp.name) / ".env"
        self.env.write_text("\n".join(self.LINEAS) + "\n", encoding="utf-8")
        p = mock.patch.object(conectar, "ENV", self.env)
        p.start()
        self.addCleanup(p.stop)

    def a_la_vez(self, n: int, hacer) -> list:
        salida, fallos, barrera = [None] * n, [], threading.Barrier(n)

        def hilo(i):
            try:
                barrera.wait()
                salida[i] = hacer(i)
            except Exception as e:  # noqa: BLE001
                fallos.append(e)
        hilos = [threading.Thread(target=hilo, args=(i,)) for i in range(n)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(fallos, [])
        return salida

    def test_ocho_hilos_escribiendo_no_pierden_lineas(self):
        def hacer(i):
            for vez in range(25):
                conectar._guardar_env({f"NOVA_PRUEBA_{i}": str(vez)})
                self.assertEqual(conectar._leer_env()["ANTHROPIC_API_KEY"], "sk-ant-prueba")
        self.a_la_vez(8, hacer)
        lineas = self.env.read_text(encoding="utf-8").splitlines()
        for l in self.LINEAS:
            self.assertIn(l, lineas)
        env = conectar._leer_env()
        self.assertEqual({k: v for k, v in env.items() if k.startswith("NOVA_PRUEBA_")},
                         {f"NOVA_PRUEBA_{i}": "24" for i in range(8)})
        self.assertEqual(list(Path(self.tmp.name).glob("*.tmp")), [])

    def test_ocho_hilos_con_el_token_caducado_lo_renuevan_una_vez(self):
        llamadas = []

        def post(url, datos, como_json=False):
            llamadas.append(datos["refresh_token"])
            time.sleep(0.05)
            return {"access_token": "nuevo", "refresh_token": "refresco-2", "expires_in": 3600}
        with mock.patch.object(conectar, "_post", post):
            tokens = self.a_la_vez(8, lambda i: conectar.token())
        self.assertEqual(tokens, ["nuevo"] * 8)
        self.assertEqual(llamadas, ["refresco"])
        env = conectar._leer_env()
        self.assertEqual((env["ANTHROPIC_API_KEY"], env["OTRA"], env["NOVA_REFRESH_TOKEN"]),
                         ("sk-ant-prueba", "1", "refresco-2"))

    def test_la_url_del_mcp_sale_del_entorno(self):
        try:
            with mock.patch.dict(os.environ, {"NOVA_MCP_URL": "https://nova.ejemplo/recruiter/mcp"}):
                importlib.reload(conectar)
                self.assertEqual((conectar.MCP_URL, conectar.BASE),
                                 ("https://nova.ejemplo/recruiter/mcp", "https://nova.ejemplo"))
        finally:
            importlib.reload(conectar)


if __name__ == "__main__":
    unittest.main()

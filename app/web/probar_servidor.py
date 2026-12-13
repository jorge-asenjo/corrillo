"""Pruebas del servidor de la demo: el túnel es de solo lectura (salvo lo del móvil, validado y con
límite), los WebSocket aguantan mensajes rotos y la web no recibe datos de más.

    python -m pytest app/web/probar_servidor.py

Sin claves y sin red: no llama a Claude ni a Nova, no arranca el bucle de la sala y escribe en una
carpeta temporal en vez de en app/web/salida/.
"""
import importlib.util
import json
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

AQUI = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("servidor_pruebas", AQUI / "servidor.py")
servidor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(servidor)

TUNEL = {"cf-connecting-ip": "203.0.113.7"}


def esperar(condicion, segundos: float = 2.0) -> bool:
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        if condicion():
            return True
        time.sleep(0.02)
    return condicion()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.salida_antes = servidor.SALIDA
        servidor.SALIDA = Path(self.tmp.name)
        servidor.LIMITE_MOVIL = servidor.Limite(10, 60)
        servidor.noche = servidor.Noche(50.0, camara=True)
        servidor.clientes.clear()
        self.c = TestClient(servidor.app)            # sin «with»: no arranca el bucle de la sala

    def tearDown(self):
        servidor.SALIDA = self.salida_antes
        self.tmp.cleanup()

    def noche_simulada(self):
        """Una noche simulada mínima, para ver que la fuente no la borra con un mensaje malo."""
        n = servidor.noche
        n.camara = False
        n.mensajes = [{"t": 0.0, "puntos": [{"pista": 1, "x": 1.0, "y": 1.0}]},
                      {"t": 1.0, "persona": "R066", "pista": 1}]
        n.reiniciar(apuntar=False)


class Tunel(Base):
    def test_organizador_y_anfitrion_no_por_el_tunel(self):
        for metodo, ruta, cuerpo in [("post", "/api/ediciones", {"nombre": "x"}),
                                     ("delete", "/api/ediciones/abc", None),
                                     ("post", "/api/demo/borrar", {"que": ["presentaciones", "valoraciones"]}),
                                     ("post", "/api/preguntar", {"mensajes": [{"role": "user", "content": "hola"}]}),
                                     ("get", "/api/logs", None)]:
            with self.subTest(ruta=ruta):
                r = self.c.request(metodo.upper(), ruta, json=cuerpo, headers=TUNEL)
                self.assertEqual(r.status_code, 403)
        self.assertFalse((servidor.SALIDA / "ediciones.json").exists())

    def test_desde_la_sala_si(self):
        r = self.c.post("/api/ediciones", json={"nombre": "prueba"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.json()["ediciones"]), 1)

    def test_get_sala_no_cambia_nada_por_el_tunel(self):
        self.c.get("/api/sala?a=R004&b=R005", headers=TUNEL)
        self.assertEqual(servidor.noche.seguir, ("R066", "R051"))
        self.c.get("/api/sala?a=R004&b=R005")
        self.assertEqual(servidor.noche.seguir, ("R004", "R005"))

    def test_nova_nueva_por_el_tunel_sirve_lo_guardado(self):
        llamadas = []
        falso = types.ModuleType("app.nova.buscar")
        falso.buscar = lambda pid: llamadas.append(pid) or {"nuevo": True}
        antes = sys.modules.get("app.nova.buscar")
        sys.modules["app.nova.buscar"] = falso
        try:
            r = self.c.get("/api/nova/R066?nueva=1", headers=TUNEL)
            self.assertEqual(llamadas, [])
            self.assertNotEqual(r.json(), {"nuevo": True})
            self.c.get("/api/nova/R066?nueva=1")
            self.assertEqual(llamadas, ["R066"])
        finally:
            if antes is None:
                sys.modules.pop("app.nova.buscar", None)
            else:
                sys.modules["app.nova.buscar"] = antes

    def test_ordenes_de_la_sala_por_el_tunel_se_ignoran(self):
        with self.c.websocket_connect("/ws/sala", headers=TUNEL) as ws:
            ws.send_text(json.dumps({"orden": "pausa"}))
            ws.send_text(json.dumps({"orden": "vel", "valor": 1}))
            time.sleep(0.3)
            self.assertFalse(servidor.noche.pausa)
            self.assertEqual(servidor.noche.vel, 50.0)
            self.assertEqual(len(servidor.clientes), 1)     # sigue recibiendo la sala

    def test_fuente_por_el_tunel_rechazada(self):
        self.noche_simulada()
        with self.assertRaises(WebSocketDisconnect):
            with self.c.websocket_connect("/ws/fuente", headers=TUNEL) as ws:
                ws.send_text(json.dumps({"hola": 1}))
                ws.receive_text()
        self.assertFalse(servidor.noche.camara)
        self.assertEqual(len(servidor.noche.mensajes), 2)

    def test_movil_por_el_tunel_con_limite(self):
        for i in range(10):
            r = self.c.post("/api/valoracion", json={"persona": "R066", "nota": 4}, headers=TUNEL)
            self.assertEqual(r.status_code, 200, i)
        r = self.c.post("/api/valoracion", json={"persona": "R066", "nota": 4}, headers=TUNEL)
        self.assertEqual(r.status_code, 429)
        otra_ip = {"cf-connecting-ip": "198.51.100.2"}
        r = self.c.post("/api/presentacion", json={"de": "R066", "para": "R051", "accion": "pedir"}, headers=otra_ip)
        self.assertEqual(r.status_code, 200)
        # Desde la sala o la wifi no hay límite.
        for _ in range(12):
            self.assertEqual(self.c.post("/api/valoracion", json={"persona": "R051", "nota": 5}).status_code, 200)


class Validacion(Base):
    def test_valoracion_y_presentacion_no_validas(self):
        malas = [("/api/valoracion", {"persona": "R066", "nota": True}),
                 ("/api/valoracion", {"persona": "R066", "nota": "5"}),
                 ("/api/valoracion", {"persona": "NADIE", "nota": 3}),
                 ("/api/valoracion", {"persona": ["R066"], "nota": 3}),
                 ("/api/valoracion", {"persona": "R066", "nota": 3, "comentario": {"a": 1}}),
                 ("/api/presentacion", {"de": "R066", "para": "R066", "accion": "pedir"}),
                 ("/api/presentacion", {"de": "R066", "para": "NADIE", "accion": "pedir"}),
                 ("/api/presentacion", {"de": "R066", "para": "R051", "accion": "borrar"})]
        for ruta, cuerpo in malas:
            with self.subTest(cuerpo=cuerpo):
                self.assertEqual(self.c.post(ruta, json=cuerpo).status_code, 400)
        r = self.c.post("/api/valoracion", content=b"{no es json", headers={"content-type": "application/json"})
        self.assertEqual(r.status_code, 400)
        r = self.c.post("/api/valoracion", json={"persona": "R066", "nota": 3, "comentario": "x" * 5000})
        self.assertEqual(r.status_code, 413)
        r = self.c.post("/api/valoracion", json=[1, 2])
        self.assertEqual(r.status_code, 400)

    def test_mensaje_roto_no_tumba_la_sala(self):
        with self.c.websocket_connect("/ws/sala") as ws:
            for roto in ["{no es json", "[1, 2]", json.dumps({"orden": "vel"}), json.dumps({"orden": "vel", "valor": "abc"}),
                         json.dumps({"orden": "vel", "valor": "nan"}), json.dumps({"orden": "ir", "valor": None})]:
                ws.send_text(roto)
            ws.send_text(json.dumps({"orden": "pausa"}))
            self.assertTrue(esperar(lambda: servidor.noche.pausa))
            self.assertEqual(servidor.noche.vel, 50.0)
        self.assertTrue(esperar(lambda: not servidor.clientes))     # al cerrar, fuera de «clientes»

    def test_fuente_valida_antes_de_pasar_a_camara(self):
        self.noche_simulada()
        with self.c.websocket_connect("/ws/fuente") as ws:
            for roto in ["{no es json", json.dumps({"hola": 1}), json.dumps({"t": 1, "puntos": [{"pista": "a"}]}),
                         json.dumps({"t": "nan", "puntos": []}), json.dumps({"t": 1, "persona": "", "pista": 2})]:
                ws.send_text(roto)
            time.sleep(0.3)
            self.assertFalse(servidor.noche.camara)          # la noche simulada sigue entera
            self.assertEqual(len(servidor.noche.mensajes), 2)
            ws.send_text(json.dumps({"t": 10.0, "puntos": [{"pista": 3, "x": "1.5", "y": 2}]}))
            self.assertTrue(esperar(lambda: servidor.noche.camara))
            self.assertTrue(esperar(lambda: servidor.noche.ultimo is not None))
            self.assertEqual(servidor.noche.ultimo["puntos"][0]["x"], 1.5)   # ya convertido a número


class Privacidad(Base):
    def test_presentacion_solo_con_doble_si_y_solo_de_esa_pareja(self):
        pedir = lambda de, para, accion: self.c.post("/api/presentacion", json={"de": de, "para": para, "accion": accion})
        ver = lambda pid: self.c.get(f"/api/presentaciones/{pid}").json()
        pedir("R066", "R051", "pedir")
        self.assertNotIn("presentacion", ver("R066")["enviadas"][0])         # pedida: aún no hay nada
        self.assertNotIn("presentacion", ver("R051")["recibidas"][0])
        pedir("R051", "R066", "aceptar")
        recs = servidor.leer(servidor.MOTOR / "recomendaciones.json", [])
        pareja = next(r for r in recs if r["para"] == "R066" and r["persona"] == "R051")
        campos = {"voz", "tiene_lo_que_buscas", "le_aportas", "en_comun", "mensaje"}
        ignacio, andres = ver("R066")["enviadas"][0]["presentacion"], ver("R051")["recibidas"][0]["presentacion"]
        for p in (ignacio, andres):
            self.assertEqual(set(p), campos)
            self.assertEqual(p["tiene_lo_que_buscas"], pareja["tiene_lo_que_buscas"])
            self.assertEqual(len(p["en_comun"]), len(pareja["en_comun"]))
        self.assertEqual((ignacio["voz"], andres["voz"]), ("mia", "suya"))
        self.assertTrue(andres["mensaje"].startswith("Hola Ignacio, soy Andrés"))
        # Nada de otras parejas ni del resto del resumen de nadie.
        texto = json.dumps(ver("R051"), ensure_ascii=False)
        otras = [r for r in recs if {r["para"], r["persona"]} != {"R066", "R051"}]
        self.assertFalse([r["persona"] for r in otras if r["tiene_lo_que_buscas"] in texto or r["le_aportas"] in texto])
        for fuera in ("te_contestaria", "como_empezar", "coincidiste", "frase", pareja["te_contestaria"]):
            self.assertNotIn(fuera, texto)

    def test_figuras_solo_de_quien_tiene_tarjeta(self):
        self.assertEqual(self.c.get("/api/figuras").json(), {})
        servidor.noche.det.anclar({"persona": "R066", "pista": 3})
        f = self.c.get("/api/figuras").json()
        self.assertEqual(set(f), {"R066"})
        self.assertIn("rol", f["R066"])

    def test_organizador_sin_cifras_de_menos_de_5(self):
        servidor.valor_sala = lambda: {
            "valian": 65, "pasaron": 22, "pct": 34, "sin_ninguna": 3, "pendientes_media": 1.8,
            "motivos": [["mentoría", 28, 11], ["trabajo", 12, 3], ["negocio", 2, 1]], "red": {"puntos": 48, "lineas": []}}
        try:
            v = self.c.get("/api/organizador").json()["valor"]
        finally:
            servidor.valor_sala = type(self).valor_original
        self.assertEqual(v["sin_ninguna"], "menos de 5")
        self.assertEqual(v["motivos"], [["mentoría", 28, 11], ["trabajo", 12, None], ["negocio", None, None]])
        for _, t, p in v["motivos"]:
            for x in (t, p):
                self.assertFalse(isinstance(x, int) and 0 < x < 5)

    def test_organizador_con_los_datos_de_la_demo_se_ve_igual(self):
        bruto, publico = servidor.valor_sala(), self.c.get("/api/organizador").json()["valor"]
        if not bruto:
            self.skipTest("sin valor.json")
        for k in ("valian", "pasaron", "pct", "pendientes_media"):
            self.assertEqual(publico[k], bruto[k])
        if bruto["sin_ninguna"] >= 5:
            self.assertEqual(publico["sin_ninguna"], bruto["sin_ninguna"])

    def test_la_red_no_se_baraja_con_una_semilla_fija(self):
        self.assertNotEqual(servidor.SEMILLA_RED, 7)
        pares = [{"a": "R004", "b": "R005", "paso": True, "motivos": ["trabajo"]},
                 {"a": "R005", "b": "R006", "paso": False, "motivos": ["negocio"]}]
        self.assertEqual(servidor.red_anonima(pares, 3), servidor.red_anonima(pares, 3))   # estable en un arranque


Privacidad.valor_original = servidor.valor_sala


class Huella(unittest.TestCase):
    def test_huella_de_la_demo(self):
        self.assertTrue(servidor.comprobar_huella())          # el encuentros.json del repo (LF o CRLF)
        with tempfile.TemporaryDirectory() as d:
            otra = Path(d) / "encuentros.json"
            otra.write_text("[]\n", encoding="utf-8")
            self.assertFalse(servidor.comprobar_huella(otra))

    def escribir_noche(self, d: Path, separados: float) -> tuple[Path, Path, list, list]:
        pos, anc = d / "posiciones.jsonl", d / "anclajes.jsonl"
        fotos = [{"t": 100.0 + i, "puntos": [{"pista": 1, "x": 1.0, "y": 1.0}, {"pista": 2, "x": 1.0 + separados, "y": 1.0}]}
                 for i in range(200)]
        anclajes = [{"t": 100.0, "pista": 1, "persona": "R066"}, {"t": 100.0, "pista": 2, "persona": "R051"}]
        pos.write_text("".join(json.dumps(f) + "\n" for f in fotos), encoding="utf-8")
        anc.write_text("".join(json.dumps(a) + "\n" for a in anclajes), encoding="utf-8")
        return pos, anc, fotos, anclajes

    def test_huella_de_la_noche_como_ejecutar(self):
        """La huella de la noche que se reproduce es la del encuentros.json que escribiría ejecutar.py con ella."""
        import hashlib
        from detector import detectar
        with tempfile.TemporaryDirectory() as d:
            pos, anc, fotos, anclajes = self.escribir_noche(Path(d), 0.6)
            enc = detectar(iter(fotos), anclajes, modo="seguido")
            self.assertTrue(enc)
            b = json.dumps(enc, ensure_ascii=False, indent=1).encode("utf-8")
            self.assertIn(hashlib.sha1(b).hexdigest()[:12], servidor.huella_noche(pos, anc))
            self.assertIn(hashlib.sha1(b.replace(b"\n", b"\r\n")).hexdigest()[:12], servidor.huella_noche(pos, anc))

    def test_aviso_si_la_noche_que_se_reproduce_es_otra(self):
        """Un posiciones.jsonl generado en esta máquina: encuentros.json es el de la demo, pero la noche no."""
        with tempfile.TemporaryDirectory() as d:
            pos, _, _, _ = self.escribir_noche(Path(d), 0.6)
            noche = types.SimpleNamespace(preparada=True, ruta_posiciones=pos)
            antes = servidor.log.n
            servidor.comprobar_noche_reproducida(noche).join(60)
            nuevas = [e for e in servidor.log.ultimas(50) if e["id"] > antes]
            self.assertTrue(any(e["nivel"] == "aviso" and "otra noche" in e["msg"] for e in nuevas), nuevas)


class Errores(Base):
    def test_nova_no_devuelve_el_error_al_cliente(self):
        def falla(pid):
            raise RuntimeError("clave secreta sk-123 en el mensaje")
        falso = types.ModuleType("app.nova.buscar")
        falso.buscar = falla
        antes = sys.modules.get("app.nova.buscar")
        sys.modules["app.nova.buscar"] = falso
        motor, vacio = servidor.MOTOR, tempfile.TemporaryDirectory()
        servidor.MOTOR = Path(vacio.name)  # las 48 tienen su búsqueda guardada: aquí, ninguna
        try:
            r = self.c.get(f"/api/nova/{next(iter(servidor.noche.nombres))}?nueva=1")
        finally:
            servidor.MOTOR = motor
            vacio.cleanup()
            if antes is None:
                sys.modules.pop("app.nova.buscar", None)
            else:
                sys.modules["app.nova.buscar"] = antes
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("sk-123", r.text)


# --- El chat apunta lo que cuesta (con un cliente falso: sin llamar a Claude) ---------------------------
class FlujoChat:
    """Lo que devuelve client.beta.messages.stream(...) para el chat: el texto por trozos y el mensaje final."""

    def __init__(self, trozos, final):
        self.text_stream, self.final = iter(trozos), final

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self.final


class ClienteChat:
    def __init__(self, respuesta):
        self.respuesta, self.peticiones = respuesta, []
        self.beta = types.SimpleNamespace(messages=self)

    def stream(self, **peticion):
        self.peticiones.append(peticion)
        if isinstance(self.respuesta, BaseException):
            raise self.respuesta
        return self.respuesta


def final_chat(modelo="claude-fable-5-2", stop="end_turn", **uso):
    u = {"input_tokens": 1200, "output_tokens": 300, "cache_creation_input_tokens": 5000, "cache_read_input_tokens": 20000, **uso}
    return types.SimpleNamespace(model=modelo, stop_reason=stop, usage=types.SimpleNamespace(**u))


class Chat(Base):
    PREGUNTA = {"mensajes": [{"role": "user", "content": "¿Cuántas pasaron?"}]}

    def preguntar(self, respuesta):
        from unittest import mock
        from app.motor import llm
        self.falso = ClienteChat(respuesta)
        with mock.patch.object(llm, "cliente", lambda: self.falso):
            return self.c.post("/api/preguntar", json=self.PREGUNTA)

    def llamadas(self) -> list[dict]:
        ruta = servidor.SALIDA / "llamadas.jsonl"
        return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()] if ruta.exists() else []

    def test_cada_respuesta_apunta_tokens_y_dolares(self):
        r = self.preguntar(FlujoChat(["Pasaron ", "22 de 65."], final_chat()))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.text, "Pasaron 22 de 65.")
        [fila] = self.llamadas()
        self.assertEqual((fila["paso"], fila["modelo"]), ("chat", "claude-fable-5-2"))
        self.assertEqual((fila["entrada"], fila["salida"], fila["cache_escritura"], fila["cache_lectura"]), (1200, 300, 5000, 20000))
        precio = servidor.PRECIO_CHAT["claude-fable-5-2"]
        esperado = (1200 * precio["entrada"] + 300 * precio["salida"] + 5000 * precio["cache_escritura"]
                    + 20000 * precio["cache_lectura"]) / 1_000_000
        self.assertAlmostEqual(fila["dolares"], esperado, places=6)
        # El modelo, el esfuerzo y los tokens del chat no cambian.
        pet = self.falso.peticiones[0]
        self.assertEqual((pet["model"], pet["max_tokens"], pet["output_config"]), ("claude-fable-5-2", 16000, {"effort": "high"}))

    def test_otro_modelo_por_fallback_se_cobra_a_su_precio(self):
        self.preguntar(FlujoChat(["Hola."], final_chat(modelo="claude-opus-5-5", cache_creation_input_tokens=None)))
        [fila] = self.llamadas()
        self.assertEqual(fila["cache_escritura"], 0)
        self.assertAlmostEqual(fila["dolares"], (1200 * 4.00 + 300 * 20.00 + 20000 * 0.20) / 1_000_000, places=6)

    def test_sin_credenciales_un_mensaje_claro(self):
        from app.motor.llm import SinCredenciales
        for error in (TypeError("Could not resolve authentication method. Expected either api_key or auth_token to be set."),
                      SinCredenciales("No hay credenciales.")):
            with self.subTest(error=type(error).__name__):
                r = self.preguntar(error)
                self.assertEqual(r.status_code, 200)
                self.assertIn("No se puede preguntar a Claude", r.text)
                self.assertIn("credenciales", r.text)
        self.assertEqual(self.llamadas(), [])                 # sin respuesta, nada que cobrar

    def test_otro_error_no_corta_la_respuesta(self):
        r = self.preguntar(RuntimeError("se cae la red"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("No se ha podido responder", r.text)
        self.assertNotIn("se cae la red", r.text)


# --- El ritmo de la sala en /api/logs y los fallos al registro --------------------------------------------
class Logs(Base):
    def test_api_logs_da_el_ritmo_del_bucle(self):
        with TestClient(servidor.app) as c:                    # con «with»: arranca el bucle de la sala
            self.assertTrue(esperar(lambda: c.get("/api/logs?n=1").json()["estado"]["fps"] > 0, 4))
            fps = c.get("/api/logs?n=1").json()["estado"]["fps"]
        self.assertGreater(fps, servidor.FPS / 2)

    def test_los_fallos_salen_en_el_registro(self):
        with TestClient(servidor.app):                         # el arranque engancha el registro
            antes = servidor.log.n
            import logging
            logging.getLogger("vision_network.aviso").error("El aviso se apaga por un error (la sala sigue)")
            servidor.avisos_py.warning("casa.json no se puede leer")
        mensajes = [e["msg"] for e in servidor.log.ultimas(50, antes)]
        self.assertIn("El aviso se apaga por un error (la sala sigue)", mensajes)
        self.assertIn("casa.json no se puede leer", mensajes)

    def test_el_aviso_que_se_apaga_va_al_logger(self):
        from app.aviso.en_sala import Avisos

        class Roto:
            def paso(self, det, msg):
                raise ValueError("foto rara")
        a = Avisos.__new__(Avisos)
        a.roto, a.vig = None, Roto()
        with self.assertLogs("vision_network.aviso", "ERROR") as visto:
            a.paso(None, {})
        self.assertIn("se apaga", visto.output[0])
        self.assertIn("foto rara", a.roto)

    def test_casa_rota_va_al_logger(self):
        antes = servidor.RUTA_CASA
        roto = Path(self.tmp.name) / "casa.json"
        roto.write_text("{roto", encoding="utf-8")
        servidor.RUTA_CASA = roto
        try:
            with self.assertLogs("vision_network.servidor", "WARNING"):
                servidor.cargar_casa()
        finally:
            servidor.RUTA_CASA = antes
        self.assertTrue(servidor.CASA)                         # sigue con el plano anterior

    def test_las_consultas_periodicas_no_llenan_el_registro(self):
        antes = servidor.log.n
        for ruta in ("/api/avisos/R066", "/api/presentaciones/R066", "/api/organizador"):
            self.assertEqual(self.c.get(ruta).status_code, 200)
        self.assertEqual([e for e in servidor.log.ultimas(50, antes) if e["fuente"] == "http"], [])


# --- Ediciones: cifras de valor.json y del informe, enteras y nunca None ---------------------------------
class Ediciones(Base):
    def test_una_edicion_nueva_lleva_todas_sus_cifras(self):
        for pid in sorted(servidor.noche.nombres)[:5]:              # con 5 valoraciones ya hay nota media
            self.assertEqual(self.c.post("/api/valoracion", json={"persona": pid, "nota": 4}).status_code, 200)
        r = self.c.post("/api/ediciones", json={"nombre": "prueba"})
        cifras = r.json()["ediciones"][-1]["cifras"]
        nulas = [k for k, v in cifras.items() if v is None]
        self.assertEqual(nulas, [], f"cifras que salen None: {nulas}")
        for k in ("asistentes", "pasaron", "valian", "parejas_nuevas", "pct_conocidos", "valoraciones", "presentaciones"):
            self.assertIs(type(cifras[k]), int, k)
        # Lo que enseña «Comparar ediciones» con los datos de la demo (Con conocidos 35 %).
        self.assertEqual((cifras["asistentes"], cifras["pct_conocidos"], cifras["parejas_nuevas"]), (48, 35, 305))

    def test_si_falta_el_informe_saca_las_cifras_del_detector(self):
        antes = servidor.MOTOR
        servidor.MOTOR = Path(self.tmp.name)                   # sin informe.json
        try:
            cifras = servidor.resumen_edicion()
        finally:
            servidor.MOTOR = antes
        self.assertEqual((cifras["pct_conocidos"], cifras["parejas_nuevas"]), (35, 305))

    def test_numero(self):
        self.assertEqual([servidor.numero(x) for x in ("305", "35 %", "1,8", "sin datos", None, 7)], [305, 35, 1.8, None, None, 7])


# --- Persistencia: cerrojo, escritura atómica y JSON roto al registro ---------------------------------------
class Persistencia(Base):
    def test_valoraciones_a_la_vez_no_se_pierden(self):
        import threading
        pids = sorted(servidor.noche.nombres)[:40]
        errores = []

        def valorar(pid):
            try:
                if self.c.post("/api/valoracion", json={"persona": pid, "nota": 3}).status_code != 200:
                    errores.append(pid)
            except Exception as e:
                errores.append(repr(e))
        hilos = [threading.Thread(target=valorar, args=(pid,)) for pid in pids]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(errores, [])
        guardadas = json.loads((servidor.SALIDA / "valoraciones.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(guardadas), pids)

    def test_leer_cambiar_escribir_con_el_cerrojo(self):
        import threading

        def sumar():
            for _ in range(50):
                with servidor.CERROJO:
                    n = servidor.leer(servidor.SALIDA / "cuenta.json", 0)
                    servidor.guardar("cuenta.json", n + 1)
        hilos = [threading.Thread(target=sumar) for _ in range(6)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join()
        self.assertEqual(servidor.leer(servidor.SALIDA / "cuenta.json"), 300)
        self.assertEqual(list(servidor.SALIDA.glob("*.tmp")), [])      # ningún temporal a medias

    def test_json_roto_se_registra(self):
        (servidor.SALIDA / "valoraciones.json").write_text("{roto", encoding="utf-8")
        with self.assertLogs("vision_network.servidor", "ERROR") as visto:
            self.assertEqual(servidor.leer(servidor.SALIDA / "valoraciones.json", {}), {})
        self.assertIn("JSON roto", visto.output[0])
        self.assertIn("Traceback", visto.output[0])            # con la excepción, no tragada


# --- El arranque: la noche se prepara antes y sin hilo ---------------------------------------------------
class Arranque(unittest.TestCase):
    def test_la_noche_no_avanza_hasta_estar_lista(self):
        n = servidor.Noche(50.0, camara=True)
        n.camara, n.lista = False, False
        n.mensajes = [{"t": 0.0, "puntos": [{"pista": 1, "x": 1.0, "y": 1.0}]}, {"t": 1.0, "puntos": [{"pista": 1, "x": 1.0, "y": 1.0}]}]
        n.reiniciar(apuntar=False)
        n.avanzar(10)
        self.assertEqual(n.i, 0)
        n.preparar()
        self.assertTrue(n.lista and n.preparada)
        n.avanzar(10)
        self.assertEqual(n.i, 2)

    def test_sin_hilo_de_preparar(self):
        import threading
        self.assertNotIn("preparar-noche", [t.name for t in threading.enumerate()])


if __name__ == "__main__":
    unittest.main()

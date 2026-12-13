"""Pruebas de llm.pedir, la tubería de llamadas a Claude, con un cliente falso: sin red y sin clave.

El cliente falso devuelve las respuestas que pone cada prueba y guarda lo que se le pidió. Así se ve
que pedir valida con el esquema y con la comprobación propia, que al reintentar le explica a Claude el
fallo, que una respuesta cortada o una negativa no se rellena a mano y que cada intento apunta su coste.
llamadas.jsonl se escribe en una carpeta temporal: estas pruebas no tocan app/motor/salida/.

    python -m pytest app/motor/probar_llm.py
    python -m unittest app.motor.probar_llm -v
"""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import anthropic
from pydantic import BaseModel

from app.motor import llm

USUARIO = "Ordena a los candidatos de R001."
SISTEMA = "Eres el motor de recomendaciones."
VALIDOS = {"R001", "R002", "R003"}


class Respuesta(BaseModel):
    ids: list[str]
    frase: str


def bien(*ids: str) -> str:
    return json.dumps({"ids": list(ids or ["R001"]), "frase": "Os conviene hablar."})


def mensaje(texto: str | None, stop: str = "end_turn", entrada: int = 1000, salida: int = 200,
            cache_escritura: int | None = 0, cache_lectura: int | None = 0, pensamiento: str | None = None):
    """Un Message de la API con lo que lee pedir: stop_reason, content y usage."""
    content = []
    if pensamiento is not None:
        content.append(SimpleNamespace(type="thinking", thinking=pensamiento))
    if texto is not None:
        content.append(SimpleNamespace(type="text", text=texto))
    usage = SimpleNamespace(input_tokens=entrada, output_tokens=salida,
                            cache_creation_input_tokens=cache_escritura, cache_read_input_tokens=cache_lectura)
    return SimpleNamespace(stop_reason=stop, content=content, usage=usage)


def evento(tipo: str, **campos):
    return SimpleNamespace(type="content_block_delta", delta=SimpleNamespace(type=tipo, **campos))


class Flujo:
    """Lo que devuelve client.messages.stream(...): un gestor de contexto que se recorre por eventos."""

    def __init__(self, final, eventos=()):
        self.final, self.eventos = final, list(eventos)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def __iter__(self):
        return iter(self.eventos)

    def get_final_message(self):
        return self.final


class ClienteFalso:
    """Devuelve las respuestas en orden (un mensaje, un Flujo o una excepción que lanzar)."""

    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.peticiones: list[dict] = []
        self.messages = self

    def stream(self, **peticion):
        self.peticiones.append(peticion)
        if not self.respuestas:
            raise AssertionError("pedir ha hecho más llamadas de las previstas")
        r = self.respuestas.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r if isinstance(r, Flujo) else Flujo(r)


def error_api(clase, mensaje_error: str, estado: int):
    respuesta = SimpleNamespace(request=SimpleNamespace(method="POST", url="https://api.anthropic.com/v1/messages"),
                                status_code=estado, headers={})
    return clase(mensaje_error, response=respuesta, body=None)


class ConClienteFalso(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.salida = Path(carpeta.name)
        for nombre, valor in (("SALIDA", self.salida), ("REGISTRO", self.salida / "llamadas.jsonl")):
            p = mock.patch.object(llm, nombre, valor)
            p.start()
            self.addCleanup(p.stop)
        self.cuenta = llm.Cuenta()

    def pedir(self, respuestas, comprobar=None, **opciones):
        self.falso = ClienteFalso(respuestas)
        with mock.patch.object(llm, "cliente", lambda: self.falso):
            return llm.pedir(self.cuenta, "prueba", "R001", SISTEMA, USUARIO, Respuesta, comprobar, **opciones)

    def contenido(self, n: int) -> str:
        """Lo que se le mandó a Claude como mensaje del usuario en la llamada n (desde 0)."""
        return self.falso.peticiones[n]["messages"][0]["content"]

    def registro(self) -> list[dict]:
        ruta = self.salida / "llamadas.jsonl"
        return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()] if ruta.exists() else []


class ALaPrimera(ConClienteFalso):
    def test_respuesta_valida_sin_reintento(self):
        obj, errores = self.pedir([mensaje(bien("R001", "R002"))])
        self.assertEqual(errores, [])
        self.assertIsInstance(obj, Respuesta)
        self.assertEqual(obj.ids, ["R001", "R002"])
        self.assertEqual(len(self.falso.peticiones), 1)
        self.assertEqual(self.contenido(0), USUARIO)

    def test_lo_que_se_le_pide_a_la_api(self):
        self.pedir([mensaje(bien())], esfuerzo="high")
        p = self.falso.peticiones[0]
        self.assertEqual(p["model"], llm.MODELO)
        self.assertEqual(p["output_config"]["effort"], "high")
        self.assertEqual(p["output_config"]["format"],
                         {"type": "json_schema", "schema": anthropic.transform_schema(Respuesta)})
        self.assertEqual(p["thinking"]["type"], "adaptive")
        self.assertEqual(p["system"], [{"type": "text", "text": SISTEMA}])

    def test_con_cache_marca_el_sistema(self):
        self.pedir([mensaje(bien())], cache=True)
        self.assertEqual(self.falso.peticiones[0]["system"][0]["cache_control"], {"type": "ephemeral"})

    def test_lee_el_texto_y_no_el_razonamiento(self):
        obj, errores = self.pedir([mensaje(bien("R003"), pensamiento="Primero miro a R002...")])
        self.assertEqual((obj.ids, errores), (["R003"], []))

    def test_en_directo_recibe_el_razonamiento_y_la_respuesta(self):
        trozos = []
        flujo = Flujo(mensaje(bien()), [evento("thinking_delta", thinking="pienso"), evento("text_delta", text='{"ids"'),
                                         SimpleNamespace(type="message_stop")])
        obj, _ = self.pedir([flujo], en_directo=lambda tipo, texto: trozos.append((tipo, texto)))
        self.assertIsNotNone(obj)
        self.assertEqual(trozos, [("razona", "pienso"), ("responde", '{"ids"')])


class Esquema(ConClienteFalso):
    """Si la respuesta no cumple el esquema, se reintenta y en el reintento se le explica el fallo."""

    def test_reintenta_y_le_explica_el_fallo(self):
        obj, errores = self.pedir([mensaje('{"ids": "R001"}'), mensaje(bien("R002"))])
        self.assertEqual((obj.ids, errores), (["R002"], []))
        self.assertEqual(len(self.falso.peticiones), 2)
        segundo = self.contenido(1)
        self.assertTrue(segundo.startswith(USUARIO))
        self.assertIn("no pasó la validación", segundo)
        self.assertIn("no cumple el esquema", segundo)
        self.assertIn("ids", segundo)          # el campo con el tipo mal
        self.assertIn("frase", segundo)        # el campo que falta

    def test_json_roto_tambien_se_reintenta(self):
        obj, _ = self.pedir([mensaje('{"ids": ["R001"'), mensaje(bien())])
        self.assertIsNotNone(obj)
        self.assertIn("no cumple el esquema", self.contenido(1))

    def test_sin_texto_se_reintenta(self):
        obj, _ = self.pedir([mensaje(None, pensamiento="solo pienso"), mensaje(bien())])
        self.assertIsNotNone(obj)
        self.assertEqual(len(self.falso.peticiones), 2)

    def test_si_falla_siempre_no_se_rellena(self):
        obj, errores = self.pedir([mensaje('{"ids": 3}')] * (1 + llm.REINTENTOS))
        self.assertIsNone(obj)
        self.assertTrue(errores)
        self.assertTrue(all(e.startswith("no cumple el esquema") for e in errores))
        self.assertEqual(len(self.falso.peticiones), 1 + llm.REINTENTOS)

    def test_el_aviso_es_el_del_ultimo_fallo_y_no_se_acumula(self):
        self.pedir([mensaje('{"ids": 3, "frase": "x"}'), mensaje('{"ids": ["R001"]}'), mensaje(bien())])
        tercero = self.contenido(2)
        self.assertEqual(tercero.count("Un intento anterior"), 1)
        self.assertIn("frase", tercero)
        self.assertNotIn("('ids',", tercero)


class Comprobacion(ConClienteFalso):
    """Si falla la comprobación propia (ids que no existen, repetidos...), igual: reintento con el porqué."""

    @staticmethod
    def comprobar(r: Respuesta) -> list[str]:
        errores = [f"{i} no está entre los candidatos" for i in r.ids if i not in VALIDOS]
        if len(set(r.ids)) != len(r.ids):
            errores.append("hay ids repetidos")
        return errores

    def test_reintenta_y_le_explica_el_fallo(self):
        vistos = []

        def comprobar(r):
            vistos.append(r.ids)
            return self.comprobar(r)

        obj, errores = self.pedir([mensaje(bien("R001", "R999")), mensaje(bien("R001"))], comprobar)
        self.assertEqual((obj.ids, errores), (["R001"], []))
        self.assertEqual(vistos, [["R001", "R999"], ["R001"]])
        self.assertIn("- R999 no está entre los candidatos", self.contenido(1))

    def test_varios_fallos_van_todos(self):
        self.pedir([mensaje(bien("R998", "R002", "R002")), mensaje(bien())], self.comprobar)
        segundo = self.contenido(1)
        self.assertIn("R998 no está entre los candidatos", segundo)
        self.assertIn("hay ids repetidos", segundo)

    def test_si_falla_siempre_no_se_rellena(self):
        obj, errores = self.pedir([mensaje(bien("R999"))] * (1 + llm.REINTENTOS), self.comprobar)
        self.assertIsNone(obj)
        self.assertEqual(errores, ["R999 no está entre los candidatos"])

    def test_no_se_comprueba_lo_que_no_cumple_el_esquema(self):
        llamadas = []
        self.pedir([mensaje("{}"), mensaje(bien())], lambda r: llamadas.append(r) or [])
        self.assertEqual(len(llamadas), 1)


class Cortes(ConClienteFalso):
    """Una respuesta cortada (max_tokens) o una negativa (refusal) no se aprovecha ni se rellena a mano."""

    def test_max_tokens_no_se_aprovecha_aunque_el_texto_valga(self):
        obj, errores = self.pedir([mensaje(bien("R002"), stop="max_tokens"), mensaje(bien("R003"))])
        self.assertEqual((obj.ids, errores), (["R003"], []))
        self.assertIn("max_tokens", self.contenido(1))

    def test_max_tokens_siempre(self):
        obj, errores = self.pedir([mensaje('{"ids": ["R0', stop="max_tokens")] * (1 + llm.REINTENTOS))
        self.assertIsNone(obj)
        self.assertEqual(errores, ["la respuesta se cortó (max_tokens)"])

    def test_negativa_no_se_rellena(self):
        obj, errores = self.pedir([mensaje("No puedo ayudar con eso.", stop="refusal")])
        self.assertIsNone(obj)
        self.assertEqual(len(errores), 1)
        self.assertIn("refusal", errores[0])
        # La llamada que se niega también cuenta y se apunta.
        self.assertEqual(self.cuenta.pasos["prueba"]["llamadas"], 1)
        self.assertEqual(len(self.registro()), 1)

    def test_negativa_con_json_valido_tampoco_se_acepta(self):
        obj, _ = self.pedir([mensaje(bien(), stop="refusal")])
        self.assertIsNone(obj)

    def test_una_negativa_no_se_reintenta(self):
        """Repetir la misma petición tras una negativa son llamadas pagadas para nada: para en la primera."""
        obj, errores = self.pedir([mensaje("No.", stop="refusal"), mensaje(bien("R002")), mensaje(bien("R003"))])
        self.assertIsNone(obj)
        self.assertEqual(len(self.falso.peticiones), 1)
        self.assertEqual(self.cuenta.pasos["prueba"]["reintentos"], 0)
        self.assertIn("refusal", errores[0])


class Coste(ConClienteFalso):
    """Cada intento apunta tokens y dólares, en la cuenta y en llamadas.jsonl."""

    def test_precio(self):
        millon = 1_000_000
        self.assertAlmostEqual(llm.coste_de({"entrada": millon}), llm.PRECIO["entrada"])
        self.assertAlmostEqual(llm.coste_de({"salida": millon}), llm.PRECIO["salida"])
        self.assertAlmostEqual(llm.coste_de({"cache_escritura": millon}), llm.PRECIO["cache_escritura"])
        self.assertAlmostEqual(llm.coste_de({"cache_lectura": millon}), llm.PRECIO["cache_lectura"])
        self.assertEqual(llm.coste_de({}), 0)

    def test_cada_intento_se_apunta(self):
        self.pedir([mensaje("{}", entrada=1000, salida=300, cache_lectura=50_000),
                    mensaje(bien(), entrada=1200, salida=400, cache_escritura=2000)])
        paso = self.cuenta.pasos["prueba"]
        self.assertEqual((paso["entrada"], paso["salida"], paso["cache_escritura"], paso["cache_lectura"]),
                         (2200, 700, 2000, 50_000))
        self.assertEqual((paso["llamadas"], paso["reintentos"]), (2, 1))
        filas = self.registro()
        self.assertEqual([(f["paso"], f["persona"], f["intento"]) for f in filas], [("prueba", "R001", 0), ("prueba", "R001", 1)])
        self.assertEqual(filas[0]["pasada"], self.cuenta.pasada)
        for f in filas:
            uso = {k: f[k] for k in ("entrada", "salida", "cache_escritura", "cache_lectura")}
            self.assertAlmostEqual(f["dolares"], round(llm.coste_de(uso), 6))

    def test_el_resumen_suma_lo_apuntado(self):
        self.pedir([mensaje(bien(), entrada=1_000_000, salida=100_000)])
        r = self.cuenta.resumen()
        self.assertEqual(r["modelo"], llm.MODELO)
        self.assertAlmostEqual(r["total_dolares"], 4.0 + 2.0)
        self.assertAlmostEqual(r["pasos"]["prueba"]["dolares"], 6.0)

    def test_tokens_de_cache_que_faltan_cuentan_cero(self):
        self.pedir([mensaje(bien(), cache_escritura=None, cache_lectura=None)])
        fila = self.registro()[0]
        self.assertEqual((fila["cache_escritura"], fila["cache_lectura"]), (0, 0))

    def test_registro_fuera_de_la_carpeta_real(self):
        """Estas pruebas escriben en la carpeta temporal, no en app/motor/salida/llamadas.jsonl."""
        self.pedir([mensaje(bien())])
        self.assertEqual(llm.REGISTRO.parent, self.salida)
        self.assertEqual(len(self.registro()), 1)


class Credenciales(ConClienteFalso):
    """Sin credencial o sin crédito, para enseguida con SinCredenciales: no reintenta ni apunta nada."""

    def comprobar_que_para(self, error):
        with self.assertRaises(llm.SinCredenciales):
            self.pedir([error, mensaje(bien())])
        self.assertEqual(len(self.falso.peticiones), 1)
        self.assertEqual(self.registro(), [])

    def test_clave_rechazada(self):
        self.comprobar_que_para(error_api(anthropic.AuthenticationError, "invalid x-api-key", 401))

    def test_sin_permiso(self):
        self.comprobar_que_para(error_api(anthropic.PermissionDeniedError, "forbidden", 403))

    def test_sin_credito(self):
        self.comprobar_que_para(error_api(anthropic.BadRequestError, "Your credit balance is too low", 400))

    def test_sin_clave(self):
        self.comprobar_que_para(TypeError('Could not resolve authentication method. Expected either api_key...'))

    def test_otra_peticion_mala_sube_tal_cual(self):
        with self.assertRaises(anthropic.BadRequestError):
            self.pedir([error_api(anthropic.BadRequestError, "max_tokens: too large", 400)])


if __name__ == "__main__":
    unittest.main(verbosity=2)

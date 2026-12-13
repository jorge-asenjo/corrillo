"""Las llamadas a Claude: salida estructurada, validación, reintento y cuenta del coste.

Lo que devuelve Claude se valida contra el esquema y contra las comprobaciones del paso.
Si falla, se reintenta diciéndole por qué. Si vuelve a fallar, se marca. Nunca se rellena a mano.
"""
import json
import os
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Callable, TypeVar

import anthropic
from pydantic import BaseModel, ValidationError

from .kit import RAIZ

MODELO = "claude-opus-5-5"
REINTENTOS = 2
# Dólares por millón de tokens de claude-opus-5-5 (escritura de caché de 5 minutos: 1,25 × entrada).
PRECIO = {"entrada": 4.00, "salida": 20.00, "cache_escritura": 5.00, "cache_lectura": 0.20}

SALIDA = Path(__file__).resolve().parent / "salida"
REGISTRO = SALIDA / "llamadas.jsonl"

T = TypeVar("T", bound=BaseModel)


class SinCredenciales(RuntimeError):
    pass


def _cargar_env() -> None:
    """Lee las variables ANTHROPIC_* del .env de la raíz, sin pisar las que ya estén puestas."""
    ruta = RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        clave, igual, valor = linea.strip().partition("=")
        if igual and clave.startswith("ANTHROPIC_") and clave not in os.environ:
            os.environ[clave] = valor.strip().strip("\"'")


_cliente: anthropic.Anthropic | None = None


def cliente() -> anthropic.Anthropic:
    global _cliente
    if _cliente is None:
        _cargar_env()
        _cliente = anthropic.Anthropic(max_retries=6)
    return _cliente


def coste_de(uso: dict) -> float:
    return (
        uso.get("entrada", 0) * PRECIO["entrada"]
        + uso.get("salida", 0) * PRECIO["salida"]
        + uso.get("cache_escritura", 0) * PRECIO["cache_escritura"]
        + uso.get("cache_lectura", 0) * PRECIO["cache_lectura"]
    ) / 1_000_000


class Cuenta:
    """Suma el uso de cada llamada por paso y lo apunta en llamadas.jsonl."""

    def __init__(self) -> None:
        self.pasada = time.strftime("%Y%m%d-%H%M%S")
        self.pasos: dict[str, dict] = defaultdict(lambda: defaultdict(int))
        self._cerrojo = threading.Lock()

    def sumar(self, paso: str, persona: str, intento: int, usage) -> dict:
        uso = {
            "entrada": usage.input_tokens or 0,
            "salida": usage.output_tokens or 0,
            "cache_escritura": usage.cache_creation_input_tokens or 0,
            "cache_lectura": usage.cache_read_input_tokens or 0,
        }
        with self._cerrojo:
            for clave, valor in uso.items():
                self.pasos[paso][clave] += valor
            self.pasos[paso]["llamadas"] += 1
            self.pasos[paso]["reintentos"] += int(intento > 0)
            SALIDA.mkdir(exist_ok=True)
            with open(REGISTRO, "a", encoding="utf-8") as f:
                f.write(json.dumps({
                    "pasada": self.pasada, "paso": paso, "persona": persona, "intento": intento,
                    **uso, "dolares": round(coste_de(uso), 6),
                }, ensure_ascii=False) + "\n")
        return uso

    def resumen(self) -> dict:
        pasos = {p: {**dict(u), "dolares": round(coste_de(u), 4)} for p, u in self.pasos.items()}
        return {
            "pasada": self.pasada, "modelo": MODELO, "precio_por_millon": PRECIO, "pasos": pasos,
            "total_dolares": round(sum(p["dolares"] for p in pasos.values()), 4),
        }


def _formato(modelo: type[BaseModel]) -> dict:
    return {"type": "json_schema", "schema": anthropic.transform_schema(modelo)}


def _bloque_sistema(sistema: str, cache: bool) -> list[dict]:
    bloque: dict = {"type": "text", "text": sistema}
    if cache:
        bloque["cache_control"] = {"type": "ephemeral"}
    return [bloque]


def pedir(
    cuenta: Cuenta,
    paso: str,
    persona: str,
    sistema: str,
    usuario: str,
    modelo: type[T],
    comprobar: Callable[[T], list[str]] | None = None,
    esfuerzo: str = "medium",
    cache: bool = False,
    en_directo: Callable[[str, str], None] | None = None,
) -> tuple[T | None, list[str]]:
    """Una petición con salida estructurada. Devuelve (objeto validado, []) o (None, errores)."""
    aviso = ""
    errores: list[str] = []
    for intento in range(1 + REINTENTOS):
        try:
            with cliente().messages.stream(
                model=MODELO,
                max_tokens=32000,
                system=_bloque_sistema(sistema, cache),
                messages=[{"role": "user", "content": usuario + aviso}],
                thinking={"type": "adaptive", "display": "summarized"},
                output_config={"effort": esfuerzo, "format": _formato(modelo)},
            ) as flujo:
                if en_directo:
                    for evento in flujo:
                        if evento.type == "content_block_delta":
                            if evento.delta.type == "thinking_delta":
                                en_directo("razona", evento.delta.thinking)
                            elif evento.delta.type == "text_delta":
                                en_directo("responde", evento.delta.text)
                mensaje = flujo.get_final_message()
        except anthropic.AuthenticationError as e:
            raise SinCredenciales(f"La API rechaza la credencial: {e.message}") from e
        except anthropic.PermissionDeniedError as e:
            raise SinCredenciales(f"La credencial no tiene permiso: {e.message}") from e
        except anthropic.BadRequestError as e:
            if "credit balance" in str(e.message).lower():
                raise SinCredenciales("La organización de la Consola no tiene crédito.") from e
            raise
        except TypeError as e:
            if "authentication" in str(e).lower():
                raise SinCredenciales(
                    "No hay credenciales. Usa «ant auth login» o pon ANTHROPIC_API_KEY en el .env de la raíz."
                ) from e
            raise

        cuenta.sumar(paso, persona, intento, mensaje.usage)
        if mensaje.stop_reason == "refusal":
            # Una negativa no es un corte: repetir la misma petición son llamadas pagadas para nada.
            return None, [f"Claude se ha negado a responder ({mensaje.stop_reason})"]
        if mensaje.stop_reason != "end_turn":
            errores = [f"la respuesta se cortó ({mensaje.stop_reason})"]
        else:
            texto = next((b.text for b in mensaje.content if b.type == "text"), "")
            try:
                objeto = modelo.model_validate_json(texto)
            except ValidationError as e:
                errores = [f"no cumple el esquema: {err['loc']}: {err['msg']}" for err in e.errors()]
            else:
                errores = comprobar(objeto) if comprobar else []
                if not errores:
                    return objeto, []
        aviso = (
            "\n\nUn intento anterior no pasó la validación automática por esto:\n"
            + "\n".join(f"- {e}" for e in errores)
            + "\nDevuelve la respuesta completa otra vez, con eso corregido."
        )
    return None, errores

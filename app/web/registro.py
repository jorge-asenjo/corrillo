"""Registro de lo que pasa en el servidor, para la pantalla de logs (/logs).

Cada entrada lleva la hora real, la hora de la noche (si la hay), un nivel, una fuente, un mensaje y
datos opcionales. Se guardan las últimas en memoria y el bucle del servidor las reparte por WebSocket
a quien tenga abierta la pantalla. Registrar es síncrono y barato: se puede llamar desde cualquier sitio,
también desde el hilo que prepara la noche.
"""
import logging
import threading
import time
from collections import deque

NIVELES = ("debug", "info", "aviso", "error")


class Registro:
    def __init__(self, maximo: int = 3000):
        self.entradas: deque[dict] = deque(maxlen=maximo)
        self.pendientes: list[dict] = []
        self.n = 0
        self.reloj_noche = lambda: None       # el servidor lo cambia por la hora de la noche
        self._cerrojo = threading.Lock()

    def __call__(self, nivel: str, fuente: str, mensaje: str, **datos):
        with self._cerrojo:
            self.n += 1
            e = {"id": self.n, "t": round(time.time(), 3), "noche": self.reloj_noche(),
                 "nivel": nivel if nivel in NIVELES else "info", "fuente": fuente, "msg": mensaje}
            if datos:
                e["datos"] = datos
            self.entradas.append(e)
            self.pendientes.append(e)
        return e

    def sacar_pendientes(self) -> list[dict]:
        with self._cerrojo:
            p, self.pendientes = self.pendientes, []
        return p

    def ultimas(self, n: int = 800, desde: int = 0) -> list[dict]:
        with self._cerrojo:
            return [e for e in list(self.entradas)[-n:] if e["id"] > desde]


log = Registro()


class AlRegistro(logging.Handler):
    """Lo que uvicorn y Python avisan (errores, excepciones) también sale en la pantalla de logs."""

    def emit(self, record: logging.LogRecord):
        if record.levelno < logging.WARNING:
            return
        nivel = "error" if record.levelno >= logging.ERROR else "aviso"
        datos = {"logger": record.name}
        if record.exc_info:
            datos["traza"] = logging.Formatter().formatException(record.exc_info)[-2000:]
        log(nivel, "sistema", record.getMessage()[:500], **datos)

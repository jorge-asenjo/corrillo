"""Cliente mínimo del MCP de Nova Recruiter (HTTP con flujo de eventos), sin dependencias.

La dirección sale de NOVA_MCP_URL (ver app/nova/conectar.py); el token se renueva solo.
"""
from __future__ import annotations

import json
import urllib.request

from app.nova.conectar import MCP_URL, token


class Nova:
    def __init__(self) -> None:
        self.sesion: str | None = None
        self.n = 0
        self._llamar("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "vision-network", "version": "1"}})
        self._llamar("notifications/initialized", None, notificacion=True)

    def _llamar(self, metodo: str, params: dict | None, notificacion: bool = False) -> dict:
        cuerpo: dict = {"jsonrpc": "2.0", "method": metodo}
        if params is not None:
            cuerpo["params"] = params
        if not notificacion:
            self.n += 1
            cuerpo["id"] = self.n
        cab = {"Authorization": "Bearer " + token(), "Content-Type": "application/json",
               "Accept": "application/json, text/event-stream"}
        if self.sesion:
            cab["mcp-session-id"] = self.sesion
        req = urllib.request.Request(MCP_URL, data=json.dumps(cuerpo).encode(), headers=cab)
        with urllib.request.urlopen(req, timeout=180) as r:
            self.sesion = r.headers.get("mcp-session-id") or self.sesion
            texto = r.read().decode("utf-8")
        if notificacion or not texto.strip():
            return {}
        if texto.lstrip().startswith("{"):
            msg = json.loads(texto)
        else:
            datos = [l[5:].strip() for l in texto.splitlines() if l.startswith("data:")]
            if not datos:
                raise RuntimeError(f"Nova: respuesta sin datos a {metodo}: {texto[:200]!r}")
            msg = json.loads(datos[-1])
        if "error" in msg:
            raise RuntimeError(f"Nova: {msg['error']}")
        return msg["result"]

    def herramienta(self, nombre: str, **args) -> dict:
        res = self._llamar("tools/call", {"name": nombre, "arguments": args})
        texto = "".join(c.get("text", "") for c in res.get("content", []))
        if res.get("isError"):
            raise RuntimeError(f"Nova {nombre}: {texto[:300]}")
        return json.loads(texto)

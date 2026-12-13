"""Inicia sesión en Nova Recruiter (staging) una vez y guarda el acceso en el .env de la raíz.

    .venv\\Scripts\\python -m app.nova.conectar

Abre el navegador; se entra con la cuenta de Nova y se pulsa «Permitir». El .env no se sube
al repo. El acceso caduca: `token()` lo renueva solo con el refresh token.

El .env también lleva la clave de Claude, y `token()` se llama a la vez desde varios hilos (el
servidor y las búsquedas en paralelo). Por eso se lee y se escribe con un cerrojo, la escritura es
atómica (archivo temporal y os.replace) y solo un hilo renueva el acceso cada vez.

La dirección del MCP sale de NOVA_MCP_URL (entorno o .env); por defecto, el staging de Nova.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ENV = RAIZ / ".env"
PUERTO = 8765
REDIRECT = f"http://127.0.0.1:{PUERTO}/callback"
MCP_POR_DEFECTO = "https://staging-parallax.preview.novatalent.com/recruiter/mcp"

# Reentrante: token() lo coge para renovar y, dentro, _guardar_env vuelve a cogerlo.
_cerrojo = threading.RLock()


def _leer_env() -> dict[str, str]:
    with _cerrojo:
        if not ENV.exists():
            return {}
        texto = ENV.read_text(encoding="utf-8")
    out = {}
    for linea in texto.splitlines():
        k, igual, v = linea.strip().partition("=")
        if igual:
            out[k] = v.strip().strip("\"'")
    return out


def _guardar_env(nuevos: dict[str, str]) -> None:
    """Cambia solo las claves de `nuevos` y deja el resto de líneas como estaban.

    Se escribe un temporal en la misma carpeta y se cambia por el .env de una vez: si el proceso
    se corta a medias, el .env sigue entero."""
    with _cerrojo:
        lineas = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
        lineas = [l for l in lineas if l.partition("=")[0].strip() not in nuevos]
        lineas += [f"{k}={v}" for k, v in nuevos.items()]
        fd, tmp = tempfile.mkstemp(prefix=".env.", suffix=".tmp", dir=ENV.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write("\n".join(lineas) + "\n")
                f.flush()
                os.fsync(f.fileno())
            for intento in range(20):
                try:
                    os.replace(tmp, ENV)
                    break
                except PermissionError:  # Windows: otro proceso tiene el .env abierto un instante
                    if intento == 19:
                        raise
                    time.sleep(0.05)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise


MCP_URL = os.environ.get("NOVA_MCP_URL") or _leer_env().get("NOVA_MCP_URL") or MCP_POR_DEFECTO
_url = urllib.parse.urlsplit(MCP_URL)
BASE = f"{_url.scheme}://{_url.netloc}"   # el servidor de OAuth es el mismo que el del MCP


def _post(url: str, datos: dict, como_json: bool = False) -> dict:
    if como_json:
        cuerpo, tipo = json.dumps(datos).encode(), "application/json"
    else:
        cuerpo, tipo = urllib.parse.urlencode(datos).encode(), "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=cuerpo, headers={"Content-Type": tipo, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Nova {e.code} en {url}: {e.read()[:300]!r}") from None


def _guardar_tokens(t: dict, client_id: str, secreto: str) -> None:
    with _cerrojo:
        _guardar_env({
            "NOVA_CLIENT_ID": client_id,
            "NOVA_CLIENT_SECRET": secreto,
            "NOVA_ACCESS_TOKEN": t["access_token"],
            "NOVA_REFRESH_TOKEN": t.get("refresh_token", _leer_env().get("NOVA_REFRESH_TOKEN", "")),
            "NOVA_CADUCA": str(int(time.time()) + int(t.get("expires_in", 3600)) - 60),
        })


def _vigente(env: dict[str, str]) -> str | None:
    if "NOVA_ACCESS_TOKEN" not in env:
        raise RuntimeError("Nova sin conectar: .venv\\Scripts\\python -m app.nova.conectar")
    if int(env.get("NOVA_CADUCA", "0") or 0) > time.time():
        return env["NOVA_ACCESS_TOKEN"]
    return None


def token() -> str:
    """El access token vigente; lo renueva si ha caducado.

    Si varios hilos lo piden caducado a la vez, renueva solo el primero y los demás, al entrar,
    ya leen el nuevo: dos renovaciones con el mismo refresh token pueden invalidarse entre sí."""
    vigente = _vigente(_leer_env())
    if vigente:
        return vigente
    with _cerrojo:
        env = _leer_env()
        vigente = _vigente(env)
        if vigente:
            return vigente
        t = _post(f"{BASE}/oauth/token", {"grant_type": "refresh_token", "refresh_token": env["NOVA_REFRESH_TOKEN"],
                                          "client_id": env["NOVA_CLIENT_ID"],
                                          "client_secret": env.get("NOVA_CLIENT_SECRET", ""), "resource": MCP_URL})
        _guardar_tokens(t, env["NOVA_CLIENT_ID"], env.get("NOVA_CLIENT_SECRET", ""))
        return t["access_token"]


def conectar() -> None:
    reg = _post(f"{BASE}/oauth/register", {
        "client_name": "Vision Network", "redirect_uris": [REDIRECT],
        "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"],
        "token_endpoint_auth_method": "client_secret_post"}, como_json=True)
    client_id, secreto = reg["client_id"], reg.get("client_secret", "")
    verificador = secrets.token_urlsafe(48)
    reto = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
    estado = secrets.token_urlsafe(16)
    url = f"{BASE}/oauth/authorize?" + urllib.parse.urlencode({
        "response_type": "code", "client_id": client_id, "redirect_uri": REDIRECT, "state": estado,
        "code_challenge": reto, "code_challenge_method": "S256", "resource": MCP_URL})
    recibido: dict[str, str] = {}

    class Vuelta(BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))
            recibido.update(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("Vision Network ya está conectado a Nova. Puedes cerrar esta pestaña.".encode())

        def log_message(self, *a):
            pass

    servidor = HTTPServer(("127.0.0.1", PUERTO), Vuelta)
    print(flush=True)
    print("Abriendo Nova en el navegador. Si no se abre:\n" + url)
    webbrowser.open(url)
    while "code" not in recibido and "error" not in recibido:
        servidor.handle_request()
    if recibido.get("state") != estado or "code" not in recibido:
        raise SystemExit(f"Nova no dio acceso: {recibido.get('error', 'estado distinto')}")
    t = _post(f"{BASE}/oauth/token", {"grant_type": "authorization_code", "code": recibido["code"],
                                      "redirect_uri": REDIRECT, "client_id": client_id, "client_secret": secreto,
                                      "code_verifier": verificador, "resource": MCP_URL})
    _guardar_tokens(t, client_id, secreto)
    print("Conectado. Acceso guardado en .env (caduca en", t.get("expires_in"), "s; se renueva solo).")


if __name__ == "__main__":
    conectar()

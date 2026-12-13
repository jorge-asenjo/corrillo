"""El aviso dentro del servidor de la web (app/web/servidor.py).

Con la noche simulada, lo que decide Claude sale de la grabación (salida/noche.json): sin red. Si un
disparo no está grabado (otra noche, o la cámara), se pregunta a Claude en directo, en un hilo aparte,
y el aviso sale cuando llega la respuesta. Si no hay red, ese disparo se queda sin aviso.

Nada de aquí puede parar la sala: si algo falla, el aviso se apaga y la noche sigue.
"""
import logging
import math
import traceback
from collections import deque
from concurrent.futures import ThreadPoolExecutor

from app.motor.kit import cargar

from .decidir import MODELO, Grabacion, preguntar, sistema
from .vigia import PENDIENTE, Aviso, Permisos, Resultado, Vigia, clave, de_simulador_a_casa

# Hijo de vision_network: el servidor lo engancha al registro, así que sus fallos salen en la pestaña de logs.
avisos_py = logging.getLogger("vision_network.aviso")


def iniciales(nombre: str) -> str:
    return "".join(t[0] for t in nombre.replace(".", "").split()[:2]).upper()


class Avisos:
    def __init__(self, camara: bool):
        self.sala = cargar()
        self.permisos = Permisos.leer()
        self.grabacion = Grabacion()
        self.camara = camara
        self.a_casa = (lambda x, y: (x, y)) if camara else de_simulador_a_casa
        self.hilos = ThreadPoolExecutor(max_workers=2)
        self.llegadas: deque = deque()
        self._sistema: str | None = None
        self.roto: str | None = None
        self.reiniciar()

    def reiniciar(self) -> None:
        self.vig = Vigia(self.sala, self.permisos, self._decidir, self.a_casa)
        self.directo: tuple[Aviso, Resultado | None] | None = None
        self.llegadas.clear()

    # --- Lo que viene del detector ---

    def paso(self, det, msg: dict) -> None:
        if self.roto:
            return
        try:
            self.vig.paso(det, msg)
        except Exception:
            self.roto = traceback.format_exc(limit=3)
            avisos_py.exception("El aviso se apaga por un error (la sala sigue)")

    def _decidir(self, aviso: Aviso):
        r = self.grabacion.buscar(aviso)
        if r is not None:
            return r
        self.hilos.submit(self._preguntar, aviso, False)
        return PENDIENTE

    def _preguntar(self, aviso: Aviso, directo: bool) -> None:
        try:
            if self._sistema is None:
                self._sistema = sistema(self.sala)
            r = preguntar(self.sala, aviso.foto, self._sistema)
        except Exception as e:  # sin red, sin crédito o la API caída: ese disparo se queda sin aviso
            r = Resultado(None, "sin red", [f"{type(e).__name__}: {str(e)[:160]}"])
        self.llegadas.append((aviso, r, directo))

    def recoger(self) -> None:
        """Las respuestas que han llegado de los hilos. Se llama desde el bucle del servidor."""
        while self.llegadas:
            aviso, r, directo = self.llegadas.popleft()
            if directo:
                if self.directo and self.directo[0] is aviso:
                    aviso.resultado = r
                    self.directo = (aviso, r)
            elif aviso in self.vig.avisos:          # si la noche se reinició, la respuesta ya no cuenta
                self.vig.llega(aviso, r)

    # --- La llamada en directo (tecla L) ---

    def en_directo(self, det, pid: str) -> bool:
        """Pregunta a Claude ahora mismo por pid, con la sala de este instante. No cuenta para los topes."""
        foto = self.vig.foto_de(det, pid)
        if not foto:
            return False
        aviso = Aviso(self.vig.t, pid, clave(foto), foto, None)
        self.directo = (aviso, None)
        self.hilos.submit(self._preguntar, aviso, True)
        return True

    def quien_en_directo(self, seguir: tuple[str, str]) -> str:
        """Por quién pregunta la tecla L: quien recibió el aviso que se ve, o el segundo de los que se siguen."""
        f = self._fijo(seguir)
        return f.para if f else seguir[1]

    # --- Lo que se manda a la web ---

    def _fijo(self, seguir: tuple[str, str]) -> Aviso | None:
        si = [a for a in self.vig.avisos if a.avisa]
        con_ellos = [a for a in si if a.para in seguir or a.resultado.decision["persona"] in seguir]
        return (con_ellos or si or [None])[-1]

    def _tarjeta(self, aviso: Aviso, r: Resultado | None, noche, tipo: str) -> dict:
        s = self.sala
        d = (r.decision if r else None) or {}
        q = d.get("persona")
        t = {"tipo": tipo, "t": aviso.t, "para": aviso.para, "para_nombre": s.nombre(aviso.para),
             "estado": "pensando" if r is None else ("listo" if r.decision else "sin respuesta"),
             "avisar": bool(d.get("avisar")), "frase": d.get("frase", ""), "por_que": d.get("por_que", ""),
             "fuente": r.fuente if r else None, "segundos": r.segundos if r else None,
             "dolares": r.dolares if r else None, "errores": (r.errores[:2] if r else []), "modelo": MODELO}
        if q:
            empresa = ""
            if not s.discreto(q):
                actual = [e for e in s.etapas.get(q, []) if e["actual"] == "Sí"]
                empresa = actual[-1]["empresa"] if actual else ""
            c = next((c for c in aviso.foto["candidatos"] if c["id"] == q), {})
            t.update({"persona": q, "nombre": s.nombre(q), "rol": s.rol(q), "empresa": empresa,
                      "iniciales": iniciales(s.nombre(q)), "sitio": c.get("sitio"),
                      "entonces_m": c.get("distancia_m"), "ahora_m": self._distancia(aviso.para, q),
                      "juntos_min": noche.minutos_juntos(aviso.para, q),
                      "puente_nombre": s.nombre(d["puente"]) if d.get("puente") else None})
        return t

    def _distancia(self, a: str, b: str) -> float | None:
        pa, pb = self.vig.ahora.get(a), self.vig.ahora.get(b)
        return round(math.hypot(pa[0] - pb[0], pa[1] - pb[1]), 1) if pa and pb else None

    def para_web(self, noche) -> dict:
        self.recoger()
        if self.directo:
            tarjeta = self._tarjeta(*self.directo, noche, "directo")
        else:
            f = self._fijo(noche.seguir)
            tarjeta = self._tarjeta(f, f.resultado, noche, "grabado") if f else None
        hechos = [a for a in self.vig.avisos if a.resultado]
        return {
            "tarjeta": tarjeta,
            "lista": [{"t": a.t, "para": self.sala.nombre(a.para),
                       "persona": self.sala.nombre(a.resultado.decision["persona"]) if a.avisa else None,
                       "estado": "pensando" if not a.resultado else ("avisa" if a.avisa else "no avisa")}
                      for a in self.vig.avisos[-4:]][::-1],
            "cuenta": {"disparos": len(self.vig.avisos), "avisos": sum(a.avisa for a in hechos),
                       "no": sum(1 for a in hechos if a.resultado.decision and not a.avisa),
                       "dolares": round(sum(a.resultado.dolares or 0 for a in hechos), 3)},
            "roto": bool(self.roto),
        }

    def de_persona(self, pid: str, noche) -> list[dict]:
        """Los avisos que ha recibido pid esta noche, el último primero (para su móvil)."""
        self.recoger()
        return [self._tarjeta(a, a.resultado, noche, "grabado") for a in self.vig.avisos
                if a.para == pid and a.avisa][::-1]

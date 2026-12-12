"""Lectura del kit (kit/csv) para la sala de una ciudad."""
import csv
import re
from dataclasses import dataclass
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
KIT = RAIZ / "kit" / "csv"
DISCRETO = "Empleado/a y buscando cambio"


def _leer(nombre: str) -> list[dict]:
    with open(KIT / nombre, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _lista(texto: str) -> list[str]:
    return [t.strip() for t in (texto or "").split(";") if t.strip()]


@dataclass
class Sala:
    filas: dict[str, dict]              # id -> fila de respuestas.csv
    etapas: dict[str, list[dict]]       # id -> historial laboral, en orden
    conoce: dict[str, set[str]]         # id -> conocidos dentro de la sala
    empresas: dict[str, str]            # id de empresa -> nombre

    @property
    def ids(self) -> list[str]:
        return sorted(self.filas)

    def nombre(self, pid: str) -> str:
        return self.filas[pid]["nombre_ficticio"]

    def pila(self, pid: str) -> str:
        """Nombre de pila, como se usa en los textos («Andrés»)."""
        return self.nombre(pid).rsplit(" ", 1)[0]

    def rol(self, pid: str) -> str:
        return self.filas[pid]["rol_actual"]

    def discreto(self, pid: str) -> bool:
        return self.filas[pid]["p01_situacion_laboral"] == DISCRETO

    def busca(self, pid: str) -> list[str]:
        return _lista(self.filas[pid]["p10_objetivos"])

    def ofrece(self, pid: str) -> list[str]:
        return _lista(self.filas[pid]["p22_puede_ayudar"])

    def objetivo(self, pid: str) -> list[str]:
        return re.findall(r"E\d{3}", self.filas[pid]["p26_empresas_objetivo"] or "")

    def historial(self, pid: str) -> list[str]:
        vistos = []
        for e in self.etapas.get(pid, []):
            if e["empresa_id"] and e["empresa_id"] not in vistos:
                vistos.append(e["empresa_id"])
        return vistos

    def actuales(self, pid: str) -> set[str]:
        return {e["empresa_id"] for e in self.etapas.get(pid, []) if e["actual"] == "Sí" and e["empresa_id"]}


def cargar(ciudad: str = "Madrid") -> Sala:
    filas = {r["id"]: r for r in _leer("respuestas.csv") if r["ciudad"] == ciudad}
    etapas: dict[str, list[dict]] = {pid: [] for pid in filas}
    for e in _leer("historial_laboral.csv"):
        if e["persona_id"] in filas:
            etapas[e["persona_id"]].append(e)
    for lista in etapas.values():
        lista.sort(key=lambda e: int(e["orden"]))
    conoce: dict[str, set[str]] = {pid: set() for pid in filas}
    for r in _leer("relaciones.csv"):
        a, b = r["persona_a"], r["persona_b"]
        if a in filas and b in filas:
            conoce[a].add(b)
            conoce[b].add(a)
    empresas = {e["empresa_id"]: e["nombre"] for e in _leer("empresas.csv")}
    return Sala(filas, etapas, conoce, empresas)

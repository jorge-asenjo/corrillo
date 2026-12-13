"""Los formatos del motor.

Encuentro, Perfil y Recomendacion son los de docs/arquitectura.md («Los formatos») y no se cambian aquí.
Lo demás es propio del motor: lo que devuelve Claude en cada paso y lo que se guarda para las pantallas.
"""
from typing import Literal

from pydantic import BaseModel, ConfigDict


class Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Formatos acordados (docs/arquitectura.md) ---

class Encuentro(Estricto):
    a: str
    b: str
    segundos: int
    veces: int
    grupo_max: int


class Perfil(Estricto):
    id: str
    nombre: str
    rol: str
    area: str
    busca: list[str]                # P10
    busca_texto: str                # P11, resumida por Claude
    ofrece: list[str]               # P22
    ofrece_texto: str               # P22b, tal cual
    contrata: str                   # P23
    empresas_objetivo: list[str]    # P26
    empresas_historial: list[str]
    contesta_si: str                # P25, resumida por Claude
    discreto: bool                  # P1 = «Empleado/a y buscando cambio»
    conoce: list[str]               # relaciones dentro de la sala


class Recomendacion(Estricto):
    para: str
    persona: str
    puesto: int
    tiene_lo_que_buscas: str
    le_aportas: str
    te_contestaria: str
    en_comun: list[str]
    como_empezar: str


# --- Lo que devuelve Claude (salida estructurada) ---

class TextoPerfil(Estricto):
    busca_texto: str
    contesta_si: str


class Candidato(Estricto):
    persona: str
    tiene_lo_que_buscas: str
    le_aportas: str
    te_contestaria: str
    como_empezar: str
    mutuo: bool
    fuerza: Literal["alta", "media", "baja"]


class ListaCandidatos(Estricto):
    candidatos: list[Candidato]


class Frase(Estricto):
    frase: str


class TextoInforme(Estricto):
    lineas: list[str]


# --- Lo que se guarda para las pantallas ---

class Coincidencia(Estricto):
    persona: str
    nombre: str
    rol: str
    minutos: int
    veces: int
    ya_os_conociais: bool


class Resumen(Estricto):
    persona: str
    nombre: str
    frase: str | None               # None si Claude no pasó la validación (ver marcas.json)
    coincidiste: list[Coincidencia]
    te_falto: list[Recomendacion]
    personas_conocidas: int         # de las de «coincidiste», cuántas conocía ya
    personas_nuevas: int


class Informe(Estricto):
    cifras: dict[str, str]          # etiqueta -> valor ya redactado («31 de 48», «menos de 5»)
    lineas: list[str] | None        # None si Claude no pasó la validación

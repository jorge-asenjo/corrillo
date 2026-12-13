"""Qué conversaciones valdrían la pena en la sala, decidido por Claude antes del evento.

Claude lee la inscripción de toda la sala y, para cada persona (la lectora), da un veredicto sobre
cada una de las personas que no conoce: si a la lectora le vale la pena esa conversación, por qué
motivo y por qué. No ve los encuentros: decide antes de saber qué pasó.

Lo exacto lo pone el código: quién queda fuera (ya se conocen, discreción), los hechos de la P26 y la
validación. Lo que devuelve Claude se guarda en salida/valor_claude.json; app/simulador/valor.py lo
lee y cuenta cuáles pasaron, sin llamar a la API.

Desde la raíz del proyecto:

    python -m app.motor.valor              pide los veredictos que falten (reutiliza lo guardado)
    python -m app.motor.valor --rehacer    los pide todos otra vez
    python -m app.motor.valor --comprobar  repasa lo guardado, sin llamar a Claude
    python -m app.motor.valor --repeticion otra pasada entera en valor_claude_repeticion.json (no cuenta)
"""
import argparse
import hashlib
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

import anthropic

from . import prompts, reglas
from .esquemas import Estricto
from .kit import Sala, cargar
from .llm import MODELO, SALIDA, Cuenta, SinCredenciales, pedir

ARCHIVO = SALIDA / "valor_claude.json"
REPETICION = SALIDA / "valor_claude_repeticion.json"   # otra pasada igual, solo para medir si sale lo mismo
ESFUERZO = "medium"
HILOS = 8
PASO = "valor"
LARGO_MAX = 240
MOTIVOS = ("empresa objetivo", "trabajo", "entrevista", "mentoría", "negocio")


# --- Lo que devuelve Claude ---

class Veredicto(Estricto):
    persona: str
    porque: str
    motivos: list[Literal["empresa objetivo", "trabajo", "entrevista", "mentoría", "negocio"]]
    nivel: Literal["alta", "media", "no"]


class ListaVeredictos(Estricto):
    veredictos: list[Veredicto]


# --- Lo exacto: candidatos y hechos ---

def candidatos(sala: Sala, p: str) -> list[str]:
    """Todas las personas de la sala que p no conoce. Fuera también las de discreción (como en el motor)."""
    salida = []
    for q in sala.ids:
        if q == p or q in sala.conoce[p]:
            continue
        if (sala.discreto(p) or sala.discreto(q)) and sala.actuales(p) & sala.actuales(q):
            continue
        salida.append(q)
    return salida


def en_su_lista(sala: Sala, p: str, q: str) -> list[str]:
    """Empresas de la P26 de p en las que q está o estuvo, ya redactadas."""
    salida = []
    for e in sala.objetivo(p):
        etapas = [x for x in sala.etapas[q] if x["empresa_id"] == e]
        if etapas:
            ahora = any(x["actual"] == "Sí" for x in etapas)
            salida.append(f"{'está ahora' if ahora else 'estuvo'} en {sala.empresas[e]} ({etapas[-1]['puesto']}), "
                          f"empresa de la P26 de la lectora")
    return salida


# --- El prompt ---

SISTEMA = """\
Trabajas dentro de Vision Network, una herramienta para eventos de networking presenciales. Antes \
del evento, con las inscripciones de toda la sala, se decide qué conversaciones valdría la pena que \
pasaran. Durante el evento, una cámara cuenta cuáles pasaron. El organizador recibe la cifra: de las \
conversaciones que valían la pena, cuántas pasaron. Tú haces la lista, una persona cada vez: la \
persona lectora.

Debajo tienes las fichas de toda la sala, con sus respuestas a la inscripción. En cada petición \
recibirás quién es la lectora y la lista de las personas de la sala que no conoce (el código ya ha \
quitado a las que conoce). Da un veredicto para cada una de ellas: si a la lectora le vale la pena \
hablar con esa persona en este evento.

## Cuándo vale la pena

Vale si el candidato tiene algo concreto que la lectora ha dicho que busca. Lo que busca está en sus \
casillas (P10), pero sobre todo en su texto libre: a quién quiere conocer (P11), su reto (P9), su \
situación (P2) y las empresas donde quiere tener a alguien (P26). Léelo entero: «médicos de familia \
que me deriven pacientes» o «alguien que haya dado el salto a farma» no salen de ninguna casilla. Lo \
que tiene el candidato está en su rol, su trayectoria, su historial, en qué puede ayudar (P22, P22b) \
y si contrata (P23).

Parecerse en sector o en puesto, sin más, no basta. Que el candidato ofrezca mentoría o presentar a \
gente de su red tampoco: casi toda la sala lo ofrece. Tiene que haber un encaje que la lectora \
reconocería como suyo al leerlo.

Juzga solo lo que gana la lectora. Lo que gana el candidato se decide cuando él sea el lector. Que se \
contesten o no, o que tengan conocidos en común, no cambia el veredicto.

Niveles:
- alta: tiene justo lo que la lectora busca.
- media: le sirve de verdad para lo que busca, aunque no sea exacto.
- no: no hay un encaje concreto, o es flojo.

## Motivos

Uno o más si vale; ninguno si es «no».
- empresa objetivo: está o estuvo en una empresa de la P26 de la lectora. Solo cuando venga como \
hecho comprobado en la lista de candidatos, y solo si ese paso le sirve a la lectora para lo que \
busca en esa empresa.
- trabajo: la lectora quiere cambiar de trabajo o de sector y el candidato contrata, o influye en \
quién se contrata, en lo que ella busca. O la lectora contrata y el candidato encaja en lo que busca.
- entrevista: la lectora quiere preparar entrevistas con alguien de dentro y el candidato está o \
estuvo dentro del tipo de empresa o puesto al que ella quiere ir.
- mentoría: el candidato ya hizo el camino que la lectora quiere hacer o domina lo que quiere aprender.
- negocio: clientes, pacientes, derivaciones, socios, proveedores, encargos o inversión.

## Los hechos

Con algunos candidatos viene un «hecho comprobado». Lo ha calculado el código con los datos: es \
exacto. Todo lo demás tiene que estar en las fichas. No deduzcas empresas, cargos ni conocidos que \
no aparezcan.

## Qué devuelves

Un veredicto por cada candidato de la lista, ni uno más ni uno menos, con:
- persona: su id.
- porque: una frase de 200 caracteres como mucho. Si vale, qué busca la lectora y qué tiene el \
candidato, con el dato concreto. Si no vale, la razón principal en pocas palabras. Llama a cada uno \
por su nombre de pila, sin ids.
- motivos y nivel, como arriba.

Usa el mismo criterio con toda la sala: el organizador comparará eventos con esta cifra."""


def sistema(sala: Sala) -> str:
    """Instrucciones y sala entera: igual para todas las personas, va delante y entra en la caché."""
    fichas = "\n\n".join(prompts.ficha(sala, pid) for pid in sala.ids)
    return f"{SISTEMA}\n\n## La sala ({len(sala.ids)} personas)\n\n{fichas}"


def usuario(sala: Sala, p: str) -> str:
    lineas = []
    for q in candidatos(sala, p):
        hechos = en_su_lista(sala, p, q)
        lineas.append(f"- {q} · {sala.nombre(q)} · {sala.rol(q)}"
                      + (" | Hecho comprobado: " + "; ".join(hechos) + "." if hechos else ""))
    return "\n".join([
        f"Persona lectora: {p} · {sala.nombre(p)} (su ficha está arriba, con el resto de la sala).",
        "",
        f"Candidatos ({len(lineas)}), todas las personas de la sala que no conoce:",
        *lineas,
    ])


# --- Validación (más allá del esquema) ---

_ID = re.compile(r"\b[RE]\d{3}\b")


def errores(sala: Sala, p: str, lista: ListaVeredictos) -> list[str]:
    posibles = candidatos(sala, p)
    fallos = []
    ids = [v.persona for v in lista.veredictos]
    for repetido in sorted({i for i in ids if ids.count(i) > 1}):
        fallos.append(f"{repetido} está repetido")
    for falta in [q for q in posibles if q not in ids]:
        fallos.append(f"falta el veredicto de {falta}")
    for v in lista.veredictos:
        if v.persona not in posibles:
            fallos.append(f"{v.persona} no está en la lista de candidatos")
            continue
        if v.nivel == "no" and v.motivos:
            fallos.append(f"{v.persona}: nivel «no» con motivos; si no vale, motivos va vacío")
        if v.nivel != "no" and not v.motivos:
            fallos.append(f"{v.persona}: vale ({v.nivel}) y no tiene motivo")
        if len(set(v.motivos)) != len(v.motivos):
            fallos.append(f"{v.persona}: motivos repetidos")
        if "empresa objetivo" in v.motivos and not en_su_lista(sala, p, v.persona):
            fallos.append(f"{v.persona}: «empresa objetivo» sin hecho comprobado (no está ni estuvo en "
                          f"ninguna empresa de la P26 de la lectora)")
        texto = v.porque
        if not texto.strip():
            fallos.append(f"{v.persona}.porque: vacío")
        if len(texto) > LARGO_MAX:
            fallos.append(f"{v.persona}.porque: {len(texto)} caracteres, máximo {LARGO_MAX}")
        if "\n" in texto:
            fallos.append(f"{v.persona}.porque: tiene saltos de línea")
        if _ID.search(texto):
            fallos.append(f"{v.persona}.porque: contiene un identificador interno; usa nombres")
    return fallos


# --- Archivo ---

def huella(*trozos: str) -> str:
    return hashlib.sha1("\x00".join(trozos).encode("utf-8")).hexdigest()[:12]


def huella_entrada(sala: Sala, sis: str, p: str) -> str:
    """Si cambia algo de lo que ve Claude (sala, prompt, modelo, esfuerzo o esquema), se pide otra vez."""
    esquema = json.dumps(anthropic.transform_schema(ListaVeredictos), sort_keys=True)
    return huella(MODELO, ESFUERZO, esquema, sis, usuario(sala, p))


def leer() -> dict:
    if ARCHIVO.exists():
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    return {"personas": {}, "marcas": {}}


def guardar(datos: dict) -> None:
    SALIDA.mkdir(exist_ok=True)
    datos["personas"] = dict(sorted(datos["personas"].items()))
    ARCHIVO.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


# --- La pasada ---

def generar(sala: Sala, rehacer: bool) -> None:
    sis = sistema(sala)
    datos = {"personas": {}, "marcas": {}} if rehacer else leer()
    datos.setdefault("marcas", {})
    huellas = {p: huella_entrada(sala, sis, p) for p in sala.ids}
    pendientes = [p for p in sala.ids if datos["personas"].get(p, {}).get("huella") != huellas[p]]
    print(f"Valor: {len(pendientes)} personas por pedir, {len(sala.ids) - len(pendientes)} ya guardadas "
          f"({MODELO}, esfuerzo {ESFUERZO}).")
    cuenta = Cuenta()
    cerrojo = threading.Lock()
    inicio = time.time()

    def tarea(p: str) -> None:
        try:
            lista, fallos = pedir(cuenta, PASO, p, sis, usuario(sala, p), ListaVeredictos,
                                  lambda l: errores(sala, p, l), esfuerzo=ESFUERZO, cache=True)
        except SinCredenciales:
            raise
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            lista, fallos = None, [f"la API falló: {getattr(e, 'message', e)}; vuelve a lanzar el paso"]
        with cerrojo:
            if lista is None:
                datos["marcas"][p] = fallos
                datos["personas"].pop(p, None)
                print(f"  MARCADO {p}: {'; '.join(fallos)}")
            else:
                datos["marcas"].pop(p, None)
                orden = {q: i for i, q in enumerate(candidatos(sala, p))}
                datos["personas"][p] = {
                    "huella": huellas[p],
                    "veredictos": sorted((v.model_dump() for v in lista.veredictos), key=lambda v: orden[v["persona"]]),
                }
                vale = sum(1 for v in lista.veredictos if v.nivel != "no")
                print(f"  {p} {sala.nombre(p)}: {vale} de {len(lista.veredictos)} valen")
            guardar(datos)

    if pendientes:
        tarea(pendientes[0])                    # la primera sola, para que deje escrita la caché
        with ThreadPoolExecutor(max_workers=HILOS) as grupo:
            for futuro in [grupo.submit(tarea, p) for p in pendientes[1:]]:
                futuro.result()
    uso = cuenta.resumen()
    uso["segundos"] = round(time.time() - inicio)
    datos["modelo"], datos["esfuerzo"] = MODELO, ESFUERZO
    if pendientes:
        datos["ultima_pasada"] = uso
    guardar(datos)
    print(f"\nCoste de esta pasada: {uso['total_dolares']:.2f} $ en {uso['segundos']} s.")
    comprobar(sala)


# --- Repaso sin llamadas ---

def comprobar(sala: Sala) -> bool:
    """Revalida todo lo guardado contra la sala de ahora. Devuelve True si está completo y en orden."""
    datos = leer()
    sis = sistema(sala)
    bien = True
    faltan = [p for p in sala.ids if p not in datos["personas"]]
    viejas = [p for p in sala.ids if p in datos["personas"]
              and datos["personas"][p]["huella"] != huella_entrada(sala, sis, p)]
    rotas = {}
    for p, d in datos["personas"].items():
        if p not in sala.filas:
            rotas[p] = ["no está en la sala"]
            continue
        fallos = errores(sala, p, ListaVeredictos.model_validate({"veredictos": d["veredictos"]}))
        if fallos:
            rotas[p] = fallos
    conocidas = [(p, v["persona"]) for p, d in datos["personas"].items() for v in d["veredictos"]
                 if v["persona"] in sala.conoce.get(p, set())]
    print(f"Veredictos guardados: {len(datos['personas'])} de {len(sala.ids)} personas"
          + (f"; faltan {faltan}" if faltan else "") + ".")
    print(f"Hechos con otra entrada (sala, prompt, modelo o esquema distintos): {viejas or 'ninguno'}.")
    print(f"Validación (cobertura, repetidos, motivos, P26, textos): {rotas or 'todo en orden'}.")
    print(f"Parejas que ya se conocían con veredicto: {conocidas or 'ninguna'}.")
    print(f"Marcas sin resolver: {datos.get('marcas') or 'ninguna'}.")
    if faltan or viejas or rotas or conocidas or datos.get("marcas"):
        bien = False
    total = sum(len(d["veredictos"]) for d in datos["personas"].values())
    vale = [v for d in datos["personas"].values() for v in d["veredictos"] if v["nivel"] != "no"]
    print(f"Veredictos: {total}; valen {len(vale)} ({sum(v['nivel'] == 'alta' for v in vale)} de nivel alto).")
    if "ultima_pasada" in datos:
        u = datos["ultima_pasada"]
        print(f"Última pasada: {u['total_dolares']:.2f} $ en {u.get('segundos', '?')} s ({u['modelo']}).")
    print("Todo en orden." if bien else "HAY QUE REVISARLO.")
    return bien


def main() -> None:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(prog="python -m app.motor.valor", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--comprobar", action="store_true", help="repasa lo guardado, sin llamar a Claude")
    a.add_argument("--rehacer", action="store_true", help="no reutiliza lo ya guardado")
    a.add_argument("--solo", nargs="*", help="pide solo estas personas (para probar)")
    a.add_argument("--repeticion", action="store_true",
                   help="trabaja sobre valor_claude_repeticion.json: otra pasada, para medir si sale lo mismo")
    a.add_argument("--ciudad", default="Madrid")
    args = a.parse_args()
    sala = cargar(args.ciudad)
    if args.repeticion:
        global ARCHIVO, PASO
        ARCHIVO, PASO = REPETICION, "valor_repeticion"
    if args.comprobar:
        raise SystemExit(0 if comprobar(sala) else 1)
    try:
        if args.solo:
            _solo(sala, [p for p in sala.ids if p in set(args.solo)])
        else:
            generar(sala, args.rehacer)
    except SinCredenciales as e:
        raise SystemExit(f"\n{e}")


def _solo(sala: Sala, ids: list[str]) -> None:
    """Prueba con unas pocas personas: guarda sus veredictos igual que la pasada entera."""
    sis = sistema(sala)
    datos = leer()
    cuenta = Cuenta()
    inicio = time.time()
    for p in ids:
        lista, fallos = pedir(cuenta, PASO, p, sis, usuario(sala, p), ListaVeredictos,
                              lambda l: errores(sala, p, l), esfuerzo=ESFUERZO, cache=True)
        if lista is None:
            print(f"MARCADO {p}: {fallos}")
            continue
        orden = {q: i for i, q in enumerate(candidatos(sala, p))}
        datos["personas"][p] = {"huella": huella_entrada(sala, sis, p),
                                "veredictos": sorted((v.model_dump() for v in lista.veredictos),
                                                     key=lambda v: orden[v["persona"]])}
        guardar(datos)
        for v in datos["personas"][p]["veredictos"]:
            if v["nivel"] != "no":
                print(f"  {v['nivel']:5} {sala.nombre(v['persona']):18} {', '.join(v['motivos']):28} {v['porque']}")
    uso = cuenta.resumen()
    print(f"\n{uso['total_dolares']:.3f} $ en {time.time() - inicio:.0f} s; {uso['pasos']}")


if __name__ == "__main__":
    main()

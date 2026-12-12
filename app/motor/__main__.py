"""El motor de «te faltó conocer». Desde la raíz del proyecto:

    python -m app.motor todo               perfiles, recomendaciones, resúmenes e informe
    python -m app.motor perfiles           solo un paso (también: recomendaciones, resumenes, informe)
    python -m app.motor demo R066          una llamada en directo, sin tocar lo guardado
    python -m app.motor comprobar          repasa las reglas sobre lo guardado, sin llamar a Claude
    python -m app.motor coste              lo gastado según llamadas.jsonl

Opciones: --encuentros RUTA, --rehacer (no reutiliza lo ya calculado), --ciudad Madrid.
"""
import argparse
import hashlib
import json
import re
import sys
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import anthropic

from . import prompts, reglas
from .esquemas import (
    Candidato, Coincidencia, Frase, Informe, ListaCandidatos, Perfil, Recomendacion, Resumen,
    TextoInforme, TextoPerfil,
)
from .kit import RAIZ, Sala, cargar
from .llm import REGISTRO, SALIDA, Cuenta, SinCredenciales, coste_de, pedir

AQUI = Path(__file__).resolve().parent
ENCUENTROS_SIMULADOR = RAIZ / "app" / "simulador" / "salida" / "encuentros.json"
ENCUENTROS_FALSO = AQUI / "datos" / "encuentros_falso.json"
HILOS = 6


# --- Archivos ---

def guardar(nombre: str, datos) -> None:
    SALIDA.mkdir(exist_ok=True)
    (SALIDA / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def leer(nombre: str, defecto=None):
    ruta = SALIDA / nombre
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else defecto


def marcar(paso: str, marcas: list[dict]) -> None:
    """Lo que no pasó la validación o falló en la API. Se guarda por paso; no se rellena a mano."""
    todas = leer("marcas.json", {})
    todas[paso] = marcas
    guardar("marcas.json", todas)
    for m in marcas:
        print(f"  MARCADO {m['persona']}: {'; '.join(m['errores'])}")


def en_paralelo(pendientes: list[str], tarea, primero_solo: bool = False) -> None:
    """Lanza la tarea por persona. Con primero_solo, la primera va sola para que deje escrita la caché."""
    if primero_solo and pendientes:
        tarea(pendientes[0])
        pendientes = pendientes[1:]
    with ThreadPoolExecutor(max_workers=HILOS) as grupo:
        for futuro in [grupo.submit(tarea, pid) for pid in pendientes]:
            futuro.result()


def con_api(tarea, marcas: list[dict], cerrojo: threading.Lock):
    """Si la API falla después de los reintentos del SDK, la persona queda marcada y pendiente."""
    def envuelta(pid: str) -> None:
        try:
            tarea(pid)
        except SinCredenciales:
            raise
        except anthropic.RateLimitError:
            with cerrojo:
                marcas.append({"persona": pid, "errores": ["límite de peticiones; vuelve a lanzar el paso"]})
        except anthropic.APIStatusError as e:
            with cerrojo:
                marcas.append({"persona": pid, "errores": [f"error {e.status_code} de la API: {e.message}"]})
        except anthropic.APIConnectionError:
            with cerrojo:
                marcas.append({"persona": pid, "errores": ["sin conexión con la API; vuelve a lanzar el paso"]})
    return envuelta


# --- Encuentros ---

def cargar_encuentros(sala: Sala, ruta: str | None):
    origen = Path(ruta) if ruta else (ENCUENTROS_SIMULADOR if ENCUENTROS_SIMULADOR.exists() else ENCUENTROS_FALSO)
    encuentros = reglas.leer_encuentros(origen, sala)
    huella = hashlib.sha1(origen.read_bytes()).hexdigest()[:12]
    print(f"Encuentros: {origen} ({len(encuentros)} parejas, huella {huella})"
          + ("  [DE PRUEBA, hechos a mano]" if origen == ENCUENTROS_FALSO else ""))
    return encuentros, reglas.vistos_por_persona(encuentros, sala), huella


def coincidencias_de(sala: Sala, vistos: reglas.Vistos, pid: str) -> list[Coincidencia]:
    lista = [
        Coincidencia(
            persona=q, nombre=sala.nombre(q), rol=sala.rol(q), minutos=max(1, round(e.segundos / 60)),
            veces=e.veces, ya_os_conociais=q in sala.conoce[pid],
        )
        for q, e in vistos[pid].items()
    ]
    return sorted(lista, key=lambda c: (-c.minutos, c.persona))


# --- 1. Perfiles ---

def paso_perfiles(sala: Sala, cuenta: Cuenta, rehacer: bool) -> None:
    hechos = {} if rehacer else {p["id"]: p for p in leer("perfiles.json", [])}
    pendientes = [pid for pid in sala.ids if pid not in hechos]
    print(f"Perfiles: {len(pendientes)} por hacer, {len(hechos)} ya guardados.")
    marcas, cerrojo = [], threading.Lock()

    def comprobar(t: TextoPerfil) -> list[str]:
        return reglas.errores_texto("busca_texto", t.busca_texto) + reglas.errores_texto("contesta_si", t.contesta_si)

    def tarea(pid: str) -> None:
        texto, errores = pedir(
            cuenta, "perfiles", pid, prompts.SISTEMA_PERFIL, prompts.usuario_perfil(sala, pid),
            TextoPerfil, comprobar, esfuerzo="low",
        )
        with cerrojo:
            if texto is None:
                marcas.append({"persona": pid, "errores": errores})
                return
            f = sala.filas[pid]
            hechos[pid] = Perfil(
                id=pid, nombre=f["nombre_ficticio"], rol=f["rol_actual"], area=f["area"],
                busca=sala.busca(pid), busca_texto=texto.busca_texto,
                ofrece=sala.ofrece(pid), ofrece_texto=f["p22_tema_mentoria"], contrata=f["p23_contratando"],
                empresas_objetivo=sala.objetivo(pid), empresas_historial=sala.historial(pid),
                contesta_si=texto.contesta_si, discreto=sala.discreto(pid), conoce=sorted(sala.conoce[pid]),
            ).model_dump()
            guardar("perfiles.json", [hechos[p] for p in sorted(hechos)])

    en_paralelo(pendientes, con_api(tarea, marcas, cerrojo))
    marcar("perfiles", marcas)
    print(f"  perfiles.json: {len(hechos)} de {len(sala.ids)}")


# --- 2. Recomendaciones ---

def pedir_candidatos(sala: Sala, vistos: reglas.Vistos, cuenta: Cuenta, sistema: str, pid: str,
                     paso: str = "recomendaciones", en_directo=None):
    posibles = reglas.elegibles(sala, vistos, pid)
    if not posibles:
        return [], []
    lista, errores = pedir(
        cuenta, paso, pid, sistema,
        prompts.usuario_recomendar(sala, vistos, pid, posibles, coincidencias_de(sala, vistos, pid)),
        ListaCandidatos, lambda l: reglas.errores_candidatos(sala, posibles, l.candidatos),
        esfuerzo="medium", cache=True, en_directo=en_directo,
    )
    return (lista.candidatos if lista else None), errores


def paso_recomendaciones(sala: Sala, vistos: reglas.Vistos, huella: str, cuenta: Cuenta, rehacer: bool) -> None:
    previo = leer("candidatos.json", {})
    hechos: dict[str, list[dict]] = {}
    if not rehacer and previo.get("encuentros") == huella:
        hechos = previo.get("personas", {})
    elif previo and not rehacer:
        print("  Los encuentros han cambiado: se recalcula todo.")
    pendientes = [pid for pid in sala.ids if pid not in hechos]
    print(f"Recomendaciones: {len(pendientes)} por hacer, {len(hechos)} ya guardadas.")
    sistema = prompts.sistema_recomendar(sala)
    marcas, cerrojo = [], threading.Lock()

    def tarea(pid: str) -> None:
        candidatos, errores = pedir_candidatos(sala, vistos, cuenta, sistema, pid)
        with cerrojo:
            if candidatos is None:
                marcas.append({"persona": pid, "errores": errores})
                return
            hechos[pid] = [c.model_dump() for c in candidatos]
            guardar("candidatos.json", {"encuentros": huella, "personas": {p: hechos[p] for p in sorted(hechos)}})
            print(f"  {pid} {sala.nombre(pid)}: {len(candidatos)} candidatos")

    en_paralelo(pendientes, con_api(tarea, marcas, cerrojo), primero_solo=True)
    marcar("recomendaciones", marcas)

    candidatos = {p: [Candidato.model_validate(c) for c in lista] for p, lista in hechos.items()}
    recomendaciones = reglas.aplicar_tope(sala, candidatos)
    fallos = reglas.incumplimientos(sala, vistos, recomendaciones)
    if fallos:
        raise SystemExit("Las recomendaciones rompen una regla y no se guardan:\n" + "\n".join(fallos))
    guardar("recomendaciones.json", [r.model_dump() for r in recomendaciones])
    por_persona = Counter(r.para for r in recomendaciones)
    reparto = Counter(por_persona.get(p, 0) for p in sala.ids)
    print(f"  recomendaciones.json: {len(recomendaciones)} para {len(por_persona)} personas. "
          f"Cuántas recibe cada una: {dict(sorted(reparto.items()))}")


# --- 3. Resúmenes ---

def paso_resumenes(sala: Sala, vistos: reglas.Vistos, huella: str, cuenta: Cuenta, rehacer: bool) -> None:
    recomendaciones = [Recomendacion.model_validate(r) for r in leer("recomendaciones.json", [])]
    previo = leer("frases.json", {})
    frases: dict[str, str] = previo.get("personas", {}) if not rehacer and previo.get("encuentros") == huella else {}
    pendientes = [pid for pid in sala.ids if pid not in frases]
    print(f"Resúmenes: {len(pendientes)} frases por hacer, {len(frases)} ya guardadas.")
    marcas, cerrojo = [], threading.Lock()

    def tarea(pid: str) -> None:
        coincidencias = coincidencias_de(sala, vistos, pid)

        def comprobar(f: Frase) -> list[str]:
            fallos = reglas.errores_texto("frase", f.frase)
            if len(f.frase) > 200:
                fallos.append(f"frase: {len(f.frase)} caracteres, máximo 200")
            if re.search(r"\bhabl", f.frase, re.IGNORECASE):
                fallos.append("frase: dice «hablar»; la cámara solo sabe quién coincidió con quién")
            for c in coincidencias:
                if re.search(rf"\b{re.escape(sala.pila(c.persona))}\b", f.frase):
                    fallos.append(f"frase: nombra a {sala.pila(c.persona)}; va sin nombres")
            return fallos

        frase, errores = pedir(
            cuenta, "resumenes", pid, prompts.SISTEMA_FRASE, prompts.usuario_frase(sala, pid, coincidencias),
            Frase, comprobar, esfuerzo="low",
        )
        with cerrojo:
            if frase is None:
                marcas.append({"persona": pid, "errores": errores})
                return
            frases[pid] = frase.frase
            guardar("frases.json", {"encuentros": huella, "personas": {p: frases[p] for p in sorted(frases)}})

    en_paralelo(pendientes, con_api(tarea, marcas, cerrojo))
    marcar("resumenes", marcas)

    resumenes = []
    for pid in sala.ids:
        coincidencias = coincidencias_de(sala, vistos, pid)
        resumenes.append(Resumen(
            persona=pid, nombre=sala.nombre(pid), frase=frases.get(pid), coincidiste=coincidencias,
            te_falto=[r for r in recomendaciones if r.para == pid],
            personas_conocidas=sum(c.ya_os_conociais for c in coincidencias),
            personas_nuevas=sum(not c.ya_os_conociais for c in coincidencias),
        ).model_dump())
    guardar("resumenes.json", resumenes)
    print(f"  resumenes.json: {len(resumenes)} personas, {len(frases)} con frase")


# --- 4. Informe del organizador ---

def paso_informe(sala: Sala, encuentros, vistos: reglas.Vistos, cuenta: Cuenta) -> None:
    recomendaciones = [Recomendacion.model_validate(r) for r in leer("recomendaciones.json", [])]
    cifras = reglas.cifras_informe(sala, encuentros, vistos, recomendaciones)
    entrada = prompts.usuario_informe(cifras)
    permitidos = set(re.findall(r"\d+", entrada))
    nombres = {sala.nombre(p) for p in sala.ids}

    def comprobar(t: TextoInforme) -> list[str]:
        fallos = []
        if not 1 <= len(t.lineas) <= 10:
            fallos.append(f"hay {len(t.lineas)} líneas; tienen que ser entre 1 y 10")
        for i, linea in enumerate(t.lineas, start=1):
            fallos += reglas.errores_texto(f"línea {i}", linea)
            for numero in re.findall(r"\d+", linea):
                if numero not in permitidos:
                    fallos.append(f"línea {i}: la cifra {numero} no está entre las que se dieron")
            if any(n in linea for n in nombres):
                fallos.append(f"línea {i}: nombra a una persona")
            if re.search(r"\bhabl", linea, re.IGNORECASE):
                fallos.append(f"línea {i}: dice «hablar»; solo se sabe quién coincidió con quién")
        return fallos

    print("Informe del organizador.")
    marcas, cerrojo = [], threading.Lock()
    lineas: list[list[str] | None] = [None]

    def tarea(_: str) -> None:
        texto, errores = pedir(cuenta, "informe", "organizador", prompts.SISTEMA_INFORME, entrada,
                               TextoInforme, comprobar, esfuerzo="medium")
        if texto is None:
            marcas.append({"persona": "organizador", "errores": errores})
        else:
            lineas[0] = texto.lineas

    con_api(tarea, marcas, cerrojo)("organizador")
    marcar("informe", marcas)
    guardar("informe.json", Informe(cifras=cifras, lineas=lineas[0]).model_dump())
    print("  informe.json" + ("" if lineas[0] else " (solo cifras; el texto quedó marcado)"))


# --- La llamada en directo de la demo ---

def demo(sala: Sala, vistos: reglas.Vistos, pid: str) -> None:
    if pid not in sala.filas:
        raise SystemExit(f"{pid} no está en la sala.")
    print(f"\nEn directo: a quién le faltó conocer a {sala.nombre(pid)} ({sala.rol(pid)}).")
    posibles = reglas.elegibles(sala, vistos, pid)
    print(f"El código deja {len(posibles)} candidatos de {len(sala.ids) - 1}: fuera quien ya conoce, "
          f"quien ya vio y lo que pide la discreción.\n")
    estado = {"modo": ""}

    def pintar(modo: str, trozo: str) -> None:
        if modo != estado["modo"]:
            print(f"\n\n--- Claude {modo} ---\n" if estado["modo"] else f"--- Claude {modo} ---\n", flush=True)
            estado["modo"] = modo
        print(trozo, end="", flush=True)

    cuenta = Cuenta()
    inicio = time.time()
    candidatos, errores = pedir_candidatos(
        sala, vistos, cuenta, prompts.sistema_recomendar(sala), pid, paso="demo", en_directo=pintar)
    print("\n")
    if candidatos is None:
        raise SystemExit("La respuesta no pasó la validación y no se enseña:\n" + "\n".join(errores))
    visibles = [c for c in candidatos if c.fuerza != "baja"][:reglas.POR_PERSONA]
    for puesto, c in enumerate(visibles, start=1):
        comunes = reglas.en_comun(sala, pid, c.persona)
        print(f"{puesto}. {sala.nombre(c.persona)} · {sala.rol(c.persona)}")
        print(f"   Tiene lo que buscas: {c.tiene_lo_que_buscas}")
        print(f"   Le aportas: {c.le_aportas}")
        print(f"   Te contestaría: {c.te_contestaria}")
        if comunes:
            print(f"   En común: {', '.join(sala.nombre(x) for x in comunes)}")
        print(f"   Cómo empezar: {c.como_empezar}\n")
    uso = cuenta.resumen()
    paso = uso["pasos"]["demo"]
    print(f"Validado contra el esquema y las reglas. {time.time() - inicio:.0f} s, "
          f"{uso['total_dolares']:.3f} $ ({paso['cache_lectura']} tokens leídos de caché, "
          f"{paso['cache_escritura']} escritos, {paso['salida']} de salida).")
    guardar(f"demo_{pid}.json", [c.model_dump() for c in candidatos])


# --- Repaso sin llamadas ---

def comprobar(sala: Sala, vistos: reglas.Vistos) -> None:
    recomendaciones = [Recomendacion.model_validate(r) for r in leer("recomendaciones.json", [])]
    resumenes = [Resumen.model_validate(r) for r in leer("resumenes.json", [])]
    perfiles = [Perfil.model_validate(p) for p in leer("perfiles.json", [])]
    total = len(sala.ids)
    print(f"Perfiles: {len(perfiles)} de {total}.")
    print(f"Resúmenes: {len(resumenes)} de {total}, {sum(1 for r in resumenes if r.frase)} con frase.")
    por_persona = Counter(r.para for r in recomendaciones)
    print(f"Recomendaciones: {len(recomendaciones)} para {len(por_persona)} personas; "
          f"{sum(1 for p in sala.ids if por_persona.get(p, 0) >= 4)} con 4 o más; "
          f"sin ninguna: {[p for p in sala.ids if p not in por_persona] or 'nadie'}.")
    veces = Counter(r.persona for r in recomendaciones)
    print(f"Tope {reglas.TOPE}: la persona más recomendada sale {max(veces.values(), default=0)} veces.")
    fallos = reglas.incumplimientos(sala, vistos, recomendaciones)
    print("Reglas (ya se conocen, ya coincidieron, discreción, tope): " + ("todo en orden." if not fallos else ""))
    for f in fallos:
        print(f"  ROTA: {f}")
    discretos = [p for p in sala.ids if sala.discreto(p)]
    companeros = [(p, q) for p in discretos for q in sala.ids if q != p and sala.actuales(p) & sala.actuales(q)]
    pares = {(r.para, r.persona) for r in recomendaciones}
    print(f"Discreción: {len(discretos)} personas buscan cambio; parejas de la misma empresa actual: "
          f"{sorted({tuple(sorted(c)) for c in companeros})}; "
          f"recomendadas entre sí: {[c for c in companeros if c in pares or c[::-1] in pares] or 'ninguna'}.")
    marcas = {paso: m for paso, m in leer("marcas.json", {}).items() if m}
    print(f"Marcas sin resolver: {marcas or 'ninguna'}.")
    ignacio = [r for r in recomendaciones if r.para == "R066"]
    if ignacio:
        print("\nIgnacio (R066): " + ", ".join(f"{r.puesto}. {sala.nombre(r.persona)}" for r in ignacio))


def coste() -> None:
    if not REGISTRO.exists():
        print("Todavía no hay llamadas apuntadas.")
        return
    pasadas: dict[str, dict[str, dict]] = {}
    for linea in REGISTRO.read_text(encoding="utf-8").splitlines():
        d = json.loads(linea)
        paso = pasadas.setdefault(d["pasada"], {}).setdefault(d["paso"], Counter())
        for clave in ("entrada", "salida", "cache_escritura", "cache_lectura"):
            paso[clave] += d[clave]
        paso["llamadas"] += 1
    total = 0.0
    for pasada, pasos in pasadas.items():
        suma = sum(coste_de(u) for u in pasos.values())
        total += suma
        detalle = ", ".join(f"{p} {coste_de(u):.2f} $ ({u['llamadas']} llamadas)" for p, u in pasos.items())
        print(f"{pasada}: {suma:.2f} $  [{detalle}]")
    print(f"Total apuntado: {total:.2f} $")


def main() -> None:
    for flujo in (sys.stdout, sys.stderr):
        flujo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m app.motor", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("orden", choices=["todo", "perfiles", "recomendaciones", "resumenes", "informe",
                                     "demo", "comprobar", "coste"])
    p.add_argument("persona", nargs="?", default="R066", help="para «demo»")
    p.add_argument("--encuentros", help="ruta de encuentros.json")
    p.add_argument("--ciudad", default="Madrid")
    p.add_argument("--rehacer", action="store_true", help="no reutiliza lo ya calculado")
    a = p.parse_args()

    if a.orden == "coste":
        return coste()
    sala = cargar(a.ciudad)
    encuentros, vistos, huella = cargar_encuentros(sala, a.encuentros)
    if a.orden == "comprobar":
        return comprobar(sala, vistos)
    try:
        if a.orden == "demo":
            return demo(sala, vistos, a.persona)
        cuenta = Cuenta()
        inicio = time.time()
        if a.orden in ("todo", "perfiles"):
            paso_perfiles(sala, cuenta, a.rehacer)
        if a.orden in ("todo", "recomendaciones"):
            paso_recomendaciones(sala, vistos, huella, cuenta, a.rehacer)
        if a.orden in ("todo", "resumenes"):
            paso_resumenes(sala, vistos, huella, cuenta, a.rehacer)
        if a.orden in ("todo", "informe"):
            paso_informe(sala, encuentros, vistos, cuenta)
        uso = cuenta.resumen()
        uso["segundos"] = round(time.time() - inicio)
        guardar("coste.json", uso)
        print(f"\nCoste de esta pasada: {uso['total_dolares']:.2f} $ en {uso['segundos']} s "
              + str({paso: f"{d['dolares']:.2f} $" for paso, d in uso["pasos"].items()}))
    except SinCredenciales as e:
        raise SystemExit(f"\n{e}")


if __name__ == "__main__":
    main()

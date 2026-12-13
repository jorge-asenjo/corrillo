"""El número en directo: de las conversaciones que valían la pena, cuántas han pasado ya.

valor.json trae las parejas que valían la pena (las que no se conocían y donde uno busca lo que el otro
tiene). Aquí se cruzan con los encuentros que lleva el detector en este momento (Noche.encuentros() en
servidor.py), así que la cifra sube mientras pasa la noche, con la noche simulada igual que con la cámara.
Al terminar la noche simulada da lo mismo que valor.json: 22 de 65.

Funciones puras: no leen archivos ni tocan el servidor. Las usa /api/vivo y las prueba probar_vivo.py.
"""


def clave(a: str, b: str) -> frozenset:
    """Una pareja sin orden: (a, b) y (b, a) son la misma."""
    return frozenset((a, b))


def vistas(encuentros: list[dict]) -> set[frozenset]:
    """Las parejas que ya han coincidido en un corrillo, según los encuentros del detector."""
    return {clave(e["a"], e["b"]) for e in encuentros}


def pasadas(pares: list[dict], encuentros: list[dict]) -> list[bool]:
    """Por cada pareja que valía la pena, en el orden de valor.json, si ya ha pasado."""
    ya = vistas(encuentros)
    return [clave(p["a"], p["b"]) in ya for p in pares]


def con_paso(pares: list[dict], paso: list[bool]) -> list[dict]:
    """Copia de las parejas con el «paso» de ahora en vez del de final de la noche (para red_anonima)."""
    return [{**p, "paso": s} for p, s in zip(pares, paso)]


def lineas_encendidas(red: dict) -> list[list[int]]:
    """De la red anónima (red_anonima en servidor.py), las líneas que ya han pasado, en su orden y
    solo con sus dos números: ni ids ni nombres."""
    return [[a, b] for a, b, paso, *_ in red.get("lineas", []) if paso]


def resumen(paso: list[bool]) -> dict:
    """Cuántas valían la pena, cuántas han pasado ya y el porcentaje (redondeado como valor.json)."""
    valian, pasaron = len(paso), sum(paso)
    return {"valian": valian, "pasaron": pasaron, "pct": round(100 * pasaron / valian) if valian else 0}


def minuto(t: float | None, t0: float | None) -> float | None:
    """Minutos de noche desde que empezó (19:00 en la simulada)."""
    return round((t - t0) / 60, 1) if t is not None and t0 is not None else None

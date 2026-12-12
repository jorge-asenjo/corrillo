"""Lo que el simulador y las cifras necesitan del kit: las personas de una ciudad y quién conoce a quién."""
import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / "kit" / "csv"


@dataclass
class PersonaKit:
    id: str
    nombre: str
    rol: str
    p15: int                                   # comodidad haciendo networking, 1 a 5
    objetivo: set[str] = field(default_factory=set)    # P26, ids de empresa
    historial: set[str] = field(default_factory=set)   # empresas donde está o estuvo


@dataclass
class Kit:
    personas: dict[str, PersonaKit]
    cercania: dict[frozenset, str]             # pareja -> "Media" o "Débil" (solo entre personas de la sala)

    def se_conocen(self, a: str, b: str) -> bool:
        return frozenset((a, b)) in self.cercania

    def conocidos(self, a: str) -> set[str]:
        return {next(iter(p - {a})) for p in self.cercania if a in p}

    def parejas_empresa_objetivo(self) -> set[frozenset]:
        """Parejas donde uno está o estuvo en una empresa de la P26 del otro."""
        out = set()
        for x in self.personas.values():
            for y in self.personas.values():
                if x.id != y.id and x.objetivo & y.historial:
                    out.add(frozenset((x.id, y.id)))
        return out


def _leer(nombre: str) -> list[dict]:
    with open(KIT / nombre, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def cargar(ciudad: str = "Madrid") -> Kit:
    personas = {}
    for r in _leer("respuestas.csv"):
        if r["ciudad"] != ciudad:
            continue
        personas[r["id"]] = PersonaKit(
            id=r["id"], nombre=r["nombre_ficticio"], rol=r["rol_actual"],
            p15=int(r["p15_comodidad_networking"] or 3),
            objetivo=set(re.findall(r"E\d{3}", r["p26_empresas_objetivo"] or "")),
        )
    for h in _leer("historial_laboral.csv"):
        if h["persona_id"] in personas and h["empresa_id"]:
            personas[h["persona_id"]].historial.add(h["empresa_id"])
    cercania = {}
    for r in _leer("relaciones.csv"):
        a, b = r["persona_a"], r["persona_b"]
        if a in personas and b in personas:
            cercania[frozenset((a, b))] = r["cercania"]
    return Kit(personas, cercania)


if __name__ == "__main__":
    k = cargar()
    p26 = k.parejas_empresa_objetivo()
    nuevas = [p for p in p26 if p not in k.cercania]
    print(f"{len(k.personas)} personas, {len(k.cercania)} parejas que se conocen.")
    print(f"Parejas con empresa objetivo: {len(nuevas)} sin conocerse y {len(p26) - len(nuevas)} que ya se conocen.")

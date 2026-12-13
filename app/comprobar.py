"""Run every offline check of the repo with one command: ``python -m app.comprobar``.

It runs the same checks as the CI (.github/workflows/pruebas.yml), each one as a
subprocess with ``sys.executable``. No API keys and no network: everything reads
what is recorded in the ``salida/`` folders. Nothing in the repo is rewritten;
generated files go to a temporary folder.

Options:
  --rapido  skip ``python -m app.aviso comprobar`` (it takes a couple of minutes).

Exit code: 0 if every check passes, 1 otherwise.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SALIDA = ROOT / "app" / "simulador" / "salida"


def run(args: list[str], env: dict | None = None) -> tuple[int, str]:
    """Run a Python module or script with this interpreter and return (code, output)."""
    full_env = os.environ.copy()
    full_env["PYTHONIOENCODING"] = "utf-8"
    if env:
        full_env.update(env)
    proc = subprocess.run(
        [sys.executable, *args], cwd=ROOT, env=full_env,
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    return proc.returncode, proc.stdout + proc.stderr


def check_pytest() -> tuple[bool, str]:
    """python -m pytest -q: every test passes; report how many."""
    code, out = run(["-m", "pytest", "-q"])
    passed = re.search(r"(\d+) passed", out)
    failed = re.search(r"(\d+) failed", out)
    n = passed.group(1) if passed else "0"
    detail = f"pytest: {n} tests passed"
    if failed:
        detail += f", {failed.group(1)} failed"
    return code == 0, detail


def check_motor() -> tuple[bool, str]:
    """python -m app.motor comprobar: prints 'todo en orden' and no 'ROTA'."""
    code, out = run(["-m", "app.motor", "comprobar"])
    ok = code == 0 and "todo en orden" in out and "ROTA" not in out
    return ok, "engine rules (app.motor comprobar): 'todo en orden', no broken rule"


def check_night() -> tuple[bool, str]:
    """The stored night (posiciones.jsonl.gz) through the detector gives the stored encuentros.json."""
    with tempfile.TemporaryDirectory() as tmp:
        out_file = Path(tmp) / "encuentros.json"
        code, out = run([
            "app/simulador/detector.py", str(SALIDA / "posiciones.jsonl.gz"),
            "--anclajes", str(SALIDA / "anclajes.jsonl"), "-o", str(out_file),
        ])
        if code != 0 or not out_file.exists():
            return False, "stored night -> detector: detector failed"
        new = json.loads(out_file.read_text(encoding="utf-8"))
        saved = json.loads((SALIDA / "encuentros.json").read_text(encoding="utf-8"))
        n = len(new) if isinstance(new, list) else len(new.get("encuentros", new))
        same = new == saved
    return same, (f"stored night (posiciones.jsonl.gz) -> detector: {n} items, "
                  f"{'identical to' if same else 'DIFFERENT from'} encuentros.json")


def check_aviso() -> tuple[bool, str]:
    """python -m app.aviso comprobar: ' 0 sin grabar' and no 'OJO'."""
    code, out = run(["-m", "app.aviso", "comprobar"])
    ok = code == 0 and " 0 sin grabar" in out and "OJO" not in out
    return ok, "alerts (app.aviso comprobar): every alert of the night has its recorded decision, 0 unrecorded"


def main() -> int:
    rapido = "--rapido" in sys.argv[1:]
    checks = [check_pytest, check_motor, check_night]
    if not rapido:
        checks.append(check_aviso)
    results = []
    for fn in checks:
        start = time.perf_counter()
        try:
            ok, detail = fn()
        except Exception as exc:  # a crash in a check is a FAIL, not a traceback
            ok, detail = False, f"{fn.__name__}: {exc!r}"
        results.append((ok, detail, time.perf_counter() - start))

    print("\nSummary")
    for ok, detail, secs in results:
        print(f"{'PASS' if ok else 'FAIL'}  {detail}  ({secs:.1f} s)")
    if rapido:
        print("SKIP  alerts (app.aviso comprobar): skipped with --rapido")
    print("SKIP  night regeneration (simulador.py): not run, it rewrites app/simulador/salida; "
          "the CI runs it on Windows")
    all_ok = all(ok for ok, _, _ in results)
    print("All checks passed." if all_ok else "Some checks FAILED.")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())

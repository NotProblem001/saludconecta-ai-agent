"""
Completa la versión de código en los JSON de evidence/ que no se regeneraron con `version_codigo()`.

- `codigo_commit`: el `commit` que el archivo ya registraba (o null); `codigo_sucio`: null, «no registrado al generarse».
- `nota_version`: las corridas reales (real_*, adversos.json, real_fuga_cot.json, traza_planificador_*) anteriores a
  INVARIANTES quedan como «corrida con código anterior a <INVARIANTES> (invariantes 8 y 9)»; cualquier otro JSON no
  regenerado, como «generado con código anterior al código final (commit <x>)».
Idempotente: no toca los archivos que ya traen `codigo_commit` y nunca borra nada.

Uso:
    python scripts/marcar_version_evidencia.py
"""

import argparse
import json
import subprocess
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
INVARIANTES = "d307e82"


def anterior_a(commit, referencia: str = INVARIANTES) -> bool:
    """True si `commit` es ancestro estricto de `referencia` (o no se conoce)."""
    if not commit:
        return True
    hash_de = lambda c: subprocess.run(["git", "rev-parse", c], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    ancestro = subprocess.run(["git", "merge-base", "--is-ancestor", commit, referencia], cwd=RAIZ, capture_output=True)
    return ancestro.returncode == 0 and hash_de(commit) != hash_de(referencia)


def marcar(datos: dict, nombre: str) -> dict:
    if not isinstance(datos, dict) or "codigo_commit" in datos:
        return datos
    commit = datos.get("commit")
    real = nombre.startswith(("real_", "adversos", "traza_planificador_"))
    if real and anterior_a(commit):
        nota = f"corrida con código anterior a {INVARIANTES} (invariantes 8 y 9)"
    else:
        nota = f"generado con código anterior al código final (commit {commit or 'no registrado'})"
    return {**datos, "codigo_commit": commit, "codigo_sucio": None,
            "codigo_sucio_nota": "no registrado al generarse", "nota_version": nota}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.split("\n")[1]).parse_args()
    marcados = []
    for ruta in sorted((RAIZ / "evidence").rglob("*.json")):
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        nuevo = marcar(datos, ruta.name)
        if nuevo is not datos:
            ruta.write_text(json.dumps(nuevo, ensure_ascii=False, indent=2), encoding="utf-8")
            marcados.append(f"{ruta.relative_to(RAIZ).as_posix()}: {nuevo['nota_version']}")
    print("\n".join(marcados) or "Nada que marcar")


if __name__ == "__main__":
    main()

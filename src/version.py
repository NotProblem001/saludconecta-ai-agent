"""
Versión del código con la que se genera cada archivo de evidencia.

`codigo_sucio` es True si hay cambios sin commit fuera de evidence/, docs/ y logs/: regenerar varios archivos de
evidencia seguidos no marca como sucios a los siguientes, pero un cambio de código sí.
"""

import subprocess
from pathlib import Path
from typing import Dict, Optional, Union

RAIZ = Path(__file__).resolve().parent.parent
SIN_EFECTO_EN_EL_CODIGO = ("evidence/", "docs/", "logs/")


def version_codigo(raiz: Optional[Path] = None) -> Dict[str, Union[str, bool, None]]:
    raiz = raiz or RAIZ
    git = lambda *args: subprocess.run(["git", *args], capture_output=True, text=True, cwd=raiz)
    commit = git("rev-parse", "--short", "HEAD")
    estado = git("status", "--porcelain")
    if commit.returncode or estado.returncode:
        return {"codigo_commit": None, "codigo_sucio": None}
    rutas = [linea[3:].strip().strip('"') for linea in estado.stdout.splitlines() if linea.strip()]
    sucio = any(not r.startswith(SIN_EFECTO_EN_EL_CODIGO) for r in rutas)
    return {"codigo_commit": commit.stdout.strip(), "codigo_sucio": sucio}

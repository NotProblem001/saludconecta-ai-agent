"""
Verifica que el README sea ejecutable sin red ni LLM: extrae de los bloques de código y del código en línea las rutas de
archivo y los comandos `python scripts/X.py`, comprueba que cada ruta exista y que cada script responda a `--help` sin
errores. Un script sin argparse no se ejecuta (se reporta «sin --help») para no disparar su trabajo real.

`--help` corre con HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1 y OPENAI_API_KEY vacía (python-dotenv no la sobrescribe),
así que ningún script puede llegar a la red ni al proveedor del LLM.

Uso:
    python scripts/verificar_readme.py [--readme README.md]
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
_BLOQUE = re.compile(r"```[^\n]*\n(.*?)```", re.DOTALL)
_EN_LINEA = re.compile(r"`([^`\n]+)`")
_SCRIPT = re.compile(r"\bpython3?\s+(scripts/[\w./-]+\.py)")
_RUTA = re.compile(r"^(?:\./)?[\w.-]+(?:/[\w.-]+)*\.(?:py|md|json|jsonl|txt|csv|mmd|example|toml|cfg|ini)$|^[\w.-]+(?:/[\w.-]+)+/$")


def extraer(texto: str):
    """(scripts, rutas) mencionados en bloques de código y en código en línea."""
    fragmentos = _BLOQUE.findall(texto) + _EN_LINEA.findall(_BLOQUE.sub("", texto))
    scripts, rutas = [], []
    for fragmento in fragmentos:
        scripts += _SCRIPT.findall(fragmento)
        for token in re.split(r"[\s,;()]+", fragmento):
            token = token.strip("'\"")
            if "://" in token or any(c in token for c in "*{}<>$") or not _RUTA.match(token):
                continue
            rutas.append(token)
    return sorted(set(scripts)), sorted(set(rutas) - set(scripts))


def existe(raiz: Path, ruta: str) -> bool:
    """Ruta relativa a la raíz; un nombre sin carpeta (árbol de estructura del README) basta con que exista en el repo."""
    if "/" in ruta.rstrip("/"):
        return (raiz / ruta).exists()
    return (raiz / ruta).exists() or any(p for p in raiz.rglob(ruta) if not {"venv", ".venv", ".git"} & set(p.parts))


def verificar(readme: Path, raiz: Path = RAIZ, ejecutar: bool = True):
    scripts, rutas = extraer(readme.read_text(encoding="utf-8"))
    entorno = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "OPENAI_API_KEY": "",
               "PYTHONIOENCODING": "utf-8"}
    filas = []
    for ruta in rutas:
        filas.append(("ruta", ruta, "ok" if existe(raiz, ruta) else "NO EXISTE"))
    for script in scripts:
        archivo = raiz / script
        if not archivo.exists():
            filas.append(("script", script, "NO EXISTE"))
        elif "argparse" not in archivo.read_text(encoding="utf-8"):
            filas.append(("script", script, "sin --help (no se ejecuta)"))
        elif ejecutar:
            r = subprocess.run([sys.executable, str(archivo), "--help"], cwd=raiz, env=entorno, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=120)
            filas.append(("script", script, "ok" if r.returncode == 0 and "usage" in r.stdout.lower()
                          else f"--help falló (código {r.returncode})"))
        else:
            filas.append(("script", script, "ok (sin ejecutar)"))
    return filas


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--readme", default=str(RAIZ / "README.md"))
    args = parser.parse_args()
    filas = verificar(Path(args.readme))
    for tipo, nombre, estado in filas:
        print(f"{'OK   ' if estado.startswith('ok') else 'FALLA'} {tipo:6} {nombre} {'' if estado == 'ok' else estado}")
    fallas = [f for f in filas if not f[2].startswith("ok")]
    print(f"\n{len(filas) - len(fallas)}/{len(filas)} sin fallas")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())

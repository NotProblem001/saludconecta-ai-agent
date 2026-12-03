"""
Busca PII de los pacientes simulados (RUT, nombre, teléfono), correos y patrones de API keys en archivos.
Sale con código 1 si encuentra algo; imprime solo la ruta, la línea y el tipo, nunca el valor.

Uso:
    python scripts/barrido_pii.py evidence logs docs
"""

import argparse
import csv
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

if __name__ == "__main__":  # --help responde antes de importar src: no lee .env ni carga modelos
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows (cp1252) no imprime algunos símbolos
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rutas", nargs="*", help="archivos o carpetas (por defecto evidence y logs)")
    parser.parse_args()

CLAVES = {
    "openai": re.compile(r"\bsk-(?:proj-|or-v1-)?[A-Za-z0-9_-]{20,}"),
    "google": re.compile(r"\b(?:AIza[0-9A-Za-z_-]{30,}|AQ\.[A-Za-z0-9_-]{30,})"),
    "github": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"),
    "groq": re.compile(r"\bgsk_[A-Za-z0-9]{30,}"),
}
CORREO = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}\b")
EXTENSIONES = {".json", ".jsonl", ".txt", ".md", ".csv", ".py", ".mmd", ".html"}


def patrones_pii():
    with open(RAIZ / "data" / "pacientes_simulados.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    patrones = {}
    for fila in filas:
        rut_digitos = re.sub(r"\D", "", fila["rut"][:-1])
        patrones[f"rut {fila['paciente_id']}"] = re.compile(re.escape(fila["rut"]) + "|" + rut_digitos)
        patrones[f"nombre {fila['paciente_id']}"] = re.compile(re.escape(fila["nombre"]), re.IGNORECASE)
        patrones[f"telefono {fila['paciente_id']}"] = re.compile(fila["telefono"][-8:])
    return patrones


def barrer(rutas):
    patrones = {**patrones_pii(), **{f"api_key {k}": v for k, v in CLAVES.items()}, "correo": CORREO}
    hallazgos = []
    for ruta in rutas:
        archivos = [ruta] if ruta.is_file() else [p for p in ruta.rglob("*") if p.suffix in EXTENSIONES]
        for archivo in archivos:
            try:
                lineas = archivo.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, OSError):
                continue
            for n, linea in enumerate(lineas, 1):
                for tipo, patron in patrones.items():
                    if patron.search(linea):
                        hallazgos.append((archivo, n, tipo))
    return hallazgos


def main() -> int:
    rutas = [Path(p) for p in sys.argv[1:]] or [RAIZ / "evidence", RAIZ / "logs"]
    hallazgos = barrer([r for r in rutas if r.exists()])
    for archivo, n, tipo in hallazgos:
        print(f"{archivo}:{n}: {tipo}")
    print(f"{len(hallazgos)} coincidencias en {', '.join(str(r) for r in rutas)}")
    return 1 if hallazgos else 0


if __name__ == "__main__":
    sys.exit(main())

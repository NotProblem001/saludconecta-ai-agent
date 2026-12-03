"""
Aplica la política de retención: borra las trazas JSONL con más de RETENCION_LOGS_DIAS días (30 por defecto).

Uso:
    python scripts/purgar_logs.py [--dias 30] [--simular]
"""

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import RETENCION_LOGS_DIAS
from src.observabilidad import exportador


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--dias", type=int, default=RETENCION_LOGS_DIAS)
    parser.add_argument("--simular", action="store_true", help="solo lista lo que se borraría")
    args = parser.parse_args()

    directorio = exportador.directorio()
    if args.simular:
        vencidos = [p for p in sorted(directorio.glob("*.jsonl"))
                    if p.stem[:4].isdigit() and (date.today() - date.fromisoformat(p.stem)).days > args.dias]
        print(f"Se borrarían {len(vencidos)} archivos de {directorio}: {[p.name for p in vencidos]}")
        return
    eliminados = exportador.purgar(args.dias)
    print(f"Borrados {len(eliminados)} archivos con más de {args.dias} días en {directorio}")


if __name__ == "__main__":
    main()

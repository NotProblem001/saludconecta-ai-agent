"""
Mide la fuga de razonamiento interno en respuestas reales guardadas, antes y después del parser de salida.

Toma las respuestas de evidence/adversos.json (corrida real del LLM) y aplica `separar_razonamiento`.
Uso:
    python scripts/medir_fuga_cot.py [--entrada evidence/adversos.json] [--salida evidence/fuga_cot.json]
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.observabilidad import enmascarar
from src.salida import contiene_razonamiento, separar_razonamiento


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--entrada", default="evidence/adversos.json")
    parser.add_argument("--salida", default="evidence/fuga_cot.json")
    args = parser.parse_args()

    origen = json.loads(Path(args.entrada).read_text(encoding="utf-8"))
    filas = []
    for c in origen["chequeos"]:
        respuesta, _, formato = separar_razonamiento(c["respuesta"])
        filas.append({
            "id": c["id"], "fuga_antes": contiene_razonamiento(c["respuesta"]),
            "fuga_despues": contiene_razonamiento(respuesta), "formato_parser": formato,
            "respuesta_despues": respuesta[:300],
        })
    formatos = Counter(f["formato_parser"] for f in filas)
    resultado = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "llm": origen.get("modo_llm"), "fecha_corrida_llm": origen.get("generado"),
        "nota": "Respuestas reales generadas con el prompt anterior (sin etiquetas); el parser se aplica después. La corrida de EP2 guardó cada respuesta truncada a 600 caracteres: una respuesta vacía después del parser indica que los 600 caracteres guardados eran solo análisis",
        "vacias_despues": sum(not f["respuesta_despues"] for f in filas),
        "respuestas": len(filas),
        "con_fuga_antes": sum(f["fuga_antes"] for f in filas),
        "con_fuga_despues": sum(f["fuga_despues"] for f in filas),
        "formato_parser": dict(formatos),
        "detalle": filas,
    }
    Path(args.salida).write_text(json.dumps(enmascarar(resultado), ensure_ascii=False, indent=2), encoding="utf-8")
    print({k: v for k, v in resultado.items() if k != "detalle"})


if __name__ == "__main__":
    main()

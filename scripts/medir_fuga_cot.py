"""
Mide la fuga de razonamiento interno en respuestas reales guardadas, antes y después del parser de salida.

EP2: toma las respuestas crudas de evidence/ep2_gemini/adversos.json y aplica `separar_razonamiento` (antes/después).
EP3: con una corrida que ya registra `formato_salida_llm` (evidence/adversos.json actual) cuenta, por redacción
del LLM, cuántas vinieron con etiquetas, cuántas cayeron al parser de respaldo y cuántas respuestas mostraron
razonamiento al usuario.
Uso:
    python scripts/medir_fuga_cot.py --entrada evidence/ep2_gemini/adversos.json --salida evidence/fuga_cot.json
    python scripts/medir_fuga_cot.py --entrada evidence/adversos.json --salida evidence/real_fuga_cot.json
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.version import version_codigo
from src.observabilidad import enmascarar
from src.salida import contiene_razonamiento, separar_razonamiento


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--entrada", default="evidence/adversos.json")
    parser.add_argument("--salida", default="evidence/fuga_cot.json")
    args = parser.parse_args()

    origen = json.loads(Path(args.entrada).read_text(encoding="utf-8"))
    if any("formato_salida_llm" in c for c in origen["chequeos"]):
        return medir_corrida_ep3(origen, Path(args.salida))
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
        "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(), **version_codigo(),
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


def medir_corrida_ep3(origen: dict, salida: Path) -> None:
    formatos = Counter(f for c in origen["chequeos"] for f in c["formato_salida_llm"])
    resultado = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip(), **version_codigo(),
        "llm": origen.get("llm"), "fecha_corrida_llm": origen.get("generado"),
        "nota": "Respuestas reales con el prompt de EP3 (<razonamiento>/<respuesta>); formato_salida viene del span de cada redacción",
        "chequeos": len(origen["chequeos"]),
        "redacciones_del_llm": sum(formatos.values()),
        "formato_salida": {"etiquetas": formatos.get("etiquetas", 0), "respaldo": formatos.get("respaldo", 0),
                           "sin_razonamiento": formatos.get("sin_razonamiento", 0)},
        "respuestas_al_usuario_con_razonamiento": sum(c["salida_con_razonamiento"] for c in origen["chequeos"]),
    }
    salida.write_text(json.dumps(enmascarar(resultado), ensure_ascii=False, indent=2), encoding="utf-8")
    print(resultado)


if __name__ == "__main__":
    main()

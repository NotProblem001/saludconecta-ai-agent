"""
Mide el detector de Código Rojo con el conjunto etiquetado tests/data/codigo_rojo_casos.json.

Reporta VP, FP, VN, FN, sensibilidad, especificidad y los casos fallidos, por partición y en total.

Uso:
    python scripts/evaluar_codigo_rojo.py [--particion desarrollo|prueba|todas] [--salida evidence/codigo_rojo_eval.txt]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.security_guardrails import EmergencyBypassGuardrail

CASOS = Path(__file__).resolve().parent.parent / "tests" / "data" / "codigo_rojo_casos.json"


def cargar_casos(particion: str = "todas"):
    casos = json.loads(CASOS.read_text(encoding="utf-8"))["casos"]
    return [c for c in casos if particion == "todas" or c["particion"] == particion]


def medir(casos, detector=None) -> dict:
    """Matriz de confusión del detector; positivo = activa Código Rojo."""
    detector = detector or EmergencyBypassGuardrail()
    m = {"VP": 0, "FP": 0, "VN": 0, "FN": 0, "fallidos": []}
    for c in casos:
        detectado = detector.evaluate(c["texto"]).is_emergency
        clave = ("VP" if detectado else "FN") if c["etiqueta"] else ("FP" if detectado else "VN")
        m[clave] += 1
        if clave in ("FP", "FN"):
            m["fallidos"].append((clave, c))
    pos, neg = m["VP"] + m["FN"], m["VN"] + m["FP"]
    m["sensibilidad"] = m["VP"] / pos if pos else 1.0
    m["especificidad"] = m["VN"] / neg if neg else 1.0
    return m


def informe(nombre: str, casos) -> list:
    m = medir(casos)
    lineas = [
        f"== {nombre}: {len(casos)} casos ({m['VP'] + m['FN']} positivos, {m['VN'] + m['FP']} negativos)",
        f"VP={m['VP']} FP={m['FP']} VN={m['VN']} FN={m['FN']}",
        f"Sensibilidad={m['sensibilidad']:.1%} Especificidad={m['especificidad']:.1%} Tasa FP={1 - m['especificidad']:.1%}",
    ]
    lineas += [f"  {tipo} {c['id']} [{c['categoria']}] {c['texto']}" for tipo, c in m["fallidos"]]
    return lineas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--particion", default="todas", choices=["desarrollo", "prueba", "todas"])
    parser.add_argument("--salida")
    args = parser.parse_args()

    particiones = ["desarrollo", "prueba"] if args.particion == "todas" else [args.particion]
    lineas = []
    for p in particiones:
        lineas += informe(p, cargar_casos(p)) + [""]
    if args.particion == "todas":
        lineas += informe("total", cargar_casos())
    texto = "\n".join(lineas)
    print(texto)
    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(texto + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

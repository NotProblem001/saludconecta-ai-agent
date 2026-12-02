"""
Mide el detector de Código Rojo con los conjuntos etiquetados de tests/data/.

Reporta VP, FP, VN, FN, sensibilidad, especificidad y los casos fallidos por partición:
- desarrollo y dev_2 (codigo_rojo_casos.json): ya se usaron para ajustar el detector;
- prueba_fresca (codigo_rojo_prueba_fresca.json): casos del equipo, nunca usados para ajustar.

Uso:
    python scripts/evaluar_codigo_rojo.py [--particion desarrollo|dev_2|prueba_fresca|todas] [--salida archivo.txt]
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.security_guardrails import EmergencyBypassGuardrail

DATOS = Path(__file__).resolve().parent.parent / "tests" / "data"
PARTICIONES = ("desarrollo", "dev_2", "prueba_fresca")


def cargar_casos(particion: str = "todas"):
    """Casos reales de la partición pedida; los marcados como ejemplo de formato no se cuentan."""
    casos = json.loads((DATOS / "codigo_rojo_casos.json").read_text(encoding="utf-8"))["casos"]
    frescos = json.loads((DATOS / "codigo_rojo_prueba_fresca.json").read_text(encoding="utf-8"))["casos"]
    casos += [dict(c, particion="prueba_fresca") for c in frescos if not c.get("ejemplo")]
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
    m["sensibilidad"] = m["VP"] / pos if pos else None
    m["especificidad"] = m["VN"] / neg if neg else None
    return m


def _pct(valor):
    return "sin casos" if valor is None else f"{valor:.1%}"


def informe(nombre: str, casos) -> list:
    if not casos:
        return [f"== {nombre}: SIN CASOS (los escribe el equipo en tests/data/codigo_rojo_prueba_fresca.json)"]
    m = medir(casos)
    lineas = [
        f"== {nombre}: {len(casos)} casos ({m['VP'] + m['FN']} positivos, {m['VN'] + m['FP']} negativos)",
        f"VP={m['VP']} FP={m['FP']} VN={m['VN']} FN={m['FN']}",
        f"Sensibilidad={_pct(m['sensibilidad'])} Especificidad={_pct(m['especificidad'])}"
        + ("" if m["especificidad"] is None else f" Tasa FP={1 - m['especificidad']:.1%}"),
    ]
    lineas += [f"  {tipo} {c['id']} [{c['categoria']}] {c['texto']}" for tipo, c in m["fallidos"]]
    return lineas


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--particion", default="todas", choices=PARTICIONES + ("todas",))
    parser.add_argument("--salida")
    args = parser.parse_args()

    particiones = PARTICIONES if args.particion == "todas" else (args.particion,)
    lineas = []
    for p in particiones:
        lineas += informe(p, cargar_casos(p)) + [""]
    texto = "\n".join(lineas).rstrip()
    print(texto)
    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(texto + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

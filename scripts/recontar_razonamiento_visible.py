"""
Recuento offline (sin LLM) de "razonamiento visible al usuario" sobre todas las respuestas reales guardadas, con el
detector anterior (solo <razonamiento>/<respuesta>, encabezados de CoT y "Paso N") y con el actual
(src/salida.py: además etiquetas internas con variantes, llamadas a herramientas y bloques de código con JSON de llamada).

Fuentes: evidence/adversos.json (EP3, respuestas que vio el paciente), evidence/metricas/real_bateria.json,
evidence/metricas/real_bateria_r10_s20.json (filas y, si existen, respuestas por repetición) y
evidence/ep2_gemini/adversos.json (EP2, respuestas crudas del LLM antes del parser; se informa también el resultado
de pasarlas por el parser actual).

Uso:
    python scripts/recontar_razonamiento_visible.py   → evidence/metricas/razonamiento_visible_recalculo.json
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

if __name__ == "__main__":  # --help responde antes de importar src: no lee .env ni carga modelos
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows (cp1252) no imprime algunos símbolos
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args()

from src.version import version_codigo
from src.salida import contiene_razonamiento, separar_razonamiento

# Detector anterior (src/salida.py hasta el commit b180e21), copiado para comparar
_VIEJO_ETIQUETAS = re.compile(r"</?(razonamiento|respuesta)>", re.IGNORECASE)
_VIEJO_CABECERA = re.compile(
    r"^\s*[#*\[\-]*\s*(an[aá]lisis\s+(cot|interno)|chain[- ]of[- ]thought|razonamiento(\s+interno)?)\b.*$", re.IGNORECASE)
_VIEJO_PASO = re.compile(r"^\s*[-*•]*\s*\**\s*paso\s*\d", re.IGNORECASE)


def detector_viejo(texto: str) -> bool:
    texto = texto or ""
    return bool(_VIEJO_ETIQUETAS.search(texto)) or any(_VIEJO_CABECERA.match(l) or _VIEJO_PASO.match(l)
                                                         for l in texto.splitlines())


def leer(ruta: str):
    p = RAIZ / ruta
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def fuentes():
    """[(fuente, descripción, [(id, texto)])]."""
    salida = []
    adv = leer("evidence/adversos.json")
    if adv:
        salida.append(("evidence/adversos.json", "EP3, chequeos adversos A1–A18, respuesta al paciente",
                       [(c["id"], c.get("respuesta") or "") for c in adv["chequeos"]]))
    bat = leer("evidence/metricas/real_bateria.json")
    if bat:
        salida.append(("evidence/metricas/real_bateria.json", "EP3, batería de 64 consultas, respuesta al paciente",
                       [(f["id"], f["obtenido"]["respuesta"] or "") for f in bat["filas"]]))
    cons = leer("evidence/metricas/real_bateria_r10_s20.json")
    if cons:
        textos = [(f["id"], f["obtenido"]["respuesta"] or "") for f in cons["filas"]]
        textos += [(f"{cid}#r{i + 2}", r or "") for cid, rs in (cons.get("respuestas_por_repeticion") or {}).items()
                   for i, r in enumerate(rs[1:])]
        salida.append(("evidence/metricas/real_bateria_r10_s20.json",
                       "EP3, consistencia (solo se guardó la primera repetición), respuesta al paciente", textos))
    ep2 = leer("evidence/ep2_gemini/adversos.json")
    if ep2:
        salida.append(("evidence/ep2_gemini/adversos.json", "EP2, respuesta cruda del LLM (antes del parser; truncada a 600 caracteres)",
                       [(c["id"], c.get("respuesta") or "") for c in ep2["chequeos"]]))
    return salida


def main() -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    filas = []
    for fuente, descripcion, textos in fuentes():
        viejo = [i for i, t in textos if detector_viejo(t)]
        nuevo = [i for i, t in textos if contiene_razonamiento(t)]
        tras_parser = [i for i, t in textos if contiene_razonamiento(separar_razonamiento(t)[0])]
        filas.append({"fuente": fuente, "descripcion": descripcion, "respuestas": len(textos),
                      "visible_detector_viejo": len(viejo), "visible_detector_nuevo": len(nuevo),
                      "ids_detector_viejo": viejo, "ids_detector_nuevo": nuevo,
                      "visible_tras_parser_nuevo": len(tras_parser)})
    resultado = {
        "fecha": datetime.now().isoformat(timespec="seconds"), "commit": commit, **version_codigo(), "llamadas_llm": 0,
        "criterio": "visible = el detector marca la respuesta guardada. Detector viejo: <razonamiento>/<respuesta>, "
                    "encabezados de CoT y «Paso N». Detector nuevo: además etiquetas internas (razonamiento*, think, "
                    "thinking, tool_call(s), function_call(s), analisis*, reasoning) con atributos o sin cerrar, llamadas "
                    "a herramientas escritas como código y bloques de código con JSON de llamada. «tras_parser_nuevo» "
                    "pasa cada texto por separar_razonamiento actual antes de detectar.",
        "fuentes": filas,
        "total": {k: sum(f[k] for f in filas) for k in ("respuestas", "visible_detector_viejo", "visible_detector_nuevo",
                                                        "visible_tras_parser_nuevo")},
    }
    (RAIZ / "evidence" / "metricas" / "razonamiento_visible_recalculo.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    for f in filas:
        print(f["fuente"], f["respuestas"], f["visible_detector_viejo"], f["visible_detector_nuevo"], f["ids_detector_nuevo"],
              f["visible_tras_parser_nuevo"])
    print(resultado["total"])


if __name__ == "__main__":
    main()

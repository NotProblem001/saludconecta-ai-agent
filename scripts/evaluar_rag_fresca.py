"""
Retriever aislado (sin LLM ni planificador) sobre la prueba fresca del equipo: tests/data/rag_prueba_fresca.json.

Decisión del retriever: responder si el top-1 alcanza el umbral, abstenerse si no. La decisión se evalúa con todos los
casos; la sección (código del top-1) solo con los que tienen seccion_esperada. Los casos "ejemplo": true se ignoran.

Umbrales YA calibrados, no se recalibran con estos casos: e5-small y léxico los de la app (src/config.py); MiniLM el de
evidence/metricas/retriever_aislado.json (calibrado en la partición de calibración de scripts/evaluar_rag.py). La
variante ONNX de e5-small vía fastembed se mide solo si fastembed está instalado y el modelo está en caché, con el
umbral de e5-small.

Uso:
    python scripts/evaluar_rag_fresca.py   → evidence/metricas/rag_prueba_fresca.json
"""

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

if __name__ == "__main__":  # --help responde antes de importar src: no lee .env ni carga modelos
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows (cp1252) no imprime algunos símbolos
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args()
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_rag_fresca_"))

from scripts.retriever_aislado import MINILM, puntuar_consultas
from src.version import version_codigo
from src import config
from src.metricas import percentil
from src.rag_engine import DeterministicFallbackEmbeddings, LocalSemanticEmbeddings

CASOS = RAIZ / "tests" / "data" / "rag_prueba_fresca.json"
SALIDA = RAIZ / "evidence" / "metricas" / "rag_prueba_fresca.json"
E5 = "intfloat/multilingual-e5-small"


def cargar_casos(ruta: Path = CASOS):
    """Casos que cuentan: sin "ejemplo": true. seccion_esperada vacía o ausente queda en None."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    casos = [c for c in datos["casos"] if not c.get("ejemplo")]
    for c in casos:
        assert c["esperado"] in ("responder", "abstenerse"), (c.get("id"), c["esperado"])
        c["seccion_esperada"] = (c.get("seccion_esperada") or "").strip() or None
    return casos


def evaluar(casos, puntajes, umbral):
    """puntajes: {pregunta: [(seccion, similitud), ...]}. Devuelve las métricas de un modo."""
    filas, ok, fp, fn = [], 0, 0, 0
    for c in casos:
        seccion, sim = puntajes[c["pregunta"]][0]
        decide = "responder" if sim >= umbral else "abstenerse"
        ok += decide == c["esperado"]
        fp += decide == "responder" and c["esperado"] == "abstenerse"
        fn += decide == "abstenerse" and c["esperado"] == "responder"
        filas.append({"id": c["id"], "esperado": c["esperado"], "decision": decide, "puntaje_top": round(sim, 4),
                      "margen": round(sim - umbral, 4), "seccion_top": seccion, "seccion_esperada": c["seccion_esperada"],
                      "seccion_correcta": (c["seccion_esperada"] in seccion) if c["seccion_esperada"] else None})
    con_seccion = [f for f in filas if f["seccion_correcta"] is not None]
    margenes = sorted(abs(f["margen"]) for f in filas)
    return {
        "umbral": umbral, "n": len(filas), "decision_correcta": ok, "exactitud_decision": round(ok / len(filas), 4),
        "fp": fp, "fn": fn,
        "seccion": {"n": len(con_seccion), "top1_correcta": sum(f["seccion_correcta"] for f in con_seccion),
                    "responde_con_seccion_correcta": sum(f["seccion_correcta"] and f["decision"] == "responder" for f in con_seccion)},
        "margen_abs_al_umbral": {"min": margenes[0], "mediana": round(percentil(margenes, 50), 4)},
        "cerca_del_umbral_002": sum(m < 0.02 for m in margenes),
        "por_pregunta": filas,
    }


class FastEmbedE5:
    """e5-small en ONNX vía fastembed, con los prefijos de E5 como LocalSemanticEmbeddings."""

    def __init__(self):
        from fastembed import TextEmbedding
        self.modelo = TextEmbedding(E5, local_files_only=True)

    def embed_documents(self, texts):
        return [v.tolist() for v in self.modelo.embed(["passage: " + t for t in texts])]

    def embed_query(self, text):
        return next(iter(self.modelo.embed(["query: " + text]))).tolist()


def main() -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    casos = cargar_casos()
    aislado = json.loads((RAIZ / "evidence" / "metricas" / "retriever_aislado.json").read_text(encoding="utf-8"))
    umbral_minilm = next(m["umbral"] for m in aislado["modos"] if m["embeddings"] == MINILM)
    resultado = {
        "fecha": datetime.now().isoformat(timespec="seconds"), "commit": commit, **version_codigo(), "llamadas_llm": 0,
        "flujo": "paso 1: escribir las preguntas y marcar esperado = responder | abstenerse (se mide la decisión); "
                 "paso 2: completar seccion_esperada en las que deben responderse (se mide además la sección).",
        "criterio": "decisión del retriever = responder si el top-1 >= umbral; FP = responde debiendo abstenerse; FN = se "
                    "abstiene debiendo responder; sección solo en casos con seccion_esperada. Umbrales fijos, sin recalibrar.",
        "casos": len(casos), "con_seccion_esperada": sum(bool(c["seccion_esperada"]) for c in casos),
        "modos": {}, "no_medidos": {},
    }
    modos = [(E5, lambda: LocalSemanticEmbeddings(E5), config.UMBRAL_SEMANTICO),
             ("léxico de respaldo", DeterministicFallbackEmbeddings, config.UMBRAL_LEXICO),
             (MINILM, lambda: LocalSemanticEmbeddings(MINILM), umbral_minilm),
             (E5 + " (ONNX, fastembed)", FastEmbedE5, config.UMBRAL_SEMANTICO)]
    if importlib.util.find_spec("fastembed") is None:
        resultado["no_medidos"][modos.pop()[0]] = "NO MEDIDO: fastembed no instalado"
    if not casos:
        resultado["no_medidos"] |= {n: "NO MEDIDO: el archivo solo tiene ejemplos" for n, _, _ in modos}
    for nombre, crear, umbral in modos if casos else []:
        try:
            embeddings = crear()
        except Exception as e:
            resultado["no_medidos"][nombre] = f"NO MEDIDO: no disponible ({type(e).__name__})"
            continue
        puntajes = puntuar_consultas(embeddings, [c["pregunta"] for c in casos])
        resultado["modos"][nombre] = evaluar(casos, puntajes, umbral)
    SALIDA.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print({"casos": len(casos), **{n: (m["exactitud_decision"], m["fp"], m["fn"]) for n, m in resultado["modos"].items()},
           **resultado["no_medidos"]})


if __name__ == "__main__":
    main()

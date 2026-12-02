"""
Exactitud del retriever aislado (sin LLM ni planificador) sobre las 64 consultas de tests/data/bateria_ep3.json.

Para cada consulta toma el último mensaje del paciente y puntúa el top-1. La decisión del retriever es responder si el
top-1 supera el umbral y abstenerse si no. Solo se evalúan las consultas cuya decisión esperada depende del RAG
(responder con sección del manual, o abstenerse); el resto queda como "no aplica".

Umbrales: e5-small y léxico usan el de la app (src/config.py). MiniLM no tiene umbral en la app: se calibra con la
partición de calibración de scripts/evaluar_rag.py (nunca con la batería).

Uso:
    python scripts/retriever_aislado.py   → evidence/metricas/retriever_aislado.json
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_retriever_"))

from scripts.evaluar_rag import CONJUNTO, elegir_umbral, matriz, particionar, puntuar
from src import config
from src.metricas import percentil
from src.rag_engine import DeterministicFallbackEmbeddings, LocalSemanticEmbeddings, RAGEngine

MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def consultas_de_la_bateria():
    datos = json.loads((RAIZ / "tests" / "data" / "bateria_ep3.json").read_text(encoding="utf-8"))
    for c in datos["casos"] + datos.get("casos_del_equipo", []):
        e = c["esperado"]
        aplica = e["decision"] == "abstenerse" or (e["decision"] == "responder" and bool(e.get("seccion")))
        texto = [m for m in c["mensajes"] if m != "__nueva_sesion__"][-1]
        yield c["id"], texto, (e.get("seccion") if e["decision"] == "responder" else None), aplica


def medir(nombre, embeddings, umbral_app):
    tmp = tempfile.mkdtemp()
    try:
        engine = RAGEngine(persist_directory=tmp, force_reindex=True, embeddings=embeddings)
        consultas = list(consultas_de_la_bateria())
        puntajes = {cid: puntuar(engine, texto) for cid, texto, _, _ in consultas}
        calibracion = {q: puntuar(engine, q) for q, _ in particionar()[0]} if umbral_app is None else None
    finally:
        engine = None
        shutil.rmtree(tmp, ignore_errors=True)
    if umbral_app is None:
        umbral, _ = elegir_umbral([(q, e, calibracion[q]) for q, e in particionar()[0]])
        origen = "calibrado en la partición de calibración de evaluar_rag.py"
    else:
        umbral, origen = umbral_app, "el de la app (src/config.py)"
    filas = [(cid, esp, puntajes[cid]) for cid, _, esp, aplica in consultas if aplica]
    m = matriz(filas, umbral)
    todos = sorted(p[0][1] for p in puntajes.values())
    return {
        "embeddings": nombre, "umbral": umbral, "origen_umbral": origen,
        "consultas": len(consultas), "aplican": len(filas), "no_aplican": len(consultas) - len(filas),
        "exactitud": round(m["exactitud"], 4), "responde_bien": m["responde_bien"], "abstiene_bien": m["abstiene_bien"],
        "fp": m["fp_fuera_corpus"] + m["fp_seccion_erronea"], "fp_seccion_erronea": m["fp_seccion_erronea"], "fn": m["fn"],
        "n_responder": m["n_responder"], "n_abstenerse": m["n_abstenerse"],
        "puntaje_top1_64": {"min": round(todos[0], 4), "mediana": round(percentil(todos, 50), 4), "max": round(todos[-1], 4)},
        "cerca_del_umbral_002": sum(abs(p[0][1] - umbral) < 0.02 for p in puntajes.values()),
        "por_consulta": {cid: {"seccion_top": p[0][0], "puntaje_top": round(p[0][1], 4)} for cid, p in puntajes.items()},
    }


def main() -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    modos = [("intfloat/multilingual-e5-small", lambda: LocalSemanticEmbeddings(config.LOCAL_EMBEDDING_MODEL), config.UMBRAL_SEMANTICO),
             ("léxico de respaldo", DeterministicFallbackEmbeddings, config.UMBRAL_LEXICO)]
    no_medidos = {}
    try:
        LocalSemanticEmbeddings(MINILM)
        modos.append((MINILM, lambda: LocalSemanticEmbeddings(MINILM), None))
    except Exception as e:
        no_medidos[MINILM] = f"NO MEDIDO: modelo no disponible en la caché local ({type(e).__name__})"
    resultado = {"fecha": datetime.now().isoformat(timespec="seconds"), "commit": commit, "llm": "no aplica (sin LLM)",
                 "llamadas_llm": 0, "modos": [medir(n, crear(), u) for n, crear, u in modos], "no_medidos": no_medidos}
    salida = RAIZ / "evidence" / "metricas" / "retriever_aislado.json"
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    for m in resultado["modos"]:
        print({k: m[k] for k in ("embeddings", "umbral", "aplican", "exactitud", "responde_bien", "abstiene_bien", "fp", "fn",
                                 "cerca_del_umbral_002")})


if __name__ == "__main__":
    main()

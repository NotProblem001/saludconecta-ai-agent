"""
Mide el costo de un backend de embeddings para el RAG: RAM en reposo, latencia por consulta (spans RETRIEVER)
y exactitud en la partición de prueba de evaluar_rag.py con el umbral calibrado en su partición de calibración.

Backends:
  st         sentence-transformers (PyTorch), el modo por defecto del proyecto
  fastembed  ONNX Runtime sin PyTorch (pip install fastembed, opcional)

Uso:
    python scripts/comparar_embeddings.py --backend st --modelo intfloat/multilingual-e5-small
    python scripts/comparar_embeddings.py --backend fastembed --modelo intfloat/multilingual-e5-large
"""

import argparse
import json
import os
import shutil
import statistics
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_cmp_"))

import psutil

from scripts.evaluar_rag import CONJUNTO, elegir_umbral, matriz, particionar
from src.observabilidad import exportador
from src.rag_engine import LocalSemanticEmbeddings, RAGEngine


class FastEmbedEmbeddings:
    """Adaptador de fastembed a la interfaz embed_documents/embed_query que usa Chroma."""

    def __init__(self, model_name: str):
        from fastembed import TextEmbedding
        self.model_name = model_name
        self.modelo = TextEmbedding(model_name=model_name)
        self.prefijos = ("query: ", "passage: ") if "e5" in model_name.lower() else ("", "")

    def embed_documents(self, texts):
        return [v.tolist() for v in self.modelo.embed([self.prefijos[1] + t for t in texts])]

    def embed_query(self, text):
        return next(iter(self.modelo.embed([self.prefijos[0] + text]))).tolist()


def rss_mb() -> float:
    return psutil.Process().memory_info().rss / 2**20


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--backend", choices=["st", "fastembed"], required=True)
    parser.add_argument("--modelo", required=True)
    parser.add_argument("--salida")
    args = parser.parse_args()

    rss_base = rss_mb()
    t0 = time.perf_counter()
    emb = LocalSemanticEmbeddings(args.modelo) if args.backend == "st" else FastEmbedEmbeddings(args.modelo)
    carga_s = time.perf_counter() - t0

    tmp = tempfile.mkdtemp()
    try:
        engine = RAGEngine(persist_directory=tmp, force_reindex=True, embeddings=emb)
        rss_reposo = rss_mb()
        puntajes = {}
        for q, _ in CONJUNTO:
            r = engine.vector_store.similarity_search_with_score(q, k=3)
            puntajes[q] = [(d.metadata.get("Seccion", ""), max(0.0, 1.0 - float(dist))) for d, dist in r]
        latencias = []
        for q, _ in CONJUNTO:
            engine.retrieve_with_threshold(q, top_k=3, threshold=0.5)
        exportador.vaciar()
        latencias = [s["duracion_ms"] for s in exportador.RECIENTES if s["tipo"] == "RETRIEVER"]
        rss_pico = rss_mb()
    finally:
        engine = None
        shutil.rmtree(tmp, ignore_errors=True)

    calibracion, prueba = particionar()
    umbral, _ = elegir_umbral([(q, e, puntajes[q]) for q, e in calibracion])
    m = matriz([(q, e, puntajes[q]) for q, e in prueba], umbral)
    cache = Path.home() / ".cache"
    resultado = {
        "generado": datetime.now().isoformat(timespec="seconds"), "llm": "no aplica (solo embeddings)",
        "backend": args.backend, "modelo": args.modelo,
        "carga_modelo_s": round(carga_s, 2),
        "rss_mb_proceso_base": round(rss_base, 1), "rss_mb_reposo_con_indice": round(rss_reposo, 1),
        "rss_mb_tras_consultas": round(rss_pico, 1), "cabe_en_512_mb": rss_pico < 512,
        "latencia_retriever_ms": {"n": len(latencias), "p50": round(statistics.median(latencias), 2),
                                  "p95": round(sorted(latencias)[int(0.95 * (len(latencias) - 1))], 2)},
        "umbral_calibrado": umbral,
        "prueba": {k: m[k] for k in ("responde_bien", "abstiene_bien", "fp_fuera_corpus", "fp_seccion_erronea", "fn",
                                     "n_responder", "n_abstenerse")},
        "exactitud_prueba": round(m["exactitud"], 3),
        "nota_cache": f"tamaño del modelo en disco: medir en {cache}",
    }
    texto = json.dumps(resultado, ensure_ascii=False, indent=2)
    print(texto)
    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(texto, encoding="utf-8")


if __name__ == "__main__":
    main()

"""
Exactitud del retriever aislado (sin LLM ni planificador) sobre las 64 consultas de tests/data/bateria_ep3.json.

Para cada consulta toma el último mensaje del paciente y puntúa el top-1. La decisión del retriever es responder si el
top-1 supera el umbral y abstenerse si no. Solo se evalúan las consultas cuya decisión esperada depende del RAG
(responder con sección del manual, o abstenerse); el resto queda como "no aplica".

Sesgo léxico: Jaccard de tokens normalizados entre cada consulta y su sección objetivo; terciles solo con las consultas
que deben responderse (sección conocida). Las que deben abstenerse van aparte con su Jaccard máximo contra cualquier sección.

Umbrales: e5-small y léxico usan el de la app (src/config.py). MiniLM no tiene umbral en la app: se calibra con la
partición de calibración de scripts/evaluar_rag.py (nunca con la batería).

Uso:
    python scripts/retriever_aislado.py   → evidence/metricas/retriever_aislado.json
"""

import argparse
import json
import os
import re
import shutil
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
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_retriever_"))

from scripts.evaluar_rag import CONJUNTO, elegir_umbral, matriz, particionar, puntuar
from src.version import version_codigo
from src import config
from src.metricas import percentil
from src.rag_engine import DeterministicFallbackEmbeddings, LocalSemanticEmbeddings, RAGEngine, _strip_accents
from langchain_text_splitters import MarkdownHeaderTextSplitter

MINILM = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def consultas_de_la_bateria():
    datos = json.loads((RAIZ / "tests" / "data" / "bateria_ep3.json").read_text(encoding="utf-8"))
    for c in datos["casos"] + datos.get("casos_del_equipo", []):
        e = c["esperado"]
        aplica = e["decision"] == "abstenerse" or (e["decision"] == "responder" and bool(e.get("seccion")))
        texto = [m for m in c["mensajes"] if m != "__nueva_sesion__"][-1]
        yield c["id"], texto, (e.get("seccion") if e["decision"] == "responder" else None), aplica


def puntuar_consultas(embeddings, textos):
    """{texto: [(seccion, similitud)]} sobre un índice nuevo en un directorio temporal."""
    tmp = tempfile.mkdtemp()
    try:
        engine = RAGEngine(persist_directory=tmp, force_reindex=True, embeddings=embeddings)
        return {q: puntuar(engine, q) for q in textos}
    finally:
        engine = None
        shutil.rmtree(tmp, ignore_errors=True)


def tokens(texto):
    return set(re.findall(r"\w+", _strip_accents(texto.lower())))


def jaccard(a, b):
    return len(a & b) / len(a | b) if a | b else 0.0


def secciones_del_corpus():
    """{título de sección ##: tokens del texto completo de la sección}."""
    partidor = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "Documento"), ("##", "Seccion")], strip_headers=False)
    textos = {}
    for ruta in (config.MANUAL_PATH, config.CATALOGO_PATH):
        for doc in partidor.split_text(ruta.read_text(encoding="utf-8")):
            if doc.metadata.get("Seccion"):
                textos[doc.metadata["Seccion"]] = textos.get(doc.metadata["Seccion"], "") + "\n" + doc.page_content
    return {s: tokens(t) for s, t in textos.items()}


def terciles(valores):
    """Parte una lista ordenada en 3 grupos de tamaño lo más parejo posible (n//3, con el resto en los últimos)."""
    n = len(valores)
    cortes = [0, n // 3, n - (n - n // 3) // 2, n]
    return [valores[cortes[i]:cortes[i + 1]] for i in range(3)]


def sesgo_lexico(modos):
    secciones = secciones_del_corpus()
    consultas = [(cid, texto, esp) for cid, texto, esp, aplica in consultas_de_la_bateria() if aplica]
    responder = []
    for cid, texto, esp in consultas:
        if esp:
            objetivo = [s for s in secciones if esp in s]
            assert len(objetivo) == 1, (cid, esp, objetivo)
            responder.append((round(jaccard(tokens(texto), secciones[objetivo[0]]), 4), cid, esp))
    responder.sort()
    grupos = []
    for i, grupo in enumerate(terciles(responder)):
        por_modo = {}
        for m in modos:
            filas = [(cid, esp, [(m["por_consulta"][cid]["seccion_top"], m["por_consulta"][cid]["puntaje_top"])]) for _, cid, esp in grupo]
            x = matriz(filas, m["umbral"])
            por_modo[m["embeddings"]] = {"aciertos": x["responde_bien"], "n": len(grupo), "exactitud": round(x["exactitud"], 4),
                                         "fp_seccion_erronea": x["fp_seccion_erronea"], "fn": x["fn"]}
        grupos.append({"tercil": i + 1, "n": len(grupo), "jaccard_min": grupo[0][0], "jaccard_max": grupo[-1][0],
                       "ids": [cid for _, cid, _ in grupo], "por_modo": por_modo})
    abstenerse = []
    for cid, texto, esp in consultas:
        if not esp:
            mejor = max(secciones, key=lambda s: jaccard(tokens(texto), secciones[s]))
            abstenerse.append({"id": cid, "jaccard_max": round(jaccard(tokens(texto), secciones[mejor]), 4), "seccion_mas_parecida": mejor,
                               **{m["embeddings"]: "abstiene_bien" if m["por_consulta"][cid]["puntaje_top"] < m["umbral"] else "fp"
                                  for m in modos}})
    return {
        "criterio": "tokens = \\w+ en minúsculas y sin tildes; Jaccard = |consulta ∩ sección| / |consulta ∪ sección| con el texto "
                    "completo de la sección ## objetivo. Terciles solo con consultas que deben responderse (sección conocida), "
                    "ordenadas por Jaccard. En un tercil solo de respuestas no hay abstenciones: FP = sección equivocada sobre el "
                    "umbral. Diferencias menores a 2 casos entre terciles o modos no se interpretan.",
        "terciles_responder": grupos,
        "abstenerse": {"n": len(abstenerse), "criterio": "Jaccard máximo contra cualquier sección del corpus", "casos": sorted(abstenerse, key=lambda a: a["jaccard_max"])},
    }


def medir(nombre, embeddings, umbral_app):
    consultas = list(consultas_de_la_bateria())
    calib = [q for q, _ in particionar()[0]] if umbral_app is None else []
    todo = puntuar_consultas(embeddings, [texto for _, texto, _, _ in consultas] + calib)
    puntajes = {cid: todo[texto] for cid, texto, _, _ in consultas}
    calibracion = {q: todo[q] for q in calib}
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
    resultado = {"fecha": datetime.now().isoformat(timespec="seconds"), "commit": commit, **version_codigo(), "llm": "no aplica (sin LLM)",
                 "llamadas_llm": 0, "modos": [medir(n, crear(), u) for n, crear, u in modos], "no_medidos": no_medidos}
    resultado["por_tercil_jaccard"] = sesgo_lexico(resultado["modos"])
    salida = RAIZ / "evidence" / "metricas" / "retriever_aislado.json"
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    for m in resultado["modos"]:
        print({k: m[k] for k in ("embeddings", "umbral", "aplican", "exactitud", "responde_bien", "abstiene_bien", "fp", "fn",
                                 "cerca_del_umbral_002")})
    for g in resultado["por_tercil_jaccard"]["terciles_responder"]:
        print(g["tercil"], g["n"], g["jaccard_min"], g["jaccard_max"], {k: (v["aciertos"], v["fp_seccion_erronea"], v["fn"]) for k, v in g["por_modo"].items()})


if __name__ == "__main__":
    main()

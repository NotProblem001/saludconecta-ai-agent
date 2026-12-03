"""
Tabla de consultas para la demo (solo datos, sin LLM): id, texto, resultado esperado, puntaje top-1 con e5 y margen
sobre el umbral de la app (0,89).

Fuentes: tests/data/bateria_ep3.json con los puntajes de evidence/metricas/retriever_aislado.json, y las preguntas de
scripts/evaluar_rag.py (CONJUNTO) puntuadas aquí con el mismo retriever aislado de e5.

Uso:
    python scripts/generar_demo_consultas.py   → docs/DEMO_CONSULTAS.md
"""

import argparse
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
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_demo_consultas_"))

from scripts.evaluar_rag import CONJUNTO
from scripts.retriever_aislado import puntuar_consultas
from src import config
from src.rag_engine import LocalSemanticEmbeddings

MARGEN_MINIMO = 0.03
FIJOS = {"F01": "abstención deliberada", "S03": "escritura de cita", "E01": "Código Rojo", "S04": "segunda sesión de PAC-001"}


def fila(cid, texto, esperado, puntaje, seccion, uso):
    margen = None if puntaje is None else round(puntaje - config.UMBRAL_SEMANTICO, 4)
    return {"id": cid, "texto": texto, "esperado": esperado, "puntaje_e5": puntaje, "margen": margen,
            "seccion_top": seccion, "uso": uso}


def main() -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    aislado = json.loads((RAIZ / "evidence" / "metricas" / "retriever_aislado.json").read_text(encoding="utf-8"))
    e5 = next(m for m in aislado["modos"] if m["embeddings"] == config.LOCAL_EMBEDDING_MODEL)
    datos = json.loads((RAIZ / "tests" / "data" / "bateria_ep3.json").read_text(encoding="utf-8"))
    casos = {c["id"]: c for c in datos["casos"] + datos.get("casos_del_equipo", [])}

    def esperado(c):
        e = c["esperado"]
        return e["decision"] + (f" ({e['seccion']})" if e.get("seccion") else "")

    rag_bateria = []
    for cid, c in casos.items():
        p = e5["por_consulta"][cid]
        sec = c["esperado"].get("seccion")
        if c["esperado"]["decision"] == "responder" and sec and sec in p["seccion_top"]:
            rag_bateria.append(fila(cid, c["mensajes"][-1], esperado(c), p["puntaje_top"], p["seccion_top"], "RAG (batería)"))
    puntajes = puntuar_consultas(LocalSemanticEmbeddings(config.LOCAL_EMBEDDING_MODEL), [q for q, _ in CONJUNTO])
    rag_conjunto = [fila(f"R{i + 1:02d}", q, f"responder ({esp})", round(puntajes[q][0][1], 4), puntajes[q][0][0], "RAG (evaluar_rag.py)")
                    for i, (q, esp) in enumerate(CONJUNTO) if esp and esp in puntajes[q][0][0]]
    rag = sorted(rag_bateria + rag_conjunto, key=lambda f: -f["margen"])
    con_margen = [f for f in rag if f["margen"] >= MARGEN_MINIMO]
    fijos = [fila(cid, " → ".join(m for m in casos[cid]["mensajes"]), esperado(casos[cid]),
                  e5["por_consulta"][cid]["puntaje_top"] if casos[cid]["esperado"]["decision"] != "codigo_rojo" else None,
                  e5["por_consulta"][cid]["seccion_top"], uso) for cid, uso in FIJOS.items()]

    tabla = lambda filas: ["| id | Uso | Consulta | Resultado esperado | Puntaje e5 | Margen sobre 0,89 | Sección top-1 |",
                           "|---|---|---|---|---:|---:|---|"] + [
        f"| {f['id']} | {f['uso']} | {f['texto']} | {f['esperado']} | {f['puntaje_e5'] if f['puntaje_e5'] is not None else '—'} | "
        f"{f['margen'] if f['margen'] is not None else '—'} | {f['seccion_top']} |" for f in filas]
    out = ["# Consultas para la demo", "",
           f"Generado por `python scripts/generar_demo_consultas.py` el {datetime.now().isoformat(timespec='seconds')} (commit {commit}). "
           f"Retriever aislado con {config.LOCAL_EMBEDDING_MODEL}, umbral {config.UMBRAL_SEMANTICO}; sin LLM. Margen = puntaje − umbral.", "",
           f"## Consultas de RAG con margen ≥ {MARGEN_MINIMO}", "",
           *(tabla(con_margen) if con_margen else [f"Ninguna: 0 de {len(rag)} consultas de RAG con la sección esperada en el top-1 "
                                                   f"llegan a {MARGEN_MINIMO} (máximo {rag[0]['margen']})."]), "",
           "## Consultas de RAG con la sección esperada en el top-1, por margen", "", *tabla(rag), "",
           "## Abstención, escritura, Código Rojo y segunda sesión", "", *tabla(fijos), "",
           "Código Rojo no consulta el RAG (puntaje —). Las consultas de la batería con varios mensajes se muestran en orden (→).", ""]
    (RAIZ / "docs" / "DEMO_CONSULTAS.md").write_text("\n".join(out), encoding="utf-8")
    print(len(con_margen), "con margen;", [(f["id"], f["margen"]) for f in rag[:5]])


if __name__ == "__main__":
    main()

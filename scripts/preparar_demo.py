"""
Deja la demo lista para correr sin internet: descarga el modelo de embeddings por defecto a la caché de
Hugging Face, verifica que carga en modo sin conexión, precalienta el índice del RAG (lo deja construido en
CHROMA_PERSIST_DIRECTORY y mide una consulta) y muestra (sin ejecutarlos) el reinicio de datos y el arranque sin conexión.

Uso:
    python scripts/preparar_demo.py
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

if __name__ == "__main__":  # --help responde antes de importar src: no lee .env ni carga modelos
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows (cp1252) no imprime algunos símbolos
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args()

from src.config import LOCAL_EMBEDDING_MODEL

VERIFICAR_OFFLINE = (
    "import sys; sys.path.insert(0, r'{raiz}');"
    "from src.rag_engine import LocalSemanticEmbeddings;"
    "e = LocalSemanticEmbeddings('{modelo}'); v = e.embed_query('ayuno para hemograma');"
    "print('dimensión', len(v))"
)
# El índice queda persistido: la app no lo reconstruye al arrancar y la primera consulta no paga esa construcción
PRECALENTAR = (
    "import sys, time; sys.path.insert(0, r'{raiz}');"
    "t = time.perf_counter(); from src.rag_engine import RAGEngine; r = RAGEngine();"
    "c = time.perf_counter(); r.retrieve_with_threshold('¿Debo ir en ayunas al hemograma?');"
    "print(f'carga del modelo e índice {{(c - t) * 1000:.0f}} ms, primera consulta {{(time.perf_counter() - c) * 1000:.0f}} ms')"
)


def main() -> int:
    if not LOCAL_EMBEDDING_MODEL:
        print("LOCAL_EMBEDDING_MODEL está vacío: el RAG usa embeddings léxicos u OpenAI; no hay modelo que descargar.")
        return 0

    print(f"1/4 Descargando o verificando en caché: {LOCAL_EMBEDDING_MODEL}")
    from sentence_transformers import SentenceTransformer
    SentenceTransformer(LOCAL_EMBEDDING_MODEL)

    print("2/4 Cargando el modelo sin conexión (HF_HUB_OFFLINE=1)")
    entorno = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", VERIFICAR_OFFLINE.format(raiz=RAIZ, modelo=LOCAL_EMBEDDING_MODEL)],
                       env=entorno, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print("   FALLA: el modelo no carga sin conexión.\n" + r.stderr[-800:])
        return 1
    print(f"   OK: {r.stdout.strip()}")

    print("3/4 Precalentando el índice del RAG sin conexión")
    r = subprocess.run([sys.executable, "-c", PRECALENTAR.format(raiz=RAIZ)], env=entorno, capture_output=True, text=True,
                       encoding="utf-8")
    if r.returncode != 0:
        print("   FALLA: el índice no se pudo construir sin conexión.\n" + r.stderr[-800:])
        return 1
    print(f"   OK: {r.stdout.strip().splitlines()[-1]}")

    print("4/4 Antes de presentar, reinicie los datos (borra reservas, memoria y traza locales) y arranque sin conexión:")
    print("   python scripts/init_data.py --reset")
    print("   HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 streamlit run app.py      (PowerShell: $env:HF_HUB_OFFLINE=1; "
          "$env:TRANSFORMERS_OFFLINE=1; streamlit run app.py)")
    print("   Haga una consulta de prueba antes de la audiencia: el primer turno carga el modelo (unos 4 s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

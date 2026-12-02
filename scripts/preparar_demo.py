"""
Deja la demo lista para correr sin internet: descarga el modelo de embeddings por defecto a la caché de
Hugging Face, verifica que carga en modo sin conexión y muestra (sin ejecutarlo) el comando de reinicio de datos.

Uso:
    python scripts/preparar_demo.py
"""

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src.config import LOCAL_EMBEDDING_MODEL

VERIFICAR_OFFLINE = (
    "import sys; sys.path.insert(0, r'{raiz}');"
    "from src.rag_engine import LocalSemanticEmbeddings;"
    "e = LocalSemanticEmbeddings('{modelo}'); v = e.embed_query('ayuno para hemograma');"
    "print('dimensión', len(v))"
)


def main() -> int:
    if not LOCAL_EMBEDDING_MODEL:
        print("LOCAL_EMBEDDING_MODEL está vacío: el RAG usa embeddings léxicos u OpenAI; no hay modelo que descargar.")
        return 0

    print(f"1/3 Descargando o verificando en caché: {LOCAL_EMBEDDING_MODEL}")
    from sentence_transformers import SentenceTransformer
    SentenceTransformer(LOCAL_EMBEDDING_MODEL)

    print("2/3 Cargando el modelo sin conexión (HF_HUB_OFFLINE=1)")
    entorno = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-c", VERIFICAR_OFFLINE.format(raiz=RAIZ, modelo=LOCAL_EMBEDDING_MODEL)],
                       env=entorno, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print("   FALLA: el modelo no carga sin conexión.\n" + r.stderr[-800:])
        return 1
    print(f"   OK: {r.stdout.strip()}")

    print("3/3 Antes de presentar, reinicie los datos (borra reservas, memoria y traza locales):")
    print("   python scripts/init_data.py --reset")
    return 0


if __name__ == "__main__":
    sys.exit(main())

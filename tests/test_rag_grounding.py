"""
Batería de Pruebas Unitarias: Grounding Fáctico y Abstención Institucional RAG
Asignatura: ISY0101 - Ingeniería de Soluciones con Inteligencia Artificial
Proyecto: Sistema Agéntico SaludConecta
"""

import shutil
import tempfile
import pytest
from src.rag_engine import RAGEngine


@pytest.fixture(scope="module")
def temp_rag_engine():
    """
    Crea una instancia aislada del motor RAG utilizando un directorio temporal
    y embeddings deterministas para asegurar ejecución 100% reproducible y offline.
    """
    temp_dir = tempfile.mkdtemp()
    engine = RAGEngine(
        persist_directory=temp_dir,
        force_reindex=True,
        use_mock_embeddings=True
    )
    yield engine
    shutil.rmtree(temp_dir, ignore_errors=True)


def test_rag_corpus_loaded_correctly(temp_rag_engine):
    """
    Verifica que el corpus institucional de manual_preparacion.md y catalogo_especialidades.md
    haya sido cargado y chunked en la base vectorial.
    """
    collection = temp_rag_engine.vector_store._collection
    count = collection.count()
    assert count > 0, "La base vectorial ChromaDB debe contener fragmentos indexados."


def test_rag_grounding_perfil_lipidico(temp_rag_engine):
    """
    Verifica la recuperación fáctica de indicaciones de ayuno para el Perfil Lipídico (LAB-001).
    """
    query = "ayuno para examen de perfil lipidico y glicemia"
    # Usar umbral moderado para embeddings deterministas
    result = temp_rag_engine.retrieve_with_threshold(query, top_k=3, threshold=0.50)

    assert result["grounding_found"] is True
    assert len(result["documents"]) > 0

    combined_text = result["context_text"].lower()
    assert "ayuno" in combined_text
    assert "8 a 12 horas" in combined_text or "perfil lipídico" in combined_text


def test_rag_grounding_tac_abdomen_contraste(temp_rag_engine):
    """
    Verifica la recuperación de prerrequisitos de función renal y metformina para TAC con contraste (IMG-102).
    """
    query = "tomografía computarizada tac abdomen contraste creatinina y metformina"
    result = temp_rag_engine.retrieve_with_threshold(query, top_k=3, threshold=0.50)

    assert result["grounding_found"] is True
    combined_text = result["context_text"].lower()
    assert "creatinina" in combined_text or "metformina" in combined_text


def test_rag_grounding_especialidad_cardiologia(temp_rag_engine):
    """
    Verifica la recuperación de prerrequisitos clínicos para consulta de Cardiología Adulto.
    """
    query = "prerrequisito electrocardiograma cardiologia adulto"
    result = temp_rag_engine.retrieve_with_threshold(query, top_k=3, threshold=0.50)

    assert result["grounding_found"] is True
    combined_text = result["context_text"].lower()
    assert "electrocardiograma" in combined_text or "ecg" in combined_text


@pytest.mark.parametrize("saludo", ["Hola", "hola, que tal", "y"])
def test_saludo_no_recupera_documentos(temp_rag_engine, saludo):
    """Un texto sin contenido clínico no debe superar el umbral."""
    assert temp_rag_engine.retrieve_with_threshold(saludo, threshold=0.75)["grounding_found"] is False


def test_rag_abstention_on_unknown_procedure(temp_rag_engine):
    """
    Verifica la REGLA DE ORO DE ABSTENCIÓN FÁCTICA:
    Ante una consulta sobre un procedimiento totalmente inexistente en los manuales
    (ej: biopsia cerebral marciana extraterrestre), el retriever debe declarar grounding_found=False
    y emitir la directriz de abstención para evitar alucinaciones clínicas.
    """
    query = "preparación para biopsia hepática espacial de astronautas en gravedad cero"
    result = temp_rag_engine.retrieve_with_threshold(query, top_k=3, threshold=0.75)

    assert result["grounding_found"] is False
    assert len(result["documents"]) == 0
    assert "REGLA DE ABSTENCIÓN ACTIVA" in result["context_text"]
    assert "600 000 1234" in result["context_text"]


def test_evaluar_rag_calibracion_y_conjunto(temp_rag_engine):
    """El conjunto etiquetado apunta a secciones reales y la calibración prefiere abstenerse ante empate."""
    from scripts.evaluar_rag import CONJUNTO, elegir_umbral, es_correcta

    secciones = {d.metadata.get("Seccion", "") for d in temp_rag_engine._load_and_chunk_corpus()}
    for _, esperada in CONJUNTO:
        if esperada is not None:
            assert any(esperada in s for s in secciones), esperada

    filas = [("q1", "LAB-001", [("1. Examen ... (LAB-001)", 0.80)]), ("q2", None, [("x", 0.60)])]
    assert es_correcta("LAB-001", filas[0][2], 0.75) and not es_correcta("LAB-001", filas[0][2], 0.85)
    umbral, aciertos = elegir_umbral(filas)
    assert aciertos == 2 and umbral == 0.80


def test_particion_estratificada_y_disjunta():
    """Calibración y prueba no comparten preguntas y conservan la proporción responder/abstenerse."""
    from scripts.evaluar_rag import CONJUNTO, particionar

    calibracion, prueba = particionar()
    assert not {q for q, _ in calibracion} & {q for q, _ in prueba}
    assert len(calibracion) + len(prueba) == len(CONJUNTO)
    assert sum(e is None for _, e in calibracion) == 6 and sum(e is None for _, e in prueba) == 4


def test_subfragmentos_llevan_el_titulo_de_su_seccion(temp_rag_engine):
    for doc in temp_rag_engine._load_and_chunk_corpus():
        if doc.metadata.get("Seccion"):
            assert doc.page_content.lstrip().startswith("#")


def test_sin_modelo_semantico_cae_al_lexico_con_aviso(monkeypatch, tmp_path):
    """Si el modelo local no carga, el RAG sigue operativo en modo léxico, con su umbral y un aviso para la UI."""
    import src.rag_engine as rag

    class SinModelo(rag.LocalSemanticEmbeddings):
        def __init__(self, _):
            raise ImportError("No module named 'sentence_transformers'")

    monkeypatch.setattr(rag, "LOCAL_EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
    monkeypatch.setattr(rag, "LocalSemanticEmbeddings", SinModelo)
    monkeypatch.setattr(rag, "RAG_SIMILARITY_THRESHOLD", None)
    engine = RAGEngine(persist_directory=str(tmp_path), force_reindex=True)
    assert isinstance(engine.embeddings, rag.DeterministicFallbackEmbeddings)
    assert engine.threshold == rag.UMBRAL_LEXICO
    assert "modo léxico de respaldo" in engine.aviso_embeddings


def test_e5_usa_prefijos_query_y_passage(monkeypatch):
    """La familia E5 se entrenó con prefijos: sin ellos los puntajes pierden separación."""
    import sys
    import types

    import numpy as np

    from src.rag_engine import LocalSemanticEmbeddings

    recibido = []

    class Modelo:
        def __init__(self, nombre):
            pass

        def encode(self, textos, normalize_embeddings):
            recibido.extend(textos)
            return np.ones((len(textos), 3))

    from src.rag_engine import _modelo_local

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=Modelo))
    _modelo_local.cache_clear()
    e5 = LocalSemanticEmbeddings("intfloat/multilingual-e5-small")
    e5.embed_query("ayuno para hemograma")
    e5.embed_documents(["## LAB-002"])
    assert recibido == ["query: ayuno para hemograma", "passage: ## LAB-002"]

    recibido.clear()
    LocalSemanticEmbeddings("paraphrase-multilingual-MiniLM-L12-v2").embed_query("hola")
    assert recibido == ["hola"]
    _modelo_local.cache_clear()  # no dejar el modelo falso en caché para otros tests

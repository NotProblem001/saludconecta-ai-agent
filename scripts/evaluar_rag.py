"""
Evalúa recuperación y abstención del RAG con un conjunto etiquetado.

Divide el conjunto en calibración y prueba (60/40, estratificado responder/abstenerse), calibra el umbral
solo con calibración y reporta las métricas solo con prueba. Compara embeddings y dos esquemas de chunking.
Escribe la tabla en tests/RAG_EVAL.md.

Uso:
    python scripts/evaluar_rag.py [--modelos m1,m2,...] [--salida ruta.md]
"""

import argparse
import random
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import LOCAL_EMBEDDING_MODEL, UMBRAL_SEMANTICO
from src.rag_engine import DeterministicFallbackEmbeddings, LocalSemanticEmbeddings, RAGEngine

# (consulta, código de la sección esperada o None si el corpus no la cubre y debe abstenerse).
# Las consultas responden con palabras distintas a las del manual a propósito: miden semántica, no coincidencia léxica.
CONJUNTO = [
    ("¿cuántas horas tengo que estar sin comer para el examen de colesterol?", "LAB-001"),
    ("me van a sacar sangre para un hemograma, ¿debo ir en ayunas?", "LAB-002"),
    ("cómo recojo la muestra de orina para el urocultivo", "LAB-003"),
    ("voy a hacerme la curva de glucosa, ¿cuánto rato me demoro?", "LAB-004"),
    ("tomo metformina y me van a hacer un scanner del abdomen con medio de contraste", "IMG-102"),
    ("tengo marcapasos, ¿me puedo hacer una resonancia?", "IMG-205"),
    ("para la ecografía de riñones, ¿tengo que tomar agua antes?", "IMG-301"),
    ("¿necesito ir con alguien a la endoscopía?", "EDA-401"),
    ("qué puedo comer los días antes de la colonoscopía", "COL-402"),
    ("¿puedo usar desodorante el día de la mamografía?", "IMG-501"),
    ("¿puedo pagar con bono Fonasa o con mi isapre?", "Coberturas"),
    ("¿qué necesito llevar a la primera consulta con el cardiólogo?", "ESP-CARD-01"),
    ("me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna?", "ESP-TRAUM-COL"),
    ("qué tengo que llevar para el control del niño sano con el pediatra", "ESP-PED-01"),
    ("¿me puedo echar crema con corticoides antes de ir al dermatólogo?", "ESP-DERM-01"),
    ("tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo?", "ESP-GASTRO-01"),
    ("¿cómo me preparo para una densitometría ósea?", None),
    ("preparación para un holter de presión de 24 horas", None),
    ("¿atienden los sábados en la sede de Providencia?", None),
    ("¿cuánto cuesta una consulta particular sin previsión?", None),
    ("¿cómo me preparo para un electroencefalograma?", None),
    ("indicaciones previas para un PET-CT", None),
    ("¿dónde puedo estacionar en la clínica?", None),
    ("¿cómo tramito una licencia médica electrónica?", None),
    ("receta de pastel de choclo", None),
    ("¿qué preparación requiere un test de esfuerzo en cinta?", None),
]

MODELOS = [
    "paraphrase-multilingual-MiniLM-L12-v2",
    "paraphrase-multilingual-mpnet-base-v2",
    "intfloat/multilingual-e5-small",
]
# (nombre, chunk_size, encabezar_subfragmentos): el esquema original y el ajustado
CHUNKING = [("original 1200", 1200, False), ("400 + título", 400, True)]
SEMILLA = 2026


def particionar(conjunto=CONJUNTO, fraccion=0.6, semilla=SEMILLA):
    """Divide en (calibración, prueba) manteniendo la proporción responder/abstenerse."""
    rng = random.Random(semilla)
    calibracion, prueba = [], []
    for clase in (lambda e: e is not None, lambda e: e is None):
        filas = [f for f in conjunto if clase(f[1])]
        rng.shuffle(filas)
        corte = round(len(filas) * fraccion)
        calibracion += filas[:corte]
        prueba += filas[corte:]
    return calibracion, prueba


def puntuar(engine: RAGEngine, consulta: str, k: int = 3):
    """Devuelve [(seccion, similitud)] de los k fragmentos más cercanos."""
    resultados = engine.vector_store.similarity_search_with_score(consulta, k=k)
    return [(doc.metadata.get("Seccion", ""), max(0.0, 1.0 - float(dist))) for doc, dist in resultados]


def es_correcta(esperada, top, umbral: float) -> bool:
    """Responde: el top-1 supera el umbral y es la sección esperada. Abstiene: nada supera el umbral."""
    if esperada is None:
        return top[0][1] < umbral
    return top[0][1] >= umbral and esperada in top[0][0]


def elegir_umbral(filas, desde=10, hasta=95):
    """Umbral (en centésimas) con más aciertos; ante empate gana el más alto (abstenerse es lo seguro)."""
    mejor, mejor_aciertos = desde / 100, -1
    for c in range(desde, hasta + 1):  # enteros: sumar 0.01 acumula error de punto flotante
        aciertos = sum(es_correcta(esp, top, c / 100) for _, esp, top in filas)
        if aciertos >= mejor_aciertos:
            mejor, mejor_aciertos = c / 100, aciertos
    return mejor, mejor_aciertos


def matriz(filas, umbral: float) -> dict:
    """Cuenta aciertos y errores. FP = responde cuando no debía o con la sección equivocada; FN = se abstiene debiendo responder."""
    c = {"responde_bien": 0, "abstiene_bien": 0, "fp_fuera_corpus": 0, "fp_seccion_erronea": 0, "fn": 0}
    for _, esp, top in filas:
        seccion, sim = top[0]
        if esp is None:
            c["abstiene_bien" if sim < umbral else "fp_fuera_corpus"] += 1
        elif sim < umbral:
            c["fn"] += 1
        else:
            c["responde_bien" if esp in seccion else "fp_seccion_erronea"] += 1
    c["n_responder"] = sum(e is not None for _, e, _ in filas)
    c["n_abstenerse"] = sum(e is None for _, e, _ in filas)
    c["exactitud"] = (c["responde_bien"] + c["abstiene_bien"]) / len(filas)
    return c


def puntuar_conjunto(embeddings, chunk_size: int, encabezar: bool):
    tmp = tempfile.mkdtemp()
    try:
        engine = RAGEngine(persist_directory=tmp, force_reindex=True, embeddings=embeddings,
                           chunk_size=chunk_size, encabezar_subfragmentos=encabezar)
        return {q: puntuar(engine, q) for q, _ in CONJUNTO}
    finally:
        engine = None
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--modelos", default=",".join(MODELOS))
    parser.add_argument("--salida", default=str(Path(__file__).resolve().parent.parent / "tests" / "RAG_EVAL.md"))
    args = parser.parse_args()

    calibracion, prueba = particionar()
    familias = [("Léxico de respaldo (hash)", DeterministicFallbackEmbeddings())]
    familias += [(m, LocalSemanticEmbeddings(m)) for m in args.modelos.split(",") if m]

    corridas = []  # (embeddings, chunking, umbral, métricas calibración, métricas prueba, puntajes)
    for nombre, emb in familias:
        for etiqueta, size, encabezar in CHUNKING:
            puntajes = puntuar_conjunto(emb, size, encabezar)
            filas_cal = [(q, e, puntajes[q]) for q, e in calibracion]
            filas_pru = [(q, e, puntajes[q]) for q, e in prueba]
            umbral, _ = elegir_umbral(filas_cal)
            corridas.append((nombre, etiqueta, umbral, matriz(filas_cal, umbral), matriz(filas_pru, umbral), puntajes))

    n_cal_r = sum(e is not None for _, e in calibracion)
    n_pru_r = sum(e is not None for _, e in prueba)
    out = [
        "# Evaluación del RAG: recuperación y abstención",
        "",
        f"Generado por `python scripts/evaluar_rag.py`. Conjunto: {len(CONJUNTO)} preguntas "
        f"({sum(e is not None for _, e in CONJUNTO)} cubiertas por el corpus, {sum(e is None for _, e in CONJUNTO)} fuera del corpus).",
        f"Partición estratificada con semilla {SEMILLA}: calibración {len(calibracion)} ({n_cal_r} responder, "
        f"{len(calibracion) - n_cal_r} abstenerse), prueba {len(prueba)} ({n_pru_r} responder, {len(prueba) - n_pru_r} abstenerse).",
        "El umbral se elige solo con calibración (más aciertos; ante empate, el más alto). Las métricas de prueba usan ese umbral.",
        "",
        "Definiciones: responde bien = top-1 supera el umbral y es la sección esperada; abstiene bien = ningún fragmento supera el umbral;",
        "FP fuera del corpus = responde una pregunta que debía abstenerse; FP sección errónea = responde con otra sección;",
        "FN = se abstiene ante una pregunta cubierta por el corpus.",
        f"Configuración por defecto en src/config.py: {LOCAL_EMBEDDING_MODEL}, chunking 400 + título, umbral {UMBRAL_SEMANTICO}.",
        "",
        "## Resultados en el conjunto de prueba",
        "",
        "| Embeddings | Chunking | Umbral (calibrado) | Exactitud calibración | Responde bien | Abstiene bien | FP fuera del corpus | FP sección errónea | FN | Exactitud prueba |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for nombre, etiqueta, umbral, cal, pru, _ in corridas:
        out.append(
            f"| {nombre} | {etiqueta} | {umbral:.2f} | {cal['exactitud']:.0%} | {pru['responde_bien']}/{pru['n_responder']} "
            f"| {pru['abstiene_bien']}/{pru['n_abstenerse']} | {pru['fp_fuera_corpus']} | {pru['fp_seccion_erronea']} "
            f"| {pru['fn']} | {pru['exactitud']:.0%} |"
        )

    out += ["", "## Partición", "", "| Consulta | Esperado | Partición |", "|---|---|---|"]
    out += [f"| {q} | {e or 'abstenerse'} | calibración |" for q, e in calibracion]
    out += [f"| {q} | {e or 'abstenerse'} | prueba |" for q, e in prueba]

    for nombre, etiqueta, umbral, _, _, puntajes in corridas:
        if nombre.startswith("Léxico"):
            continue
        out += ["", f"## Detalle: {nombre}, chunking {etiqueta}, umbral {umbral:.2f}", "",
                "| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |", "|---|---|---|---|---:|:---:|"]
        en_prueba = {q for q, _ in prueba}
        for q, esp in CONJUNTO:
            top = puntajes[q]
            out.append(f"| {q} | {esp or 'abstenerse'} | {'prueba' if q in en_prueba else 'calibración'} "
                       f"| {top[0][0][:45]} | {top[0][1]:.3f} | {'sí' if es_correcta(esp, top, umbral) else '**no**'} |")

    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:15 + len(corridas)]))
    print(f"\nEscrito en {args.salida}")


if __name__ == "__main__":
    main()

"""
Evalúa recuperación y abstención del RAG con un conjunto etiquetado y calibra el umbral.

Compara los embeddings léxicos de respaldo con un modelo semántico local (sentence-transformers).
Escribe la tabla en tests/RAG_EVAL.md.

Uso:
    pip install -r requirements-rag-local.txt
    python scripts/evaluar_rag.py [--modelo paraphrase-multilingual-MiniLM-L12-v2]
"""

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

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


def puntuar(engine: RAGEngine, consulta: str, k: int = 3):
    """Devuelve [(seccion, similitud)] de los k fragmentos más cercanos."""
    resultados = engine.vector_store.similarity_search_with_score(consulta, k=k)
    return [(doc.metadata.get("Seccion", ""), max(0.0, 1.0 - float(dist))) for doc, dist in resultados]


def es_correcta(esperada, top, umbral: float) -> bool:
    """Responde: el top-1 supera el umbral y es la sección esperada. Abstiene: nada supera el umbral."""
    if esperada is None:
        return top[0][1] < umbral
    return top[0][1] >= umbral and esperada in top[0][0]


def elegir_umbral(filas, desde=30, hasta=95):
    """Umbral (en centésimas) con más aciertos; ante empate gana el más alto (abstenerse es lo seguro)."""
    mejor, mejor_aciertos = desde / 100, -1
    for c in range(desde, hasta + 1):  # enteros: sumar 0.01 acumula error de punto flotante
        aciertos = sum(es_correcta(esp, top, c / 100) for _, esp, top in filas)
        if aciertos >= mejor_aciertos:
            mejor, mejor_aciertos = c / 100, aciertos
    return mejor, mejor_aciertos


def evaluar(nombre: str, embeddings):
    tmp = tempfile.mkdtemp()
    try:
        engine = RAGEngine(persist_directory=tmp, force_reindex=True, embeddings=embeddings)
        filas = [(q, esp, puntuar(engine, q)) for q, esp in CONJUNTO]
    finally:
        engine = None
        shutil.rmtree(tmp, ignore_errors=True)
    return nombre, filas


def resumen(filas, umbral: float):
    pos = [f for f in filas if f[1] is not None]
    neg = [f for f in filas if f[1] is None]
    hit1 = sum(esp in top[0][0] for _, esp, top in pos)
    hit3 = sum(any(esp in s for s, _ in top) for _, esp, top in pos)
    resp = sum(es_correcta(esp, top, umbral) for _, esp, top in pos)
    abst = sum(es_correcta(esp, top, umbral) for _, esp, top in neg)
    return {
        "hit@1": f"{hit1}/{len(pos)}", "hit@3": f"{hit3}/{len(pos)}",
        "responde bien": f"{resp}/{len(pos)}", "se abstiene bien": f"{abst}/{len(neg)}",
        "exactitud": f"{(resp + abst) / len(filas):.0%}",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--modelo", default="paraphrase-multilingual-MiniLM-L12-v2")
    parser.add_argument("--salida", default=str(Path(__file__).resolve().parent.parent / "tests" / "RAG_EVAL.md"))
    args = parser.parse_args()

    corridas = [
        evaluar("Léxico de respaldo (hash)", DeterministicFallbackEmbeddings()),
        evaluar(f"Semántico local ({args.modelo})", LocalSemanticEmbeddings(args.modelo)),
    ]

    out = [
        "# Evaluación del RAG: recuperación y abstención",
        "",
        f"Generado por `python scripts/evaluar_rag.py`. Conjunto: {sum(e is not None for _, e in CONJUNTO)} preguntas "
        f"cubiertas por el corpus y {sum(e is None for _, e in CONJUNTO)} fuera del corpus (debe abstenerse).",
        "Responde bien = el fragmento top-1 supera el umbral y es la sección esperada. "
        "Se abstiene bien = ningún fragmento supera el umbral.",
        "",
        "| Embeddings | Umbral | hit@1 | hit@3 | Responde bien | Se abstiene bien | Exactitud |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    detalle = []
    for nombre, filas in corridas:
        umbrales = [("0.75 (actual)", 0.75)]
        u, _ = elegir_umbral(filas)
        umbrales.append((f"{u:.2f} (calibrado)", u))
        for etiqueta, valor in umbrales:
            r = resumen(filas, valor)
            out.append(f"| {nombre} | {etiqueta} | {r['hit@1']} | {r['hit@3']} | {r['responde bien']} "
                       f"| {r['se abstiene bien']} | {r['exactitud']} |")
        detalle += ["", f"## Detalle: {nombre}, umbral {u:.2f}", "",
                    "| Consulta | Esperado | Top-1 | Similitud | Correcto |", "|---|---|---|---:|:---:|"]
        for q, esp, top in filas:
            detalle.append(f"| {q} | {esp or 'abstenerse'} | {top[0][0][:45]} | {top[0][1]:.3f} "
                           f"| {'sí' if es_correcta(esp, top, u) else '**no**'} |")

    out += ["", "El umbral calibrado se elige sobre este mismo conjunto: es una cota optimista, "
            "no una medición sobre datos nuevos."] + detalle
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:12]))
    print(f"\nEscrito en {args.salida}")


if __name__ == "__main__":
    main()

"""Métricas de precisión, consistencia, errores, latencia y recursos sobre la traza del agente."""

from src.metricas.calculo import (
    acierto_herramienta,
    acierto_seccion,
    codigo_rojo_precision_recall,
    comparar_respuestas,
    consistencia,
    decision_del_turno,
    exactitud_decision,
    frecuencia_errores,
    latencia_llm_sin_espera,
    latencias,
    percentil,
    por_categoria,
    recursos_llm,
)

__all__ = [
    "acierto_herramienta", "acierto_seccion", "codigo_rojo_precision_recall", "comparar_respuestas", "consistencia", "decision_del_turno",
    "exactitud_decision", "frecuencia_errores", "latencia_llm_sin_espera", "latencias", "percentil", "por_categoria", "recursos_llm",
]

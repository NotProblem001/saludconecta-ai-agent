"""Trazabilidad del agente: spans JSONL con PII enmascarada."""

from src.observabilidad.ids import pseudonimizar, session_id_actual
from src.observabilidad.mascara import enmascarar, enmascarar_texto, registrar_nombre
from src.observabilidad.spans import anotar, instrumentar, span

__all__ = ["anotar", "enmascarar", "enmascarar_texto", "instrumentar", "pseudonimizar",
           "registrar_nombre", "session_id_actual", "span"]

"""
Identificadores de trazabilidad: session_id pseudonimizado, trace_id por turno y span_id.
El contexto viaja con `contextvars`, así un span hijo encuentra a su padre sin pasarlo por argumentos.
"""

import contextvars
import hashlib
import os

from typing import Optional

# shortcut: sal por variable de entorno con valor de desarrollo; en producción debe venir de un gestor de secretos
_SAL = os.getenv("OBS_SAL", "saludconecta-ep3-desarrollo")

session_id_actual: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar("session_id", default=None)


def nuevo_id() -> str:
    return os.urandom(8).hex()


def pseudonimizar(valor: str) -> str:
    """Hash con sal: identifica la sesión entre spans sin revelar el paciente ni el id original."""
    return hashlib.sha256(f"{_SAL}:{valor}".encode("utf-8")).hexdigest()[:16]

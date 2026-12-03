"""
Spans al estilo OpenInference: cada operación del agente queda con inicio, fin, duración, estado y atributos.

    with span("buscar_protocolo_rag", "RETRIEVER", k=3) as s:
        ...
        s.atributos["puntaje_top"] = 0.91

Si la operación lanza una excepción, el span se cierra en estado "error" con el tipo de excepción y la
excepción se propaga sin cambios: instrumentar no altera el comportamiento del agente.
"""

import contextvars
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from functools import wraps
from typing import Any, Callable, Dict, Iterator, Optional

from src.observabilidad import exportador
from src.observabilidad.ids import nuevo_id, session_id_actual

TIPOS = {"AGENT", "PLANNER", "LLM", "RETRIEVER", "TOOL", "GUARDRAIL", "MEMORY"}
ESTADOS = {"ok", "error", "degradado", "abstencion"}

ACTIVO = os.getenv("OBS_ACTIVO", "1") != "0"


@dataclass
class Span:
    nombre: str
    tipo: str
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    session_id: Optional[str]
    inicio: float  # epoch; el exportador lo pasa a ISO 8601 fuera del turno
    t0: float = field(repr=False)
    fin: Optional[float] = None
    duracion_ms: Optional[float] = None
    estado: str = "ok"
    error: Optional[str] = None
    atributos: Dict[str, Any] = field(default_factory=dict)

    def como_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if k != "t0"}


_actual: contextvars.ContextVar[Optional[Span]] = contextvars.ContextVar("span_actual", default=None)


class _SpanNulo:
    """Con la instrumentación apagada, el código instrumentado sigue funcionando igual."""
    atributos: Dict[str, Any] = {}
    estado = "ok"


@contextmanager
def span(nombre: str, tipo: str, **atributos: Any) -> Iterator[Span]:
    if not ACTIVO:
        yield _SpanNulo()
        return
    assert tipo in TIPOS, tipo
    padre = _actual.get()
    s = Span(
        nombre=nombre, tipo=tipo,
        trace_id=padre.trace_id if padre else nuevo_id(),
        span_id=nuevo_id(),
        parent_span_id=padre.span_id if padre else None,
        session_id=session_id_actual.get(),
        inicio=time.time(), t0=time.perf_counter(), atributos=dict(atributos),
    )
    token = _actual.set(s)
    try:
        yield s
    except BaseException as e:
        s.estado, s.error = "error", type(e).__name__
        raise
    finally:
        s.duracion_ms = round((time.perf_counter() - s.t0) * 1000, 3)
        s.fin = time.time()
        _actual.reset(token)
        exportador.terminar(s, es_raiz=padre is None)


def actual() -> Optional[Span]:
    return _actual.get()


def anotar(estado: Optional[str] = None, **atributos: Any) -> None:
    """Agrega atributos (y opcionalmente el estado) al span en curso; sin span activo no hace nada."""
    s = _actual.get()
    if s is None:
        return
    s.atributos.update(atributos)
    if estado:
        assert estado in ESTADOS, estado
        s.estado = estado


def instrumentar(nombre: str, tipo: str) -> Callable:
    """Decorador: envuelve la función completa en un span."""
    def decorador(fn: Callable) -> Callable:
        @wraps(fn)
        def envuelta(*args: Any, **kwargs: Any) -> Any:
            with span(nombre, tipo):
                return fn(*args, **kwargs)
        return envuelta
    return decorador

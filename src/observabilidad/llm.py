"""
Envoltorio del LLM: cada llamada es un span LLM con modelo, tokens, costo estimado y reintentos.
Ante 429/503 reintenta con espera exponencial (máximo 5); el resto de los errores se propaga igual que antes.
"""

import threading
import time
from typing import Any, Optional

from src.config import costo_estimado_usd
from src.observabilidad.spans import span

MAX_REINTENTOS_CUOTA = 5
ESPERA_BASE_S = 1.0

_lock = threading.Lock()
LLAMADAS = {"total": 0, "errores_429": 0, "errores_503": 0}


def _codigo_cuota(e: Exception) -> Optional[int]:
    """429 o 503 del proveedor; cualquier otro error no se reintenta aquí."""
    codigo = getattr(e, "status_code", None) or getattr(getattr(e, "response", None), "status_code", None)
    if codigo in (429, 503):
        return codigo
    texto = str(e)
    return next((c for c in (429, 503) if f"Error code: {c}" in texto), None)


def _tokens(respuesta: Any) -> tuple:
    uso = getattr(respuesta, "usage_metadata", None) or {}
    if not uso:
        uso = (getattr(respuesta, "response_metadata", None) or {}).get("token_usage") or {}
        return uso.get("prompt_tokens"), uso.get("completion_tokens")
    return uso.get("input_tokens"), uso.get("output_tokens")


class LLMObservado:
    """Mismo contrato que el modelo envuelto (`invoke` y atributos), con un span por llamada."""

    def __init__(self, llm: Any, espera_base_s: float = ESPERA_BASE_S):
        self.llm = llm
        self.espera_base_s = espera_base_s
        self.modelo = getattr(llm, "model_name", None) or type(llm).__name__

    def invoke(self, messages: Any, *args: Any, **kwargs: Any) -> Any:
        with span("llm.invoke", "LLM", modelo=self.modelo) as s:
            for intento in range(MAX_REINTENTOS_CUOTA + 1):
                with _lock:
                    LLAMADAS["total"] += 1
                try:
                    respuesta = self.llm.invoke(messages, *args, **kwargs)
                    break
                except Exception as e:
                    codigo = _codigo_cuota(e)
                    if codigo is None or intento == MAX_REINTENTOS_CUOTA:
                        raise
                    with _lock:
                        LLAMADAS[f"errores_{codigo}"] += 1
                    s.atributos[f"errores_{codigo}"] = s.atributos.get(f"errores_{codigo}", 0) + 1
                    s.atributos["reintentos"] = intento + 1
                    time.sleep(self.espera_base_s * 2 ** intento)
            tokens_in, tokens_out = _tokens(respuesta)
            s.atributos.update(
                tokens_in=tokens_in, tokens_out=tokens_out,
                costo_usd=costo_estimado_usd(self.modelo, tokens_in, tokens_out),
            )
            return respuesta

    def __getattr__(self, nombre: str) -> Any:
        return getattr(self.llm, nombre)

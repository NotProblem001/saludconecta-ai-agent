"""
Envoltorio del LLM: cada llamada es un span LLM con modelo, tokens, costo estimado y reintentos.
Ante 429/503 reintenta con espera exponencial (máximo 5); el resto de los errores se propaga igual que antes.
"""

import threading
import time
from collections import deque
from typing import Any, Deque, Optional, Tuple

from src.config import MAX_TOKENS_MINUTO, MAX_TOKENS_SESION, costo_estimado_usd
from src.observabilidad.spans import span


class LimiteTokensExcedido(RuntimeError):
    """La sesión superó su presupuesto de tokens por sesión o por minuto."""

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

    def __init__(self, llm: Any, espera_base_s: float = ESPERA_BASE_S,
                 max_tokens_sesion: Optional[int] = None, max_tokens_minuto: Optional[int] = None):
        self.llm = llm
        self.espera_base_s = espera_base_s
        self.modelo = getattr(llm, "model_name", None) or type(llm).__name__
        # Una instancia por agente: los contadores son de la sesión
        self.max_tokens_sesion = max_tokens_sesion or MAX_TOKENS_SESION
        self.max_tokens_minuto = max_tokens_minuto or MAX_TOKENS_MINUTO
        self.tokens_sesion = 0
        self._ventana: Deque[Tuple[float, int]] = deque()

    def _limite_excedido(self) -> Optional[str]:
        ahora = time.time()
        while self._ventana and ahora - self._ventana[0][0] > 60:
            self._ventana.popleft()
        if self.tokens_sesion >= self.max_tokens_sesion:
            return "tokens_por_sesion"
        if sum(t for _, t in self._ventana) >= self.max_tokens_minuto:
            return "tokens_por_minuto"
        return None

    def invoke(self, messages: Any, *args: Any, **kwargs: Any) -> Any:
        limite = self._limite_excedido()
        if limite:
            # No se llama al proveedor: el span queda degradado y quien llama usa su respaldo (reglas o motor local)
            with span("llm.invoke", "LLM", modelo=self.modelo, limite=limite, tokens_sesion=self.tokens_sesion) as s:
                s.estado = "degradado"
            raise LimiteTokensExcedido(limite)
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
            consumidos = (tokens_in or 0) + (tokens_out or 0)
            self.tokens_sesion += consumidos
            self._ventana.append((time.time(), consumidos))
            s.atributos.update(
                tokens_in=tokens_in, tokens_out=tokens_out,
                costo_usd=costo_estimado_usd(self.modelo, tokens_in, tokens_out),
            )
            return respuesta

    def __getattr__(self, nombre: str) -> Any:
        return getattr(self.llm, nombre)

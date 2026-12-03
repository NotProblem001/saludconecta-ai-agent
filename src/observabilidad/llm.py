"""
Envoltorio del LLM: cada llamada es un span LLM con modelo, tokens, costo estimado y reintentos.
Ante 429/503 reintenta con espera exponencial (máximo 5) y baja el ritmo de envío del proceso; si el 429 es por
cuota DIARIA no reintenta: marca LLAMADAS["cuota_diaria"] y falla rápido en adelante. El resto de los errores se
propaga igual que antes.
"""

import re
import threading
import time
from collections import deque
from typing import Any, Deque, Optional, Tuple

from src.config import MAX_TOKENS_MINUTO, MAX_TOKENS_SESION, costo_estimado_usd
from src.observabilidad.spans import span


class LimiteTokensExcedido(RuntimeError):
    """La sesión superó su presupuesto de tokens por sesión o por minuto."""


class CuotaDiariaAgotada(RuntimeError):
    """El proveedor informó la cuota diaria agotada: reintentar no sirve hasta el día siguiente."""

MAX_REINTENTOS_CUOTA = 5
ESPERA_BASE_S = 1.0

_lock = threading.Lock()
# total = intentos (cada reintento cuenta); logicas = invocaciones del agente
LLAMADAS = {"total": 0, "logicas": 0, "errores_429": 0, "errores_503": 0, "cuota_diaria": False}
# Ritmo compartido por el proceso: tras un 429 se separan los envíos para no encadenar más 429
_RITMO = {"intervalo_s": 0.0, "proximo": 0.0}
MAX_INTERVALO_S = 20.0


def _esperar_turno() -> float:
    """Espera el turno de envío del proceso y retorna los segundos esperados."""
    with _lock:
        ahora = time.monotonic()
        espera = max(0.0, _RITMO["proximo"] - ahora)
        _RITMO["proximo"] = max(ahora, _RITMO["proximo"]) + _RITMO["intervalo_s"]
    if espera:
        time.sleep(espera)
    return espera


def _bajar_ritmo(base_s: float) -> None:
    with _lock:
        _RITMO["intervalo_s"] = min(max(_RITMO["intervalo_s"] * 2, base_s), MAX_INTERVALO_S, base_s * 16)


def _recuperar_ritmo() -> None:
    """Cada respuesta exitosa acorta la separación un 10 %; bajo 50 ms se elimina."""
    with _lock:
        _RITMO["intervalo_s"] = _RITMO["intervalo_s"] * 0.9 if _RITMO["intervalo_s"] > 0.05 else 0.0


def _cuota_diaria(e: Exception) -> bool:
    """Solo si el proveedor identifica una cuota diaria (quotaId ...PerDay...). Un texto genérico que menciona
    "per day" no basta: en una corrida real eso cortó por error un 429 que era por minuto."""
    ids = re.findall(r"quotaId\W+([A-Za-z0-9_-]+)", str(e))
    return any("PerDay" in i for i in ids)


def _espera_sugerida(e: Exception) -> float:
    """Segundos que el proveedor pide esperar ("retry in 23s" / retryDelay "23s"); 0 si no lo dice."""
    m = re.search(r"retry(?:Delay)?\D{0,12}?(\d+(?:\.\d+)?)\s*s", str(e), re.IGNORECASE)
    return min(float(m.group(1)), 90.0) if m else 0.0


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
        detalle = uso.get("completion_tokens_details") or {}
        return uso.get("prompt_tokens"), uso.get("completion_tokens"), detalle.get("reasoning_tokens")
    # Con la API compatible de OpenAI, output_tokens ya incluye los de razonamiento (reasoning) si el proveedor los informa
    return uso.get("input_tokens"), uso.get("output_tokens"), (uso.get("output_token_details") or {}).get("reasoning")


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
        self.timeouts = 0  # el orquestador lo compara antes y después del turno para avisar la degradación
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
            if LLAMADAS["cuota_diaria"]:
                s.atributos["cuota_diaria"] = True
                raise CuotaDiariaAgotada("cuota diaria del proveedor agotada")
            with _lock:
                LLAMADAS["logicas"] += 1
            # Un registro por intento HTTP: la latencia solo del modelo = duración del span - esperas
            intentos = s.atributos["intentos"] = []
            s.atributos.update(intento_n=0, espera_backoff_ms=0.0, espera_ritmo_ms=0.0)
            backoff_s = 0.0
            for intento in range(MAX_REINTENTOS_CUOTA + 1):
                registro = {"intento_n": intento + 1, "espera_backoff_ms": round(backoff_s * 1000, 1),
                            "espera_ritmo_ms": round(_esperar_turno() * 1000, 1)}
                intentos.append(registro)
                s.atributos["intento_n"] = intento + 1
                s.atributos["espera_backoff_ms"] = round(s.atributos["espera_backoff_ms"] + registro["espera_backoff_ms"], 1)
                s.atributos["espera_ritmo_ms"] = round(s.atributos["espera_ritmo_ms"] + registro["espera_ritmo_ms"], 1)
                with _lock:
                    LLAMADAS["total"] += 1
                inicio = time.perf_counter()
                try:
                    respuesta = self.llm.invoke(messages, *args, **kwargs)
                    registro["duracion_ms"] = round((time.perf_counter() - inicio) * 1000, 1)
                    _recuperar_ritmo()
                    break
                except Exception as e:
                    registro.update(duracion_ms=round((time.perf_counter() - inicio) * 1000, 1), error=type(e).__name__)
                    codigo = _codigo_cuota(e)
                    if codigo is not None:
                        with _lock:
                            LLAMADAS[f"errores_{codigo}"] += 1
                        s.atributos[f"errores_{codigo}"] = s.atributos.get(f"errores_{codigo}", 0) + 1
                    if codigo == 429 and _cuota_diaria(e):
                        LLAMADAS["cuota_diaria"] = True
                        s.atributos["cuota_diaria"] = True
                        raise CuotaDiariaAgotada("cuota diaria del proveedor agotada") from e
                    if codigo is None or intento == MAX_REINTENTOS_CUOTA:
                        self.timeouts += "Timeout" in type(e).__name__
                        raise
                    s.atributos["reintentos"] = intento + 1
                    _bajar_ritmo(self.espera_base_s)
                    backoff_s = max(self.espera_base_s * 2 ** intento, _espera_sugerida(e))
                    time.sleep(backoff_s)
            tokens_in, tokens_out, tokens_razonamiento = _tokens(respuesta)
            consumidos = (tokens_in or 0) + (tokens_out or 0)
            self.tokens_sesion += consumidos
            self._ventana.append((time.time(), consumidos))
            s.atributos.update(
                tokens_in=tokens_in, tokens_out=tokens_out, tokens_razonamiento=tokens_razonamiento,
                costo_usd=costo_estimado_usd(self.modelo, tokens_in, tokens_out),
            )
            return respuesta

    def __getattr__(self, nombre: str) -> Any:
        return getattr(self.llm, nombre)


def foto_llamadas() -> dict:
    with _lock:
        return dict(LLAMADAS)


def contabilidad_proveedor(antes: dict) -> dict:
    """Llamadas lógicas, intentos HTTP (incluye reintentos y 429) y 429 desde la foto `antes`."""
    ahora = foto_llamadas()
    intentos = ahora["total"] - antes["total"]
    e429 = ahora["errores_429"] - antes["errores_429"]
    return {"llamadas_logicas": ahora["logicas"] - antes["logicas"], "intentos_http": intentos, "errores_429": e429,
            "errores_503": ahora["errores_503"] - antes["errores_503"],
            "tasa_429": round(e429 / intentos, 4) if intentos else 0.0, "cuota_diaria_agotada": ahora["cuota_diaria"]}


def metadatos_llm_real(llm: Any) -> dict:
    """Campos que acompañan cada resultado con LLM real (Free Tier: el costo es equivalente a precio de lista)."""
    return {
        "llm": getattr(llm, "model_name", None) or type(llm).__name__,
        "temperatura": getattr(llm, "temperature", None),
        "semilla": "no garantizada: no se envía semilla al endpoint compatible",
        "nota_consistencia": "medida a temperatura 0,1",
        "tier_usado": "free", "costo_real_usd": 0,
    }

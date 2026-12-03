"""
Exporta spans terminados: JSONL diario en logs/trazas/AAAA-MM-DD.jsonl y, si se pide y está instalado,
OpenTelemetry. Los spans de una traza se acumulan y se escriben juntos al cerrar el span raíz.

El enmascarado y la escritura corren en un hilo aparte para no sumar latencia al turno del paciente.
Ningún dato sale del proceso sin pasar por el enmascarador; `vaciar()` espera a que la cola termine.
"""

import atexit
import json
import logging
import os
import queue
import threading
from collections import defaultdict, deque
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Deque, Dict, List

from src.observabilidad.mascara import enmascarar, enmascarar_texto

logger = logging.getLogger("saludconecta.observabilidad")

_BASE = Path(__file__).resolve().parent.parent.parent
_cola: "queue.Queue" = queue.Queue()
_pendientes: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
_hilo = None
_lock_hilo = threading.Lock()
# Últimos spans en memoria, ya enmascarados: los usa la batería de métricas sin releer archivos
RECIENTES: Deque[Dict[str, Any]] = deque(maxlen=50_000)


def directorio() -> Path:
    return Path(os.getenv("OBS_DIR", str(_BASE / "logs" / "trazas")))


def ruta_del_dia(dia: date = None) -> Path:
    return directorio() / f"{(dia or date.today()).isoformat()}.jsonl"


def terminar(span: Any, es_raiz: bool) -> None:
    global _hilo
    if _hilo is None:
        with _lock_hilo:
            if _hilo is None:
                _hilo = threading.Thread(target=_trabajar, name="exportador-trazas", daemon=True)
                _hilo.start()
    _cola.put((span.como_dict(), es_raiz))


def vaciar() -> None:
    """Bloquea hasta que todos los spans encolados estén enmascarados y escritos."""
    if _hilo is not None:
        _cola.join()


atexit.register(vaciar)


def _enmascarar_span(crudo: Dict[str, Any]) -> Dict[str, Any]:
    # Los campos propios del span (p. ej. "nombre" del span) no son PII por clave: solo se enmascara su texto
    registro = {k: (enmascarar(v) if k == "atributos" else enmascarar_texto(v) if isinstance(v, str) else v)
                for k, v in crudo.items()}
    for campo in ("inicio", "fin"):
        if isinstance(registro.get(campo), float):
            registro[campo] = datetime.fromtimestamp(registro[campo], timezone.utc).isoformat(timespec="milliseconds")
    return registro


def _trabajar() -> None:
    while True:
        crudo, es_raiz = _cola.get()
        try:
            registro = _enmascarar_span(crudo)
            RECIENTES.append(registro)
            _pendientes[registro["trace_id"]].append(registro)
            if es_raiz:
                lote = _pendientes.pop(registro["trace_id"])
                _escribir(lote)
                if os.getenv("OBS_OTEL") == "1":
                    _exportar_otel(lote)
        except Exception as e:  # el exportador nunca debe detener al agente
            logger.warning("Exportador de trazas: %s", e)
        finally:
            _cola.task_done()


def _escribir(lote: List[Dict[str, Any]]) -> None:
    """Una falla de disco no debe cortar la atención: se registra y se sigue."""
    try:
        ruta = ruta_del_dia()
        ruta.parent.mkdir(parents=True, exist_ok=True)
        with open(ruta, "a", encoding="utf-8") as f:
            for registro in lote:
                f.write(json.dumps(registro, ensure_ascii=False, default=str) + "\n")
    except OSError as e:
        logger.warning("No se pudo escribir la traza JSONL: %s", e)


def _exportar_otel(lote: List[Dict[str, Any]]) -> None:
    """Reenvía los spans al proveedor de OpenTelemetry configurado; sin la librería, solo queda el JSONL."""
    try:
        from opentelemetry import trace
    except ImportError:
        logger.info("OpenTelemetry no instalado: se exporta solo JSONL")
        return
    tracer = trace.get_tracer("saludconecta")
    for registro in lote:
        otel = tracer.start_span(registro["nombre"], attributes={
            "openinference.span.kind": registro["tipo"], "saludconecta.trace_id": registro["trace_id"],
            "saludconecta.estado": registro["estado"],
            **{f"saludconecta.{k}": str(v) for k, v in registro["atributos"].items()},
        })
        otel.end()


def purgar(dias: int, hoy: date = None, base: Path = None) -> List[Path]:
    """Elimina los archivos AAAA-MM-DD.jsonl con más de `dias` días de antigüedad. Retorna los eliminados."""
    hoy = hoy or date.today()
    eliminados = []
    for ruta in sorted((base or directorio()).glob("*.jsonl")):
        try:
            dia = date.fromisoformat(ruta.stem)
        except ValueError:
            continue  # solo se tocan archivos con el nombre que escribe este exportador
        if (hoy - dia).days > dias:
            ruta.unlink()
            eliminados.append(ruta)
    return eliminados


def leer(ruta: Path) -> List[Dict[str, Any]]:
    with open(ruta, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]

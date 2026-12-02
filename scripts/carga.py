"""
Prueba de carga: N usuarios concurrentes (hilos), cada uno con su propio agente, sobre la misma BD y el mismo índice.
Mide latencia p50/p95 por turno, tasa de error y RSS máximo del proceso para 1, 5 y 20 usuarios.

LLM: mock determinista (sin clave) o el de OPENAI_API_KEY con --llm real (breve: --turnos-por-usuario bajo).
Uso:
    python scripts/carga.py [--usuarios 1,5,20] [--turnos-por-usuario 6] [--llm mock|real]
"""

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_obs_carga_"))

import logging

logging.disable(logging.WARNING)

import psutil

from scripts.correr_bateria import LLMSimulado, Muestreo
from src.version import version_codigo
from src import config, tools_agenda
import src.agent_orchestrator as orquestador
from src.agent_orchestrator import SaludConectaAgent
from src.metricas import percentil
from src.observabilidad.llm import LLAMADAS, contabilidad_proveedor, foto_llamadas, metadatos_llm_real
from src.tools_agenda import init_database

GUION = [
    "¿Qué preparación necesito para el hemograma?",
    "Necesito una hora de cardiología en Maipú",
    "¿Dónde tienen cobertura?",
    "¿Cómo me preparo para la colonoscopía?",
    "Necesito hora de medicina general en La Florida",
    "¿Cuál es la preparación para un PET-CT?",
]


TOPE = {"intentos": None}  # presupuesto de intentos HTTP con LLM real (None: sin tope)
PARCIAL = {"ruta": None, "lock": threading.Lock()}  # cada turno medido se agrega al terminar; se borra con el JSON final


def usuario(indice: int, turnos: int, directorio: Path, llm):
    agente = SaludConectaAgent(llm=llm, persist_directory=str(directorio / "chroma"))
    if getattr(llm, "model_name", "mock") != "mock":
        agente.llm.espera_base_s = 2.0
    resultados = []
    for t in range(turnos):
        if LLAMADAS["cuota_diaria"] or (TOPE["intentos"] is not None and LLAMADAS["total"] >= TOPE["intentos"]):
            resultados.append((None, "no_medido_cuota_diaria" if LLAMADAS["cuota_diaria"] else "no_medido_presupuesto"))
            continue
        inicio = time.perf_counter()
        try:
            r = agente.process_message(GUION[(indice + t) % len(GUION)])
            error = "degradado" if "no está disponible" in r["response"] or "temporalmente" in r["response"] else None
        except Exception as e:  # una excepción hacia el usuario es justamente lo que se mide
            error = type(e).__name__
        resultados.append(((time.perf_counter() - inicio) * 1000, error))
        if PARCIAL["ruta"]:
            with PARCIAL["lock"], open(PARCIAL["ruta"], "a", encoding="utf-8") as f:
                f.write(json.dumps({"usuario": indice, "turno": t + 1, "latencia_ms": round(resultados[-1][0], 1),
                                    "error": error}) + "\n")
    return resultados


def nivel(n: int, turnos: int, directorio: Path, llm) -> dict:
    antes = foto_llamadas()
    with Muestreo() as m, ThreadPoolExecutor(max_workers=n) as pool:
        inicio = time.perf_counter()
        lotes = list(pool.map(lambda i: usuario(i, turnos, directorio, llm), range(n)))
        total_s = time.perf_counter() - inicio
    no_medidos = [e for ms, e in [x for lote in lotes for x in lote] if ms is None]
    filas = [x for lote in lotes for x in lote if x[0] is not None]
    lat = [ms for ms, _ in filas] or [0.0]
    errores = [e for _, e in filas if e]
    proveedor = contabilidad_proveedor(antes)
    return {
        "usuarios": n, "turnos": len(filas), "duracion_s": round(total_s, 2),
        "turnos_planificados": n * turnos, "turnos_completados": len(filas), "turnos_faltantes": n * turnos - len(filas),
        **({"turnos_no_medidos": {e: no_medidos.count(e) for e in set(no_medidos)}} if no_medidos else {}),
        "proveedor": proveedor,
        # Con 429 la latencia incluye esperas impuestas por la cuota del proveedor, no un límite del agente
        "limitado_por_cuota_proveedor": proveedor["errores_429"] > 0,
        "turnos_por_s": round(len(filas) / total_s, 2),
        "latencia_ms": {"p50": round(percentil(lat, 50), 1), "p95": round(percentil(lat, 95), 1),
                        "max": round(max(lat), 1)},
        "tasa_error": round(len(errores) / len(filas), 4) if filas else None, "errores": dict((e, errores.count(e)) for e in set(errores)),
        "rss_mb_max": round(max(m.rss), 1) if m.rss else None,
        "cpu_pct_media": round(statistics.mean(m.cpu), 1) if m.cpu else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--usuarios", default="1,5,20")
    parser.add_argument("--turnos-por-usuario", type=int, default=6)
    parser.add_argument("--llm", choices=["mock", "real"], default="mock")
    parser.add_argument("--presupuesto", type=int, default=None, help="máximo de intentos HTTP al proveedor real en esta corrida")
    parser.add_argument("--salida", default=None, help="por defecto evidence/metricas/{mock,real}_carga.json")
    args = parser.parse_args()
    args.salida = args.salida or str(RAIZ / "evidence" / "metricas" / f"{args.llm}_carga.json")

    if args.llm == "real" and not config.llm_real_autorizado():
        print("NO MEDIDO: sin OPENAI_API_KEY en .env")
        return 0
    llm = LLMSimulado() if args.llm == "mock" else config.get_llm(timeout=20.0)
    if args.llm == "mock":
        orquestador.get_llm_credentials = lambda: ("mock-token", "")
    inicio_llamadas = foto_llamadas()

    directorio = Path(tempfile.mkdtemp(prefix="saludconecta_carga_"))
    tools_agenda.DB_PATH = directorio / "his.db"
    config.COMPROBANTES_DIR = directorio / "comprobantes"
    init_database(force_reset=True)
    SaludConectaAgent(llm=llm, persist_directory=str(directorio / "chroma"))  # índice y modelo listos antes de medir
    rss_reposo = psutil.Process().memory_info().rss / 2**20
    PARCIAL["ruta"] = Path(args.salida + ".parcial.jsonl")
    PARCIAL["ruta"].parent.mkdir(parents=True, exist_ok=True)
    PARCIAL["ruta"].unlink(missing_ok=True)
    try:
        if args.presupuesto is not None:
            TOPE["intentos"] = LLAMADAS["total"] + args.presupuesto
        niveles = [nivel(int(n), args.turnos_por_usuario, directorio, llm) for n in args.usuarios.split(",")]
    finally:
        shutil.rmtree(directorio, ignore_errors=True)

    base = niveles[0]["latencia_ms"]["p95"]
    degradacion = next((n["usuarios"] for n in niveles if n["turnos"] and (n["tasa_error"] > 0.01 or n["latencia_ms"]["p95"] > 2 * base)), None)
    resultado = {
        "llm": "mock" if args.llm == "mock" else getattr(llm, "model_name", "?"),
        "fecha": datetime.now().isoformat(timespec="seconds"),
        "commit": subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip(), **version_codigo(),
        "embeddings": config.LOCAL_EMBEDDING_MODEL or "léxico de respaldo",
        "etiqueta": "NO COMPARABLE: mock determinista" if args.llm == "mock" else (
            "limitado_por_cuota_proveedor" if any(n["limitado_por_cuota_proveedor"] for n in niveles) else ""),
        **({} if args.llm == "mock" else {**metadatos_llm_real(llm), "proveedor": contabilidad_proveedor(inicio_llamadas)}),
        "rss_mb_reposo": round(rss_reposo, 1),
        "criterio_degradacion": "primer nivel con tasa de error > 1 % o p95 mayor al doble del p95 con 1 usuario",
        "primer_nivel_degradado": degradacion,
        "niveles": niveles,
    }
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    PARCIAL["ruta"].unlink(missing_ok=True)
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

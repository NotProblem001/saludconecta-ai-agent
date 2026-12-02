"""
Mide antes/después las mejoras de escalabilidad (banderas en src/config.py) y guarda evidence/mejoras/.

1. CACHE_SEMANTICA: consultas públicas repetidas y reformuladas, cada una en una sesión nueva.
2. MEMORIA_BACKEND: latencia de las operaciones de memoria con SQLite y con el almacén en proceso.

Uso:
    python scripts/medir_mejoras.py [--llm mock]
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ["OPENROUTER_API_KEY"] = ""
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_obs_mejoras_"))

import logging

logging.disable(logging.WARNING)

from scripts.correr_bateria import LLMSimulado, spans_del_turno
from src import config, tools_agenda
import src.agent_orchestrator as orquestador
from src.agent_orchestrator import SaludConectaAgent
from src.memory import MemoriaEnProceso, MemoriaLargoPlazo
from src.metricas import percentil
from src.tools_agenda import init_database

# Consultas públicas: cada grupo es la misma pregunta escrita de varias formas
GRUPOS = [
    ["¿Cuál es el horario de atención?", "cual es el horario de atencion", "¿Cuál es el horario de atención de la red?"],
    ["¿Dónde tienen cobertura?", "donde tienen cobertura", "¿En qué sedes tienen cobertura?"],
    ["¿Puedo pagar con bono Fonasa?", "puedo pagar con bono fonasa", "¿Se puede pagar con bono Fonasa?"],
    ["¿Atienden los sábados?", "atienden los sabados", "¿Abren los sábados?"],
    ["¿Qué isapres tienen convenio?", "que isapres tienen convenio", "¿Con qué isapres tienen convenio?"],
]
RONDAS = 3


def medir_cache(directorio: Path, activa: bool) -> dict:
    config.CACHE_SEMANTICA = activa
    orquestador._cache = None
    turnos, llamadas_llm, con_cache_path, falsos = [], 0, 0, []
    for _ in range(RONDAS):
        for grupo in GRUPOS:
            for consulta in grupo:
                agente = SaludConectaAgent(llm=LLMSimulado(), persist_directory=str(directorio / "chroma"))
                agente.process_message(consulta)
                raiz, spans = spans_del_turno()
                turnos.append(raiz["duracion_ms"])
                llamadas_llm += sum(1 for s in spans if s["tipo"] == "LLM")
                con_cache_path += any(s["atributos"].get("cache") for s in spans)
                # Falso acierto: la respuesta reutilizada era de una pregunta de otro grupo
                falsos += [(consulta, s["atributos"]["cache_clave"]) for s in spans
                           if s["atributos"].get("cache") == "acierto" and s["atributos"]["cache_clave"] not in grupo]
    cache = orquestador._cache
    return {
        "cache_semantica": activa, "turnos": len(turnos),
        "turnos_que_pasaron_por_la_cache": con_cache_path,
        "aciertos": cache.aciertos if cache else None, "fallos": cache.fallos if cache else None,
        "tasa_aciertos": (cache.aciertos / (cache.aciertos + cache.fallos)) if cache and cache.aciertos + cache.fallos else None,
        "falsos_aciertos": len(falsos), "falsos_aciertos_detalle": falsos,
        "llamadas_llm": llamadas_llm,
        "latencia_turno_ms": {"p50": round(percentil(turnos, 50), 2), "p95": round(percentil(turnos, 95), 2),
                              "media": round(statistics.mean(turnos), 2)},
    }


def medir_memoria(backend, n: int = 300) -> dict:
    m = backend()
    tiempos = {"guardar_preferencia": [], "preferencias": [], "registrar_atencion": [], "atenciones": []}
    for i in range(n):
        for op, llamada in (("guardar_preferencia", lambda: m.guardar_preferencia("PAC-002", "sede", f"s{i}")),
                            ("preferencias", lambda: m.preferencias("PAC-002")),
                            ("registrar_atencion", lambda: m.registrar_atencion("PAC-002", "consulta", f"r{i}")),
                            ("atenciones", lambda: m.atenciones("PAC-002"))):
            t = time.perf_counter()
            llamada()
            tiempos[op].append((time.perf_counter() - t) * 1000)
    return {op: {"p50_ms": round(percentil(v, 50), 4), "p95_ms": round(percentil(v, 95), 4)} for op, v in tiempos.items()}


def main() -> None:
    argparse.ArgumentParser(description=__doc__.split("\n")[1]).parse_args()
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    fecha = datetime.now().isoformat(timespec="seconds")
    orquestador.get_llm_credentials = lambda: ("mock-token", "")
    directorio = Path(tempfile.mkdtemp(prefix="saludconecta_mejoras_"))
    tools_agenda.DB_PATH = directorio / "his.db"
    config.COMPROBANTES_DIR = directorio / "comprobantes"
    init_database(force_reset=True)
    SaludConectaAgent(llm=LLMSimulado(), persist_directory=str(directorio / "chroma"))  # índice y modelo listos

    salida = RAIZ / "evidence" / "mejoras"
    salida.mkdir(parents=True, exist_ok=True)
    cache = {
        "llm": "mock", "fecha": fecha, "commit": commit, "embeddings": config.LOCAL_EMBEDDING_MODEL,
        "etiqueta_latencia_y_costo": "NO COMPARABLE: mock determinista",
        "costo_real": "NO MEDIDO: sin OPENAI_API_KEY en .env",
        "consultas": f"{len(GRUPOS)} preguntas públicas × 3 redacciones × {RONDAS} rondas, cada una en una sesión nueva",
        "umbral_similitud": config.CACHE_SEMANTICA_UMBRAL,
        "antes": medir_cache(directorio, False), "despues": medir_cache(directorio, True),
    }
    (salida / "cache_semantica.json").write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")

    MemoriaEnProceso.vaciar()
    memoria = {"fecha": fecha, "commit": commit, "operaciones_por_metodo": 300,
               "sqlite": medir_memoria(MemoriaLargoPlazo), "proceso": medir_memoria(MemoriaEnProceso)}
    MemoriaEnProceso.vaciar()
    (salida / "memoria_backend.json").write_text(json.dumps(memoria, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"cache": {k: cache[k] for k in ("antes", "despues")}, "memoria": memoria}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

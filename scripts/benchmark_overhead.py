"""
Mide el costo de la instrumentación: el mismo turno con spans activos y apagados, intercalados.

Uso:
    python scripts/benchmark_overhead.py [--repeticiones 30] [--salida evidence/overhead_instrumentacion.txt]
"""

import argparse
import logging
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
logging.disable(logging.WARNING)

_tmp = Path(tempfile.mkdtemp(prefix="saludconecta_bench_"))
os.environ["OBS_DIR"] = str(_tmp / "trazas")

import src.agent_orchestrator as orquestador
from src import config, tools_agenda
from src.agent_orchestrator import SaludConectaAgent
from src.observabilidad import spans
from src.tools_agenda import init_database

MENSAJE = "Necesito una hora de cardiología en Maipú"


def turno(agente: SaludConectaAgent) -> float:
    agente.reset_conversation()
    inicio = time.perf_counter()
    agente.process_message(MENSAJE)
    return (time.perf_counter() - inicio) * 1000


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--repeticiones", type=int, default=30)
    parser.add_argument("--salida")
    args = parser.parse_args()

    orquestador.get_llm_credentials = lambda: ("mock-token", "")
    tools_agenda.DB_PATH = _tmp / "his.db"
    config.COMPROBANTES_DIR = _tmp / "comprobantes"
    init_database(force_reset=True)
    agente = SaludConectaAgent(use_mock_embeddings=True, persist_directory=str(_tmp / "chroma"))
    for _ in range(3):  # calentamiento: índice, conexiones y cachés
        turno(agente)

    con, sin = [], []
    for _ in range(args.repeticiones):
        spans.ACTIVO = True
        con.append(turno(agente))
        spans.ACTIVO = False
        sin.append(turno(agente))
    spans.ACTIVO = True
    shutil.rmtree(_tmp, ignore_errors=True)

    m_con, m_sin = statistics.median(con), statistics.median(sin)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    lineas = [
        f"# benchmark_overhead.py | {datetime.now().isoformat(timespec='seconds')} | commit {commit} | llm: mock",
        f"Turno: '{MENSAJE}' (planificador por reglas, embeddings léxicos, BD temporal), {args.repeticiones} pares intercalados",
        f"Mediana sin spans: {m_sin:.2f} ms | con spans: {m_con:.2f} ms",
        f"Overhead de la mediana: {(m_con - m_sin) / m_sin:.1%}",
        f"Media ± desv. sin spans: {statistics.mean(sin):.2f} ± {statistics.stdev(sin):.2f} ms | "
        f"con spans: {statistics.mean(con):.2f} ± {statistics.stdev(con):.2f} ms",
    ]
    texto = "\n".join(lineas)
    print(texto)
    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(texto + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

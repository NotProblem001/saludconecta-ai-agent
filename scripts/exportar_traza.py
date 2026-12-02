"""
Exporta la traza real de decisiones del planificador a evidence/ en JSON, con PII enmascarada.

Escenarios: PAC-001 en dos sesiones (agendamiento con conflicto y reprogramación al volver)
y PAC-002 con replanificación por falta de cupos. Trabaja sobre una BD temporal.
Cada turno incluye los eventos de decisión y los spans de observabilidad (src/observabilidad) del mismo turno.
Usa el LLM real si hay credenciales configuradas en .env; si no, el planificador por reglas.

Uso:
    python scripts/exportar_traza.py [--embeddings defecto|lexico] [--salida evidence] [--sufijo _final]
"""

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_obs_traza_"))

logging.disable(logging.WARNING)

from src.version import version_codigo
from src import config, tools_agenda
from src.agent_orchestrator import SaludConectaAgent
from src.observabilidad import enmascarar, exportador
from src.observabilidad.llm import contabilidad_proveedor, foto_llamadas, metadatos_llm_real
from src.tools_agenda import init_database

RAIZ = Path(__file__).resolve().parent.parent

INVARIANTES = [
    "1. Solo herramientas registradas",
    "2. Sin RUT, nombre ni teléfono en los argumentos",
    "3. Reserva o reprogramación precedida de solicitar_datos y validar_reglas",
    "4. Cancelación precedida de solicitar_datos",
    "5. Consulta de preparación pasa por el RAG",
    "6. Cada intención incluye su paso clave; elegir_cupo exige búsqueda previa",
    "7. El plan del LLM concuerda con la intención reconocida por las reglas",
]

ESCENARIOS = {
    "pac001": ("PAC-001", [
        ["Necesito un TAC de abdomen con contraste en Maipú", "la cita 26", "confirmo"],
        ["Quiero reprogramar mi cita", "la cita 27", "confirmo"],
    ]),
    "replanificacion": ("PAC-002", [
        ["Necesito una hora de cardiología en Maipú", "la cita 1"],
    ]),
}


def modo_llm(agente: SaludConectaAgent) -> str:
    if not agente.llm:
        return "mock"
    _, base_url = config.get_llm_credentials()
    return f"{getattr(agente.llm, 'model_name', '?')} vía {base_url}"


def spans_del_ultimo_turno():
    exportador.vaciar()
    raiz = next(s for s in reversed(exportador.RECIENTES) if s["parent_span_id"] is None and s["nombre"] == "turno")
    return [s for s in exportador.RECIENTES if s["trace_id"] == raiz["trace_id"]]


def ejecutar(paciente: str, sesiones, directorio: Path, lexico: bool):
    tools_agenda.DB_PATH = directorio / "his.db"
    init_database(force_reset=True)
    salida, modo, embeddings = [], None, None
    for mensajes in sesiones:
        # Un agente nuevo por sesión: la memoria de corto plazo empieza vacía y la de largo plazo persiste
        agente = SaludConectaAgent(use_mock_embeddings=lexico, paciente_id=paciente,
                                   persist_directory=str(directorio / "chroma"))
        if agente.llm is not None and config.llm_real_autorizado():
            # Mismo timeout de medición que la batería (20 s; la app usa 8 s)
            agente.llm = config.get_llm(temperature=0.1, max_tokens=600, timeout=20.0)
            agente.llm.espera_base_s = 2.0
        modo = modo or modo_llm(agente)
        embeddings = getattr(agente.rag_engine.embeddings, "model_name", "léxico de respaldo")
        recordatorio = agente.iniciar_sesion(paciente)
        turnos = []
        for mensaje in mensajes:
            r = agente.process_message(mensaje)
            plan = r["plan"] or {}
            turnos.append({
                "mensaje": r["sanitized_input"],
                "respuesta": r["response"],
                "codigo_rojo": r["bypass_activated"],
                "grounding_found": r["grounding_found"],
                "plan": {
                    "origen": plan.get("origen"), "version": plan.get("version"), "intencion": plan.get("intencion"),
                    "pasos": [{"herramienta": p["herramienta"], "estado": p.get("estado")} for p in plan.get("pasos", [])],
                } if plan else None,
                "eventos": [{k: v for k, v in e.items() if k != "ts"} for e in r["traza"]],
                "spans": spans_del_ultimo_turno(),
            })
        salida.append({"session_id": agente.traza.session_id, "recordatorio_inicial": recordatorio or "",
                       "turnos": turnos})
    return modo, embeddings, salida


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--embeddings", choices=["defecto", "lexico"], default="defecto",
                        help="defecto: el modelo de src/config.py; lexico: respaldo sin descarga")
    parser.add_argument("--salida", default=str(RAIZ / "evidence"))
    parser.add_argument("--sufijo", default="", help="se agrega al nombre de archivo (p. ej. _final) para no sobrescribir")
    args = parser.parse_args()

    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    directorio = Path(tempfile.mkdtemp(prefix="saludconecta_traza_"))
    config.COMPROBANTES_DIR = directorio / "comprobantes"
    try:
        for clave, (paciente, sesiones) in ESCENARIOS.items():
            antes = foto_llamadas()
            modo, embeddings, datos = ejecutar(paciente, sesiones, directorio, args.embeddings == "lexico")
            real = modo != "mock" and config.llm_real_autorizado()
            documento = {
                "generado": datetime.now().isoformat(timespec="seconds"),
                "commit": commit, **version_codigo(),
                **({**metadatos_llm_real(config.get_llm(temperature=0.1)), "proveedor": contabilidad_proveedor(antes)} if real else {}),
                "llm": modo,
                "embeddings": embeddings,
                "paciente": paciente,
                "invariantes_aplicadas_a_todo_plan": INVARIANTES,
                "pii": "Todo el documento pasa por src/observabilidad/mascara.py antes de escribirse",
                "sesiones": datos,
            }
            ruta = Path(args.salida) / f"traza_planificador_{clave}{args.sufijo}.json"
            ruta.parent.mkdir(parents=True, exist_ok=True)
            # Los spans ya pasaron por el enmascarador central al exportarse; enmascarar() de nuevo borraría su
            # campo "nombre" (clave sensible para pacientes) y la traza perdería el nombre de cada span
            spans = [[t.pop("spans") for t in s["turnos"]] for s in datos]
            documento = enmascarar(documento)
            for sesion, lista in zip(documento["sesiones"], spans):
                for turno, sp in zip(sesion["turnos"], lista):
                    turno["spans"] = sp
            ruta.write_text(json.dumps(documento, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"{ruta} | llm: {modo} | embeddings: {embeddings} | {sum(len(s['turnos']) for s in datos)} turnos")
    finally:
        shutil.rmtree(directorio, ignore_errors=True)


if __name__ == "__main__":
    main()

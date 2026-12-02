"""
Exporta la traza real de decisiones del planificador a evidence/ en JSON, con PII enmascarada.

Escenarios: PAC-001 en dos sesiones (agendamiento con conflicto y reprogramación al volver)
y PAC-002 con replanificación por falta de cupos. Trabaja sobre una BD temporal.
Usa el LLM real si hay credenciales configuradas (OPENAI_API_KEY u otro proveedor de .env); si no, el planificador por reglas.

Uso:
    python scripts/exportar_traza.py [--salida evidence]
"""

import argparse
import csv
import json
import logging
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.disable(logging.WARNING)

from src import config, tools_agenda
from src.agent_orchestrator import SaludConectaAgent
from src.security_guardrails import PIIAnonymizer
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


def enmascarar(texto: str, nombres) -> str:
    """Quita RUT, teléfonos y correos con el anonimizador del agente, y los nombres de la ficha."""
    texto = PIIAnonymizer().anonymize(texto or "").sanitized_text
    for nombre in nombres:
        texto = texto.replace(nombre, "[NOMBRE_PROTEGIDO]").replace(nombre.split()[0], "[NOMBRE_PROTEGIDO]")
    return texto


def modo_llm(agente: SaludConectaAgent) -> str:
    if not agente.llm:
        return "mock: sin credenciales, planificador por reglas"
    _, base_url = config.get_llm_credentials()
    return f"real: {getattr(agente.llm, 'model_name', '?')} vía {base_url}"


def ejecutar(paciente: str, sesiones, directorio: Path, nombres):
    tools_agenda.DB_PATH = directorio / "his.db"
    init_database(force_reset=True)
    salida, modo = [], None
    for mensajes in sesiones:
        # Un agente nuevo por sesión: la memoria de corto plazo empieza vacía y la de largo plazo persiste
        agente = SaludConectaAgent(use_mock_embeddings=True, paciente_id=paciente, persist_directory=str(directorio / "chroma"))
        modo = modo or modo_llm(agente)
        recordatorio = agente.iniciar_sesion(paciente)
        turnos = []
        for mensaje in mensajes:
            r = agente.process_message(mensaje)
            plan = r["plan"] or {}
            turnos.append({
                "mensaje": enmascarar(r["sanitized_input"], nombres),
                "respuesta": enmascarar(r["response"], nombres),
                "codigo_rojo": r["bypass_activated"],
                "grounding_found": r["grounding_found"],
                "plan": {
                    "origen": plan.get("origen"), "version": plan.get("version"), "intencion": plan.get("intencion"),
                    "pasos": [{"herramienta": p["herramienta"], "estado": p.get("estado")} for p in plan.get("pasos", [])],
                } if plan else None,
                "eventos": [
                    {k: (enmascarar(v, nombres) if isinstance(v, str) else v) for k, v in e.items() if k != "ts"}
                    for e in r["traza"]
                ],
            })
        salida.append({"session_id": agente.traza.session_id, "recordatorio_inicial": enmascarar(recordatorio or "", nombres),
                       "turnos": turnos})
    return modo, salida


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--salida", default=str(RAIZ / "evidence"))
    args = parser.parse_args()

    with open(config.PACIENTES_CSV_PATH, encoding="utf-8") as f:
        nombres = [fila["nombre"] for fila in csv.DictReader(f)]
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()

    directorio = Path(tempfile.mkdtemp(prefix="saludconecta_traza_"))
    config.COMPROBANTES_DIR = directorio / "comprobantes"
    try:
        for clave, (paciente, sesiones) in ESCENARIOS.items():
            modo, datos = ejecutar(paciente, sesiones, directorio, nombres)
            documento = {
                "generado": datetime.now().isoformat(timespec="seconds"),
                "commit": commit,
                "modo_llm": modo,
                "paciente": paciente,
                "invariantes_aplicadas_a_todo_plan": INVARIANTES,
                "pii": "RUT, teléfono, correo y nombre enmascarados; los argumentos de la traza ya excluyen campos personales",
                "sesiones": datos,
            }
            ruta = Path(args.salida) / f"traza_planificador_{clave}.json"
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(json.dumps(documento, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"{ruta} | {modo} | {sum(len(s['turnos']) for s in datos)} turnos")
    finally:
        shutil.rmtree(directorio, ignore_errors=True)


if __name__ == "__main__":
    main()

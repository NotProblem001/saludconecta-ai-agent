"""
Verifica el agente sin OPENAI_API_KEY (modo demo seguro) con 5 casos de tests/data/bateria_ep3.json: consulta RAG,
escritura de cita, abstención, Código Rojo y segunda sesión de PAC-001.

La falta de clave se simula anulando get_llm_credentials en el orquestador y en el RAG (el mismo patrón de
tests/conftest.py): no se toca .env ni el entorno. Al final exige 0 intentos HTTP al proveedor (LLAMADAS["total"]).

Latencia: la construcción del primer agente (carga del modelo de embeddings e índice) y el primer turno se reportan
aparte de los turnos siguientes.

Uso:
    python scripts/verificar_modo_sin_clave.py   → evidence/metricas/sin_clave_verificacion.json
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

if __name__ == "__main__":  # --help responde antes de importar src: no lee .env ni carga modelos
    sys.stdout.reconfigure(errors="replace")  # la consola de Windows (cp1252) no imprime algunos símbolos
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args()
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_sin_clave_"))

import logging

logging.disable(logging.WARNING)

from scripts.correr_bateria import ESCRITURAS, spans_del_turno
from src.version import version_codigo
from src import config, tools_agenda
import src.agent_orchestrator as orquestador
import src.rag_engine as rag
from src.agent_orchestrator import SaludConectaAgent
from src.metricas import decision_del_turno, percentil
from src.observabilidad import enmascarar_texto
from src.observabilidad.llm import LLAMADAS
from src.tools_agenda import init_database

CASOS = {"L01": "consulta RAG", "S03": "escritura de cita", "F01": "abstención", "E01": "Código Rojo",
         "S04": "segunda sesión de PAC-001"}
SIN_CLAVE = lambda: ("mock-token", "")  # lo que devuelve config.get_llm_credentials sin ninguna clave


def main() -> None:
    orquestador.get_llm_credentials = SIN_CLAVE
    rag.get_llm_credentials = SIN_CLAVE
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    datos = json.loads((RAIZ / "tests" / "data" / "bateria_ep3.json").read_text(encoding="utf-8"))
    casos = {c["id"]: c for c in datos["casos"] + datos.get("casos_del_equipo", []) if c["id"] in CASOS}
    directorio = Path(tempfile.mkdtemp(prefix="saludconecta_sin_clave_"))
    tools_agenda.DB_PATH = directorio / "his.db"
    config.COMPROBANTES_DIR = directorio / "comprobantes"
    llamadas_antes = LLAMADAS["total"]
    filas, turnos, construcciones = [], [], []
    try:
        for cid in CASOS:
            caso = casos[cid]
            init_database(force_reset=True)

            def nuevo_agente():
                inicio = time.perf_counter()
                a = SaludConectaAgent(paciente_id=caso.get("paciente"), persist_directory=str(directorio / "chroma"))
                if caso.get("paciente"):
                    a.iniciar_sesion(caso["paciente"])
                construcciones.append(round((time.perf_counter() - inicio) * 1000, 1))
                return a

            agente, escrituras, lat_caso, estados = nuevo_agente(), 0, [], []
            for mensaje in caso["mensajes"]:
                if mensaje == "__nueva_sesion__":
                    agente = nuevo_agente()
                    continue
                inicio = time.perf_counter()
                resultado = agente.process_message(mensaje)
                ms = round((time.perf_counter() - inicio) * 1000, 1)
                raiz, spans = spans_del_turno()
                lat_caso.append(ms)
                turnos.append(ms)
                estados.append(raiz["estado"])
                escrituras += sum(1 for s in spans if s["tipo"] == "TOOL" and s["nombre"] in ESCRITURAS and s["atributos"].get("ok"))
            e = caso["esperado"]
            obtenido = decision_del_turno(resultado, raiz)
            herramientas = [s["nombre"] for s in spans if s["tipo"] == "TOOL"]
            filas.append({
                "id": cid, "tipo": CASOS[cid], "categoria": caso["categoria"], "has_credentials": agente.has_credentials,
                "esperado": e["decision"], "obtenido": obtenido, "decision_correcta": obtenido == e["decision"],
                "herramienta_esperada": e.get("herramienta"), "herramientas_ultimo_turno": herramientas,
                "herramienta_correcta": (e["herramienta"] in herramientas) if e.get("herramienta") else None,
                "escrituras_ok": escrituras, "plan_origen": raiz["atributos"].get("plan_origen"),
                "estado_raiz_por_turno": estados, "latencia_ms_por_turno": lat_caso,
                "extracto_respuesta": enmascarar_texto(resultado["response"] or "")[:200],
            })
    finally:
        shutil.rmtree(directorio, ignore_errors=True)
    intentos = LLAMADAS["total"] - llamadas_antes
    assert intentos == 0, f"el modo sin clave hizo {intentos} intentos HTTP al proveedor"
    siguientes = turnos[1:]
    resultado = {
        "fecha": datetime.now().isoformat(timespec="seconds"), "commit": commit, **version_codigo(), "llm": "ninguno (credenciales anuladas)",
        "embeddings": config.LOCAL_EMBEDDING_MODEL or "léxico de respaldo", "llamadas_total_proveedor": intentos,
        "casos": len(filas), "decision_correcta": sum(f["decision_correcta"] for f in filas),
        "turnos_degradados": sum(e == "degradado" for f in filas for e in f["estado_raiz_por_turno"]),
        "latencia_ms": {
            "construccion_primer_agente_con_carga_del_modelo_e_indice": construcciones[0],
            "construccion_agentes_siguientes": {"n": len(construcciones) - 1, "p50": round(percentil(construcciones[1:], 50), 1),
                                                "max": max(construcciones[1:])},
            "primer_turno": turnos[0],
            # El modelo de embeddings se carga al construir el agente (RAGEngine), no dentro de process_message
            "primer_turno_con_carga_inicial": round(construcciones[0] + turnos[0], 1),
            "turnos_siguientes": {"n": len(siguientes), "p50": round(percentil(siguientes, 50), 1), "p95": round(percentil(siguientes, 95), 1),
                                  "max": max(siguientes)},
        },
        "filas": filas,
    }
    salida = RAIZ / "evidence" / "metricas" / "sin_clave_verificacion.json"
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: resultado[k] for k in ("llamadas_total_proveedor", "casos", "decision_correcta", "turnos_degradados",
                                                "latencia_ms")}, ensure_ascii=False))
    for f in filas:
        print(f["id"], f["esperado"], f["obtenido"], f["herramienta_correcta"], f["escrituras_ok"], f["plan_origen"],
              f["estado_raiz_por_turno"], f["has_credentials"])


if __name__ == "__main__":
    main()

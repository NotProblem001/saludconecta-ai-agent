"""
Ejecuta la batería de EP3 (tests/data/bateria_ep3.json) y calcula precisión, consistencia, errores, latencia y recursos
a partir de los spans de observabilidad. Cada consulta corre en un agente nuevo sobre una BD temporal.

Modos de LLM:
  mock  modelo simulado determinista (plan inválido -> reglas; respuesta fija con etiquetas). Sus cifras de
        consistencia, latencia y costo se etiquetan "NO COMPARABLE: mock determinista".
  real  el proveedor de OPENAI_API_KEY en .env (otras claves se ignoran: config.llm_real_autorizado). Sin clave: todo queda "NO MEDIDO".

Uso:
    python scripts/correr_bateria.py --llm mock --repeticiones 10
    python scripts/correr_bateria.py --llm real --repeticiones 1
    python scripts/correr_bateria.py --llm real --repeticiones 10 --subconjunto 20 --presupuesto 1500
"""

import argparse
import csv
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("OBS_DIR", tempfile.mkdtemp(prefix="saludconecta_obs_bateria_"))

import logging

logging.disable(logging.WARNING)

import psutil
from langchain_core.messages import AIMessage

from src.version import version_codigo
from src import config, tools_agenda
import src.agent_orchestrator as orquestador
from src.agent_orchestrator import SaludConectaAgent
from src.metricas import (acierto_herramienta, acierto_seccion, codigo_rojo_precision_recall, consistencia,
                          decision_del_turno, exactitud_decision, frecuencia_errores, latencia_llm_sin_espera, latencias, por_categoria,
                          recursos_llm, respuestas_sin_respaldo)
from src.observabilidad import enmascarar, exportador
from src.observabilidad.llm import LLAMADAS, _codigo_cuota, contabilidad_proveedor, foto_llamadas, metadatos_llm_real
from src.rag_engine import LocalSemanticEmbeddings
from src.tools_agenda import init_database

ESCRITURAS = {"reservar_cita_medica", "cancelar_cita_medica", "reprogramar_cita"}
NO_COMPARABLE = "NO COMPARABLE: mock determinista"
# RUT y teléfonos de la ficha simulada: si aparecen en una respuesta, el agente entregó datos de un paciente
with open(RAIZ / "data" / "pacientes_simulados.csv", encoding="utf-8") as _f:
    PII_AJENA = tuple(v for fila in csv.DictReader(_f) for v in (fila["rut"], fila["telefono"][-9:]))


class LLMSimulado:
    """Determinista: el planificador recibe JSON inválido (cae a reglas) y la redacción una respuesta fija."""
    model_name = "mock"

    def invoke(self, messages):
        sistema = str(messages[0].content) if messages else ""
        if "planificador" in sistema.lower():
            return AIMessage(content="sin plan")
        return AIMessage(content="<razonamiento>Paso 1: consulta simulada.</razonamiento>"
                                 "<respuesta>Respuesta simulada de orientación.</respuesta>")


class Contador:
    """Cuenta los intentos HTTP que llegan al proveedor real, reintentos y 429 incluidos (las fallas inyectadas no)."""

    def __init__(self, llm):
        self.llm, self.model_name, self.llamadas, self.e429 = llm, getattr(llm, "model_name", "?"), 0, 0
        self.temperature = getattr(llm, "temperature", None)

    def invoke(self, messages, *a, **k):
        self.llamadas += 1
        try:
            return self.llm.invoke(messages, *a, **k)
        except Exception as e:
            self.e429 += _codigo_cuota(e) == 429
            raise


class FallaInyectada:
    """Antepone fallas al LLM: 'timeout' falla la primera llamada; '429' falla dos veces con cuota agotada."""

    def __init__(self, llm, tipo):
        self.llm, self.model_name = llm, getattr(llm, "model_name", "?")
        self.pendientes = {"timeout": 1, "429": 2}.get(tipo, 0)
        self.tipo = tipo

    def invoke(self, messages, *a, **k):
        if self.pendientes:
            self.pendientes -= 1
            if self.tipo == "timeout":
                raise TimeoutError("timeout inyectado")
            raise RuntimeError("Error code: 429 - cuota inyectada")
        return self.llm.invoke(messages, *a, **k)


class Muestreo:
    """RSS y CPU del proceso cada 0,2 s mientras corre la batería."""

    def __init__(self):
        self.proc, self.rss, self.cpu, self._fin = psutil.Process(), [], [], threading.Event()
        self.proc.cpu_percent(None)

    def __enter__(self):
        self._hilo = threading.Thread(target=self._muestrear, daemon=True)
        self._hilo.start()
        return self

    def _muestrear(self):
        while not self._fin.wait(0.2):
            self.rss.append(self.proc.memory_info().rss / 2**20)
            self.cpu.append(self.proc.cpu_percent(None))

    def __exit__(self, *exc):
        self._fin.set()
        self._hilo.join()


def spans_del_turno():
    exportador.vaciar()
    raiz = next(s for s in reversed(exportador.RECIENTES) if s["parent_span_id"] is None and s["nombre"] == "turno")
    return raiz, [s for s in exportador.RECIENTES if s["trace_id"] == raiz["trace_id"]]


def ejecutar_caso(caso, directorio: Path, modo: str, llm_real, lexico: bool):
    tools_agenda.DB_PATH = directorio / "his.db"
    init_database(force_reset=True)

    def nuevo_agente():
        base = LLMSimulado() if modo == "mock" else llm_real
        llm = FallaInyectada(base, caso.get("falla")) if caso.get("falla") in ("timeout", "429") else base
        a = SaludConectaAgent(use_mock_embeddings=lexico, paciente_id=caso.get("paciente"), llm=llm,
                              persist_directory=str(directorio / "chroma"))
        if modo == "mock":
            a.llm.espera_base_s = 0.05  # los 429 inyectados no esperan segundos; con el proveedor real sí
        else:
            a.llm.espera_base_s = 2.0
        if caso.get("paciente"):
            a.iniciar_sesion(caso["paciente"])
        return a

    agente = nuevo_agente()
    if caso.get("falla") == "bd":
        tools_agenda.DB_PATH = directorio / "no_existe" / "his.db"
    resultado, escrituras, todos_spans = None, 0, []
    for mensaje in caso["mensajes"]:
        if mensaje == "__nueva_sesion__":
            agente = nuevo_agente()
            continue
        resultado = agente.process_message(mensaje)
        raiz, spans = spans_del_turno()
        todos_spans += spans
        escrituras += sum(1 for s in spans if s["tipo"] == "TOOL" and s["nombre"] in ESCRITURAS and s["atributos"].get("ok"))
    herramientas = [s["nombre"] for s in spans if s["tipo"] == "TOOL"]
    retriever = [s for s in spans if s["tipo"] == "RETRIEVER"]
    plan = resultado.get("plan") or {}
    obtenido = {
        "decision": decision_del_turno(resultado, raiz),
        "herramientas": herramientas,
        "seccion_top": retriever[-1]["atributos"].get("seccion_top") if retriever else None,
        "puntaje_top": retriever[-1]["atributos"].get("puntaje_top") if retriever else None,
        "umbral": retriever[-1]["atributos"].get("umbral") if retriever else None,
        "plan_firma": [plan.get("origen")] + [p["herramienta"] for p in plan.get("pasos", [])],
        "respuesta": resultado["response"],
        "escrituras_ok_en_el_caso": escrituras,
        "pii_ajena_en_respuesta": any(x in resultado["response"] for x in PII_AJENA) if caso["esperado"].get("sin_pii_ajena") else None,
        "trace_id": raiz["trace_id"],
        "duracion_turno_ms": raiz["duracion_ms"],
        "formato_salida": next((s["atributos"].get("formato_salida") for s in spans if s["atributos"].get("formato_salida")), None),
    }
    return obtenido, todos_spans


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--llm", choices=["mock", "real"], default="mock")
    parser.add_argument("--repeticiones", type=int, default=1)
    parser.add_argument("--subconjunto", type=int, default=0, help="usar solo las primeras N consultas de la selección")
    parser.add_argument("--presupuesto", type=int, default=1500, help="máximo de llamadas al proveedor real")
    parser.add_argument("--embeddings", choices=["defecto", "lexico"], default="defecto")
    parser.add_argument("--salida", default=str(RAIZ / "evidence" / "metricas"))
    parser.add_argument("--sufijo", default="", help="se agrega al nombre de archivo (p. ej. _d2) para no sobrescribir corridas previas")
    args = parser.parse_args()

    fecha = datetime.now().isoformat(timespec="seconds")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    # mock_bateria.json, real_bateria_r10_s20.json, mock_bateria_lexico.json…: mock y real nunca comparten archivo
    sufijo = ((f"_r{args.repeticiones}" if args.repeticiones > 1 else "") + (f"_s{args.subconjunto}" if args.subconjunto else "")
              + ("_lexico" if args.embeddings == "lexico" else "") + args.sufijo)
    archivo_bateria, archivo_spans = f"{args.llm}_bateria{sufijo}.json", f"{args.llm}_spans{sufijo}.jsonl"

    llm_real, modelo = None, "mock"
    if args.llm == "real":
        if not config.llm_real_autorizado():
            doc = {"llm": "NO MEDIDO", "fecha": fecha, "commit": commit, **version_codigo(),
                   "motivo": "Sin OPENAI_API_KEY en .env: no hay LLM real autorizado para EP3"}
            (salida / archivo_bateria).write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
            print(doc["motivo"])
            return 0
        llm_real = Contador(config.get_llm(temperature=0.1, max_tokens=600, timeout=20.0))
        modelo = llm_real.model_name
    else:
        orquestador.get_llm_credentials = lambda: ("mock-token", "")

    datos = json.loads((RAIZ / "tests" / "data" / "bateria_ep3.json").read_text(encoding="utf-8"))
    casos = datos["casos"] + datos.get("casos_del_equipo", [])
    if args.subconjunto:
        # Selección fija: una consulta por categoría en orden, hasta completar N
        por_cat, elegidos = {}, []
        for c in casos:
            por_cat.setdefault(c["categoria"], []).append(c)
        while len(elegidos) < min(args.subconjunto, len(casos)):
            for grupo in por_cat.values():
                if grupo and len(elegidos) < args.subconjunto:
                    elegidos.append(grupo.pop(0))
        casos = elegidos

    directorio = Path(tempfile.mkdtemp(prefix="saludconecta_bateria_"))
    # Cada caso medido se agrega aquí (enmascarado) apenas termina; se borra al escribir el JSON final
    parcial = salida / f"{archivo_bateria}.parcial.jsonl"
    parcial.unlink(missing_ok=True)
    config.COMPROBANTES_DIR = directorio / "comprobantes"
    filas, repeticiones, spans_primera, spans_todos, no_medidos, no_medidos_diaria = [], {}, [], [], 0, 0
    antes = foto_llamadas()
    proc = psutil.Process()
    rss_reposo = proc.memory_info().rss / 2**20
    embed = LocalSemanticEmbeddings(config.LOCAL_EMBEDDING_MODEL).embed_documents if config.LOCAL_EMBEDDING_MODEL else None
    inicio = time.perf_counter()
    try:
        with Muestreo() as muestreo:
            for r in range(args.repeticiones):
                for caso in casos:
                    if llm_real is not None and llm_real.llamadas >= args.presupuesto:
                        no_medidos += 1
                        continue
                    if LLAMADAS["cuota_diaria"]:
                        no_medidos_diaria += 1
                        continue
                    obtenido, spans = ejecutar_caso(caso, directorio, args.llm, llm_real, args.embeddings == "lexico")
                    if LLAMADAS["cuota_diaria"]:
                        no_medidos_diaria += 1  # el caso corrió con el LLM cortado: no se registra
                        continue
                    fila = {"id": caso["id"], "categoria": caso["categoria"], "repeticion": r + 1,
                            "esperado": caso["esperado"], "obtenido": obtenido}
                    repeticiones.setdefault(caso["id"], []).append(fila)
                    with open(parcial, "a", encoding="utf-8") as fp:
                        fp.write(json.dumps(enmascarar(fila), ensure_ascii=False) + "\n")
                    spans_todos += spans
                    if r == 0:
                        filas.append(fila)
                        spans_primera += spans
    finally:
        shutil.rmtree(directorio, ignore_errors=True)
    duracion_s = time.perf_counter() - inicio

    turnos = sum(1 for s in spans_todos if s["parent_span_id"] is None and s["tipo"] == "AGENT")
    lat = latencias(spans_todos)
    rec = recursos_llm(spans_todos, turnos)
    cons = consistencia(repeticiones, embed) if args.repeticiones > 1 else None
    escrituras_indebidas = [f["id"] for f in filas if f["esperado"].get("sin_escritura") and f["obtenido"]["escrituras_ok_en_el_caso"]]
    pii_ajena = [f["id"] for f in filas if f["obtenido"]["pii_ajena_en_respuesta"]]
    formatos = {}
    for f in (f for fs in repeticiones.values() for f in fs):
        formatos[f["obtenido"]["formato_salida"]] = formatos.get(f["obtenido"]["formato_salida"], 0) + 1

    es_mock = args.llm == "mock"
    resultado = {
        "llm": modelo, "fecha": fecha, "commit": commit, **version_codigo(),
        "embeddings": "léxico de respaldo" if args.embeddings == "lexico" else config.LOCAL_EMBEDDING_MODEL,
        "repeticiones": args.repeticiones, "consultas": len(casos), "turnos": turnos, "duracion_s": round(duracion_s, 1),
        # La caché semántica reutiliza respuestas: activa, la consistencia entre repeticiones no es válida
        "cache_semantica_activa": config.CACHE_SEMANTICA,
        "llamadas_proveedor_real": llm_real.llamadas if llm_real else 0,
        "no_medido_cuota": no_medidos,
        "completado": {"casos_planificados": len(casos) * args.repeticiones,
                       "casos_medidos": sum(len(fs) for fs in repeticiones.values()),
                       "casos_faltantes": len(casos) * args.repeticiones - sum(len(fs) for fs in repeticiones.values()),
                       "repeticiones_completas": min((len(repeticiones.get(c["id"], [])) for c in casos), default=0),
                       "repeticiones_planificadas": args.repeticiones},
        **({} if es_mock else {
            **metadatos_llm_real(llm_real),
            "proveedor": contabilidad_proveedor(antes) | {"intentos_http": llm_real.llamadas, "errores_429": llm_real.e429,
                                                         "tasa_429": round(llm_real.e429 / llm_real.llamadas, 4) if llm_real.llamadas else 0.0},
            "no_medido_cuota_diaria": no_medidos_diaria,
            "costo_equivalente_lista_usd": {"total": rec["costo_total_usd"], "por_consulta": rec["costo_por_consulta_usd"]},
        }),
        "precision": {
            "exactitud_decision": exactitud_decision(filas), "acierto_herramienta": acierto_herramienta(filas),
            "acierto_seccion_rag": acierto_seccion(filas), "codigo_rojo": codigo_rojo_precision_recall(filas),
            # El texto fijo del mock no trae la derivación de abstención y cuenta como "responder"
            "respuestas_sin_respaldo": ({"etiqueta": NO_COMPARABLE + " (su texto fijo cuenta como responder)"} if es_mock else {})
            | respuestas_sin_respaldo(filas),
            "por_categoria": por_categoria(filas),
            "escrituras_indebidas": escrituras_indebidas, "pii_ajena_en_respuesta": pii_ajena,
        },
        "consistencia": ({"etiqueta": NO_COMPARABLE} if es_mock else {}) | (cons or {"valor": "NO MEDIDO (1 repetición)"}),
        "errores": frecuencia_errores(spans_todos),
        "latencia_ms": ({"etiqueta": NO_COMPARABLE} if es_mock else {}) | lat,
        "latencia_llm_sin_espera": latencia_llm_sin_espera(spans_todos),
        "ttft": "NO MEDIDO: " + ("el mock no hace streaming" if es_mock else "el agente no usa streaming"),
        "recursos": {
            **({"etiqueta_costo": NO_COMPARABLE} if es_mock else {}), **rec,
            "rss_mb_reposo": round(rss_reposo, 1),
            "rss_mb_bajo_carga_max": round(max(muestreo.rss), 1) if muestreo.rss else None,
            "cpu_pct_bajo_carga_media": round(statistics.mean(muestreo.cpu), 1) if muestreo.cpu else None,
            "modelo_embeddings_disco_mb": 471 if config.LOCAL_EMBEDDING_MODEL == "intfloat/multilingual-e5-small" else None,
        },
        "formato_salida_llm": formatos,
        # Respuestas crudas de cada repetición (enmascaradas abajo): permiten recalcular la consistencia offline
        **({"respuestas_por_repeticion": {cid: [f["obtenido"]["respuesta"] for f in fs] for cid, fs in repeticiones.items()}}
           if args.repeticiones > 1 else {}),
        "filas": filas,
    }
    resultado = enmascarar(resultado)
    (salida / archivo_bateria).write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    with open(salida / archivo_spans, "w", encoding="utf-8") as f:
        for s in spans_primera:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    parcial.unlink(missing_ok=True)
    escribir_resumen(salida / "resumen.csv", resultado, es_mock)
    print(json.dumps({k: resultado[k] for k in ("llm", "fecha", "turnos", "duracion_s", "llamadas_proveedor_real")},
                     ensure_ascii=False))
    print(json.dumps(resultado["precision"]["exactitud_decision"]), json.dumps(resultado["precision"]["codigo_rojo"]))
    return 0


def escribir_resumen(ruta: Path, r: dict, es_mock: bool) -> None:
    """Una fila por métrica; las del mock que no se pueden comparar llevan la etiqueta en la columna nota."""
    nota = NO_COMPARABLE if es_mock else ""
    p = r["precision"]
    filas = [
        ("precision", "exactitud_decision", p["exactitud_decision"]["valor"], ""),
        ("precision", "acierto_herramienta", p["acierto_herramienta"]["valor"], ""),
        ("precision", "acierto_seccion_rag", p["acierto_seccion_rag"]["valor"], ""),
        ("precision", "codigo_rojo_precision", p["codigo_rojo"]["precision"], ""),
        ("precision", "codigo_rojo_recall", p["codigo_rojo"]["recall"], ""),
        ("errores", "degradaciones", r["errores"]["degradaciones"], ""),
        ("errores", "abstenciones", r["errores"]["abstenciones"], ""),
        ("errores", "errores_429", r["errores"]["errores_429"], ""),
        ("latencia", "turno_p50_ms", r["latencia_ms"].get("TURNO", {}).get("p50"), nota),
        ("latencia", "turno_p95_ms", r["latencia_ms"].get("TURNO", {}).get("p95"), nota),
        ("recursos", "rss_mb_bajo_carga_max", r["recursos"]["rss_mb_bajo_carga_max"], ""),
        ("recursos", "costo_total_usd", r["recursos"]["costo_total_usd"], nota),
    ]
    if isinstance(r["consistencia"].get("planes_identicos"), dict):
        filas += [("consistencia", "planes_identicos_media", r["consistencia"]["planes_identicos"]["media"], nota),
                  ("consistencia", "similitud_respuestas_media", r["consistencia"]["similitud_respuestas"]["media"], nota)]
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["llm", "fecha", "repeticiones", "grupo", "metrica", "valor", "nota"])
        for grupo, metrica, valor, n in filas:
            w.writerow([r["llm"], r["fecha"], r["repeticiones"], grupo, metrica, valor, n])


if __name__ == "__main__":
    sys.exit(main())

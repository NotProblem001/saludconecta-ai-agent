"""
Trazabilidad: jerarquía de spans, cierre ante excepciones, PII enmascarada, tokens/costo y reintentos por cuota.
"""

import json
import os
from pathlib import Path

import pytest
from langchain_core.messages import AIMessage

from src.observabilidad import enmascarar, enmascarar_texto, span
from src.observabilidad import exportador
from src.observabilidad.llm import LLMObservado
from tests.conftest import LLMFalso

PAC1 = {"rut": "15.678.901-2", "nombre": "Juan Pérez Soto", "telefono": "+56988776655"}


def ultimo_span():
    exportador.vaciar()
    return exportador.RECIENTES[-1]


def spans_de(trace_id):
    exportador.vaciar()
    return [s for s in exportador.RECIENTES if s["trace_id"] == trace_id]


def ultimo_turno():
    exportador.vaciar()
    raiz = next(s for s in reversed(exportador.RECIENTES) if s["tipo"] == "AGENT" and s["parent_span_id"] is None)
    return raiz, spans_de(raiz["trace_id"])


def test_jerarquia_padre_hijo_de_un_turno(entorno):
    entorno.crear_agente("PAC-001").process_message("Necesito un TAC de abdomen con contraste en Maipú")
    raiz, todos = ultimo_turno()
    por_id = {s["span_id"]: s for s in todos}

    assert raiz["nombre"] == "turno" and raiz["session_id"]
    assert all(s["parent_span_id"] in por_id for s in todos if s is not raiz)
    tipos = {s["tipo"] for s in todos}
    assert {"AGENT", "GUARDRAIL", "MEMORY", "PLANNER", "TOOL"} <= tipos
    for herramienta in (s for s in todos if s["tipo"] == "TOOL"):
        assert por_id[herramienta["parent_span_id"]]["nombre"] in ("nodo.ejecutar_paso", "nodo.planificar", "nodo.evaluar",
                                                                   "nodo.abortar_plan", "nodo.persistir", "nodo.responder")
    decisiones = [s["atributos"].get("accion_planificador") for s in todos if s["nombre"] == "nodo.evaluar"]
    assert "replanificar" in decisiones and "esperar" in decisiones
    # Cada hijo empieza y termina dentro de su padre
    assert all(s["duracion_ms"] <= raiz["duracion_ms"] for s in todos)


def test_el_span_se_cierra_y_registra_el_error_aunque_haya_excepcion():
    with pytest.raises(ValueError):
        with span("falla", "TOOL"):
            raise ValueError("boom")
    s = ultimo_span()
    assert s["nombre"] == "falla" and s["estado"] == "error" and s["error"] == "ValueError"
    assert s["fin"] is not None and s["duracion_ms"] >= 0


def test_ninguna_pii_de_pac001_llega_al_jsonl(entorno):
    agente = entorno.crear_agente("PAC-001", llm=LLMFalso("Respuesta de prueba"))
    agente.process_message(f"Soy {PAC1['nombre']}, RUT {PAC1['rut']}, fono {PAC1['telefono']}, correo juan@example.com")
    agente.process_message("Necesito un TAC de abdomen con contraste")
    agente.process_message("la cita 26")
    agente.process_message("confirmo")

    exportador.vaciar()
    contenido = exportador.ruta_del_dia().read_text(encoding="utf-8")
    for prohibido in (PAC1["rut"], "15678901", PAC1["nombre"], "Juan Pérez", "988776655", "juan@example.com"):
        assert prohibido not in contenido, prohibido


def test_enmascarador_cubre_rut_con_y_sin_puntos_nombres_telefonos_y_correos():
    texto = "Juan Pérez Soto 15.678.901-2 15678901-2 156789012 +56988776655 juan@example.com"
    limpio = enmascarar_texto(texto)
    assert "15" not in limpio.replace("[", " ") and "@" not in limpio and "Juan" not in limpio
    assert enmascarar({"paciente_rut": "x", "args": {"nombre": "Ana"}}) == {"paciente_rut": "***", "args": {"nombre": "***"}}


def test_span_llm_registra_tokens_costo_y_modelo():
    class Modelo:
        model_name = "gpt-4o-mini"

        def invoke(self, messages):
            return AIMessage(content="ok", usage_metadata={"input_tokens": 1000, "output_tokens": 200, "total_tokens": 1200})

    LLMObservado(Modelo()).invoke(["hola"])
    s = ultimo_span()
    assert s["tipo"] == "LLM" and s["atributos"]["modelo"] == "gpt-4o-mini"
    assert s["atributos"]["tokens_in"] == 1000 and s["atributos"]["tokens_out"] == 200
    assert s["atributos"]["costo_usd"] == pytest.approx((1000 * 0.15 + 200 * 0.60) / 1e6)


def test_modelo_sin_precio_deja_el_costo_sin_medir():
    LLMObservado(LLMFalso("x")).invoke([AIMessage(content="hola")])
    assert ultimo_span()["atributos"]["costo_usd"] is None


def test_reintenta_ante_429_con_espera_y_lo_registra():
    class Cuota:
        model_name = "modelo-x"
        fallas = 2

        def invoke(self, messages):
            if self.fallas:
                self.fallas -= 1
                raise RuntimeError("Error code: 429 - rate limit")
            return AIMessage(content="ok")

    assert LLMObservado(Cuota(), espera_base_s=0).invoke(["hola"]).content == "ok"
    s = ultimo_span()
    assert s["atributos"]["reintentos"] == 2 and s["atributos"]["errores_429"] == 2 and s["estado"] == "ok"


def test_cuota_diaria_no_se_reintenta_y_corta_las_llamadas_siguientes(monkeypatch):
    from src.observabilidad import llm as mod

    monkeypatch.setattr(mod, "LLAMADAS", {"total": 0, "logicas": 0, "errores_429": 0, "errores_503": 0, "cuota_diaria": False})

    class Diaria:
        intentos = 0

        def invoke(self, messages):
            self.intentos += 1
            raise RuntimeError("Error code: 429 - quotaId GenerateRequestsPerDayPerProjectPerModel-FreeTier")

    modelo = Diaria()
    for _ in range(2):
        with pytest.raises(mod.CuotaDiariaAgotada):
            LLMObservado(modelo, espera_base_s=0).invoke(["hola"])
    assert modelo.intentos == 1 and mod.LLAMADAS["total"] == 1 and mod.LLAMADAS["errores_429"] == 1
    assert ultimo_span()["atributos"]["cuota_diaria"] is True


def test_un_429_por_minuto_que_menciona_per_day_no_corta_como_cuota_diaria():
    from src.observabilidad import llm as mod

    minuto = RuntimeError("Error code: 429 - limits per day and per minute apply; "
                          "'quotaId': 'GenerateRequestsPerMinutePerProjectPerModel-FreeTier'")
    diaria = RuntimeError("Error code: 429 - 'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier'")
    assert not mod._cuota_diaria(minuto) and mod._cuota_diaria(diaria)


def test_429_por_minuto_baja_el_ritmo_y_respeta_la_espera_pedida(monkeypatch):
    from src.observabilidad import llm as mod

    monkeypatch.setattr(mod, "_RITMO", {"intervalo_s": 0.0, "proximo": 0.0})
    esperas = []
    monkeypatch.setattr(mod.time, "sleep", esperas.append)

    class Minuto:
        fallas = 1

        def invoke(self, messages):
            if self.fallas:
                self.fallas -= 1
                raise RuntimeError("Error code: 429 - Please retry in 7s")
            return AIMessage(content="ok")

    LLMObservado(Minuto(), espera_base_s=1).invoke(["hola"])
    assert 7.0 in esperas and mod._RITMO["intervalo_s"] == pytest.approx(0.9)
    # Cada intento queda registrado con la espera de backoff previa: la latencia del modelo se separa de la espera
    atributos = ultimo_span()["atributos"]
    assert [i["intento_n"] for i in atributos["intentos"]] == [1, 2] and atributos["intento_n"] == 2
    assert atributos["intentos"][0]["error"] == "RuntimeError" and atributos["intentos"][1]["espera_backoff_ms"] == 7000.0
    assert atributos["espera_backoff_ms"] == 7000.0


def test_otros_errores_del_llm_no_se_reintentan():
    class Roto:
        def invoke(self, messages):
            raise ValueError("credencial inválida")

    with pytest.raises(ValueError):
        LLMObservado(Roto(), espera_base_s=0).invoke(["hola"])
    assert ultimo_span()["estado"] == "error"


def test_session_id_esta_pseudonimizado(entorno):
    agente = entorno.crear_agente("PAC-001")
    agente.process_message("hola")
    raiz, _ = ultimo_turno()
    assert raiz["session_id"] != agente.traza.session_id and len(raiz["session_id"]) == 16
    assert "PAC-001" not in json.dumps(raiz)

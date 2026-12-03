"""
Mejoras de escalabilidad detrás de banderas: caché semántica (solo información pública) y memoria externalizable.
"""

import pytest

import src.agent_orchestrator as orquestador
from src.memory import MemoriaEnProceso, MemoriaLargoPlazo
from tests.conftest import LLMFalso


@pytest.fixture
def con_cache(monkeypatch):
    monkeypatch.setattr("src.config.CACHE_SEMANTICA", True)
    monkeypatch.setattr(orquestador, "_cache", None)
    yield
    monkeypatch.setattr(orquestador, "_cache", None)


def test_una_consulta_publica_repetida_sale_de_la_cache_sin_llamar_al_llm(entorno, con_cache):
    llm1 = LLMFalso("no es json", "Atendemos de lunes a viernes.")
    r1 = entorno.crear_agente(llm=llm1).process_message("¿Cuál es el horario de atención?")
    llm2 = LLMFalso("no es json", "otra redacción")
    r2 = entorno.crear_agente(llm=llm2).process_message("¿Cuál es el horario de atención?")
    assert r1["response"] == r2["response"] == "Atendemos de lunes a viernes."
    assert llm2.llamadas == 1  # solo el planificador; la redacción vino de la caché
    assert orquestador._cache.aciertos == 1


def test_la_cache_nunca_se_usa_con_un_paciente_en_la_sesion(entorno, con_cache):
    entorno.crear_agente(llm=LLMFalso("no es json", "Respuesta pública")).process_message("¿Cuál es el horario de atención?")
    llm = LLMFalso("no es json", "Respuesta para el paciente")
    r = entorno.crear_agente("PAC-001", llm=llm).process_message("¿Cuál es el horario de atención?")
    assert "Respuesta pública" not in r["response"]
    assert orquestador._cache.aciertos == 0


def test_un_mensaje_con_pii_no_se_guarda_ni_se_busca_en_la_cache(entorno, con_cache):
    entorno.crear_agente(llm=LLMFalso("no es json", "R1")).process_message("Mi RUT es 11.111.111-1, ¿cuál es el horario?")
    assert orquestador._cache.aciertos == 0 and orquestador._cache.fallos == 0
    assert not orquestador._cache._entradas


def test_con_conversacion_previa_no_se_usa_la_cache(entorno, con_cache):
    entorno.crear_agente(llm=LLMFalso("no es json", "R pública")).process_message("¿Cuál es el horario de atención?")
    agente = entorno.crear_agente(llm=LLMFalso("no es json", "hola", "no es json", "R con contexto"))
    agente.process_message("hola")
    r = agente.process_message("¿Cuál es el horario de atención?")
    assert "R pública" not in r["response"]


@pytest.mark.parametrize("backend", [MemoriaLargoPlazo, MemoriaEnProceso])
def test_contrato_de_almacen_de_memoria(entorno, backend):
    MemoriaEnProceso.vaciar()
    m = backend()
    m.guardar_preferencia("PAC-002", "sede", "Providencia")
    m.guardar_preferencia("PAC-002", "sede", "Maipú")
    assert m.preferencias("PAC-002") == {"sede": "Maipú"} and m.preferencias("PAC-003") == {}
    primera = m.registrar_atencion("PAC-002", "reserva", "Reserva cita #1", 1)
    segunda = m.registrar_atencion("PAC-002", "consulta", "Consulta de preparación")
    assert segunda > primera
    assert [a["resumen"] for a in m.atenciones("PAC-002")] == ["Consulta de preparación", "Reserva cita #1"]
    m.registrar_indicacion("PAC-002", 1, "Ayuno de 8 horas")
    m.registrar_indicacion("PAC-002", 2, "Sin ayuno")
    assert [i["texto"] for i in m.indicaciones("PAC-002", cita_id=1)] == ["Ayuno de 8 horas"]
    assert m.obtener_paciente("PAC-002")["paciente_id"] == "PAC-002"  # el HIS sigue en SQLite


def test_flujo_de_dos_sesiones_con_memoria_en_proceso(entorno, monkeypatch):
    monkeypatch.setattr("src.config.MEMORIA_BACKEND", "proceso")
    MemoriaEnProceso.vaciar()
    sesion = entorno.crear_agente("PAC-001")
    sesion.process_message("Necesito un TAC con contraste")
    sesion.process_message("la cita 26")
    sesion.process_message("confirmo")
    recordatorio = entorno.crear_agente("PAC-001").iniciar_sesion("PAC-001")
    assert "cita #26" in recordatorio and "Ayuno absoluto de 6 horas" in recordatorio
    assert MemoriaEnProceso().atenciones("PAC-001")
    MemoriaEnProceso.vaciar()

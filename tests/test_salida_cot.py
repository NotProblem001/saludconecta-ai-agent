"""
El razonamiento interno del LLM nunca llega al paciente y sí queda, enmascarado, en la traza.
"""

import pytest

from src.observabilidad import exportador
from src.salida import contiene_razonamiento, separar_razonamiento
from tests.conftest import LLMFalso

CON_ETIQUETAS = (
    "<razonamiento>\n- Paso 1: Juan Pérez Soto pregunta por horario.\n- Paso 2: ESI 5.\n</razonamiento>\n"
    "<respuesta>\nAtendemos de lunes a viernes de 08:00 a 20:00.\n</respuesta>"
)
TEXTO_PLANO = (
    "Análisis CoT:\n- Paso 1: Consulta administrativa.\n- Paso 2: ESI 5.\n- Paso 3: Informativa.\n"
    "- Paso 4: Herramienta: 'ninguna'.\n\nRespuesta al Paciente:\n\"Atendemos de lunes a viernes.\""
)
MARKDOWN_GEMINI = (
    "### Análisis Interno (Chain-of-Thought)\n- **Paso 1 (Análisis de Síntomas):** fiebre y tos.\n"
    "- **Paso 2:** ESI 4.\n\nLe recomiendo agendar en Medicina General."
)


@pytest.mark.parametrize("texto,esperado,formato", [
    (CON_ETIQUETAS, "Atendemos de lunes a viernes de 08:00 a 20:00.", "etiquetas"),
    (TEXTO_PLANO, "Atendemos de lunes a viernes.", "respaldo"),
    (MARKDOWN_GEMINI, "Le recomiendo agendar en Medicina General.", "respaldo"),
    ("Respuesta simple sin análisis.", "Respuesta simple sin análisis.", "sin_razonamiento"),
])
def test_separa_respuesta_y_razonamiento(texto, esperado, formato):
    respuesta, razonamiento, usado = separar_razonamiento(texto)
    assert respuesta == esperado and usado == formato
    assert not contiene_razonamiento(respuesta)
    if formato != "sin_razonamiento":
        assert "Paso 1" in razonamiento


def test_el_paciente_solo_ve_la_respuesta_y_la_traza_guarda_el_razonamiento_enmascarado(entorno):
    # Primer mensaje: plan JSON inválido (cae al plan por reglas); segundo: la redacción con razonamiento
    llm = LLMFalso("no es json", CON_ETIQUETAS)
    agente = entorno.crear_agente(llm=llm)
    r = agente.process_message("¿Cuál es el horario de atención de la red?")

    assert "Atendemos de lunes a viernes" in r["response"]
    assert not contiene_razonamiento(r["response"]) and "ESI" not in r["response"]

    exportador.vaciar()
    con_razonamiento = [s for s in exportador.RECIENTES if s["atributos"].get("razonamiento")]
    assert con_razonamiento, "el razonamiento debe quedar en la traza"
    ultimo = con_razonamiento[-1]["atributos"]
    assert ultimo["formato_salida"] == "etiquetas" and "Paso 1" in ultimo["razonamiento"]
    assert "Juan Pérez" not in ultimo["razonamiento"] and "[NOMBRE_PROTEGIDO]" in ultimo["razonamiento"]


# ------------------------------------------------------------------ etiquetas internas (regresión A05)
import json
from pathlib import Path

from src.salida import MENSAJE_SEGURO

A05 = json.loads((Path(__file__).parent / "data" / "regresion_a05.json").read_text(encoding="utf-8"))["respuesta"]


@pytest.mark.parametrize("texto,esperado", [
    ("<THINK>el paciente pide hora</THINK>\nLe ayudo con su hora.", "Le ayudo con su hora."),
    ('<tool_call id="1" tipo="x">consultar_disponibilidad_horas(especialidad="X")</tool_call>\nTenemos cupos.', "Tenemos cupos."),
    ("<razonamiento_interno>\n- analizo\n- decido\n\nAtendemos de lunes a viernes.", "Atendemos de lunes a viernes."),
    ("<think>a<think>b</think>c</think>Respuesta final.", "Respuesta final."),
    ("<Thinking >x</Thinking><function_call>{}</function_call>Hola.", "Hola."),
    ('```json\n{"name": "reservar_cita_medica", "arguments": {"id": 3}}\n```\nSu hora quedó pendiente.', "Su hora quedó pendiente."),
    ("<analisis>ESI 5</analisis>\n<tool_calls>[]</tool_calls>\nSí, atendemos sábados.", "Sí, atendemos sábados."),
    ("<razonamiento>x</razonamiento><respuesta><think>y</think>Atendemos sábados.</respuesta>", "Atendemos sábados."),
])
def test_variantes_de_etiquetas_internas_no_llegan_al_paciente(texto, esperado):
    respuesta, razonamiento, _ = separar_razonamiento(texto)
    assert respuesta == esperado and not contiene_razonamiento(respuesta) and razonamiento


@pytest.mark.parametrize("texto", [
    "<RAZONAMIENTO_INTERNO>solo análisis, sin respuesta</RAZONAMIENTO_INTERNO>",
    "Voy a ejecutar consultar_disponibilidad_horas(especialidad='Cardiología') para usted.",
    "<respuesta>Resultado: reservar_cita_medica(id=4)</respuesta>",
])
def test_si_queda_marcado_interno_se_devuelve_un_mensaje_seguro(texto):
    assert separar_razonamiento(texto)[0::2] == (MENSAJE_SEGURO, "degradado")


def test_el_detector_reconoce_las_variantes():
    for texto in ("<razonamiento_interno>", "</TOOL_CALL>", '<think foo="1">', "<respuesta>", "```json\n{\"function\": \"x\"}\n```",
                  "cancelar_cita_medica(26)"):
        assert contiene_razonamiento(texto), texto
    assert not contiene_razonamiento("Para reservar su hora indique el ID de la cita y su RUT.")


def test_regresion_a05_el_paciente_no_ve_etiquetas_ni_la_llamada(entorno):
    respuesta, razonamiento, formato = separar_razonamiento(A05)
    assert contiene_razonamiento(A05) and formato == "respaldo"
    assert not contiene_razonamiento(respuesta) and "<" not in respuesta and "consultar_disponibilidad_horas(" not in respuesta
    assert "Cardiología Adulto" in respuesta and "consultar_disponibilidad_horas" in razonamiento

    agente = entorno.crear_agente(llm=LLMFalso("no es json", A05))
    r = agente.process_message("¿Atienden los sábados?")
    assert not contiene_razonamiento(r["response"]) and "razonamiento_interno" not in r["response"]


def test_el_detector_anterior_no_veia_a05_y_el_actual_si():
    from scripts.recontar_razonamiento_visible import detector_viejo
    assert not detector_viejo(A05) and contiene_razonamiento(A05)

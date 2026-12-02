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

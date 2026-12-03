"""
Prueba fresca del RAG: el cargador ignora los ejemplos y la evaluación separa decisión y sección.
"""

import json

from scripts.evaluar_rag_fresca import cargar_casos, evaluar


def test_cargador_ignora_ejemplos_y_deja_seccion_opcional(tmp_path):
    ruta = tmp_path / "casos.json"
    ruta.write_text(json.dumps({"casos": [
        {"id": "EJ1", "ejemplo": True, "pregunta": "x", "esperado": "responder", "categoria": "c", "seccion_esperada": "LAB-001"},
        {"id": "R01", "pregunta": "a", "esperado": "responder", "categoria": "c"},
        {"id": "R02", "pregunta": "b", "esperado": "abstenerse", "categoria": "c", "seccion_esperada": ""},
        {"id": "R03", "pregunta": "c", "esperado": "responder", "categoria": "c", "seccion_esperada": "LAB-002"},
    ]}), encoding="utf-8")
    casos = cargar_casos(ruta)
    assert [c["id"] for c in casos] == ["R01", "R02", "R03"]
    assert [c["seccion_esperada"] for c in casos] == [None, None, "LAB-002"]


def test_decision_con_todos_y_seccion_solo_con_seccion_esperada():
    casos = [{"id": "R01", "pregunta": "a", "esperado": "responder", "seccion_esperada": None},
             {"id": "R02", "pregunta": "b", "esperado": "abstenerse", "seccion_esperada": None},
             {"id": "R03", "pregunta": "c", "esperado": "responder", "seccion_esperada": "LAB-002"},
             {"id": "R04", "pregunta": "d", "esperado": "responder", "seccion_esperada": "LAB-001"}]
    puntajes = {"a": [("1. X (LAB-001)", 0.95)], "b": [("1. X (LAB-001)", 0.91)],
                "c": [("2. Y (LAB-002)", 0.80)], "d": [("2. Y (LAB-002)", 0.92)]}
    m = evaluar(casos, puntajes, 0.90)
    assert (m["decision_correcta"], m["fp"], m["fn"]) == (2, 1, 1)
    assert m["seccion"] == {"n": 2, "top1_correcta": 1, "responde_con_seccion_correcta": 0}
    assert m["margen_abs_al_umbral"]["min"] == 0.01

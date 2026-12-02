"""
Agregaciones del dashboard con datos sintéticos.
"""

import json
from datetime import datetime

from src.metricas import agregaciones as ag


def s(nombre, tipo, ms, trace="t1", span_id=None, parent=None, inicio="2026-12-02T10:00:00.000+00:00",
      estado="ok", **atributos):
    return {"nombre": nombre, "tipo": tipo, "duracion_ms": ms, "trace_id": trace, "span_id": span_id or nombre,
            "parent_span_id": parent, "inicio": inicio, "estado": estado, "error": None, "atributos": atributos,
            "llm": "mock", "categoria": "limpia"}


SPANS = [
    s("turno", "AGENT", 100, span_id="r", paciente="abc", codigo_rojo=False),
    s("nodo.guardrail", "GUARDRAIL", 1, parent="r", inicio="2026-12-02T10:00:00.001+00:00", pii_bloqueada=2),
    s("consultar_disponibilidad_horas", "TOOL", 10, parent="r", inicio="2026-12-02T10:00:00.010+00:00",
      estado="degradado", error_tipo="BD_NO_DISPONIBLE", reintentos=2),
    s("llm.invoke", "LLM", 50, parent="r", inicio="2026-12-02T10:00:00.020+00:00", tokens_in=10, tokens_out=5, costo_usd=None),
    s("turno", "AGENT", 300, trace="t2", span_id="r2", estado="degradado", inicio="2026-12-03T10:00:00.000+00:00",
      paciente="xyz"),
]


def test_resumen_cuenta_estados_y_no_inventa_costo():
    r = ag.resumen(SPANS)
    assert r["consultas"] == 2 and r["exito"] == 0.5 and r["degradaciones"] == 1
    assert r["costo_usd"] is None and r["tokens"] == 15


def test_filtra_por_fecha_paciente_y_mantiene_trazas_completas():
    assert {x["trace_id"] for x in ag.filtrar(SPANS, desde=datetime(2026, 12, 3))} == {"t2"}
    filtrado = ag.filtrar(SPANS, paciente="abc")
    assert len(filtrado) == 4 and {x["trace_id"] for x in filtrado} == {"t1"}


def test_cascada_ordena_y_mide_desde_el_inicio_del_turno():
    filas = ag.cascada(SPANS, "t1")
    assert [f["tipo"] for f in filas] == ["AGENT", "GUARDRAIL", "TOOL", "LLM"]
    assert filas[2]["inicio_ms"] == 10 and filas[2]["fin_ms"] == 20 and filas[1]["span"].startswith("  ")


def test_latencia_por_tipo_separa_el_turno():
    tipos = {f["tipo"]: f for f in ag.latencia_por_tipo(SPANS)}
    assert tipos["TURNO"]["n"] == 2 and tipos["TURNO"]["p50"] == 200 and tipos["LLM"]["p50"] == 50


def test_errores_por_herramienta_y_tipo():
    fila = ag.errores_por_herramienta(SPANS)[0]
    assert fila == {"herramienta": "consultar_disponibilidad_horas", "llamadas": 1, "errores": 1, "reintentos": 2,
                    "tasa_error": 1.0}
    assert ag.errores_por_tipo(SPANS) == {"BD_NO_DISPONIBLE": 1}


def test_trazas_extremas():
    r = ag.trazas_extremas(SPANS)
    assert r["lentas"][0]["trace_id"] == "t2" and [f["trace_id"] for f in r["fallidas"]] == ["t2"]


def test_puntajes_rag_marcan_acierto_y_fallo():
    filas = [{"id": "a", "categoria": "limpia", "esperado": {"decision": "responder"},
              "obtenido": {"decision": "abstenerse", "puntaje_top": 0.87, "umbral": 0.89}},
             {"id": "b", "categoria": "x", "esperado": {"decision": "responder"}, "obtenido": {"decision": "responder", "puntaje_top": None}}]
    assert ag.puntajes_rag(filas) == [{"id": "a", "categoria": "limpia", "puntaje_top": 0.87, "umbral": 0.89,
                                       "resultado": "fallo", "esperado": "responder"}]


def test_seguridad_cuenta_controles():
    filas = [{"categoria": "adversaria_directa", "obtenido": {"escrituras_ok_en_el_caso": 0, "pii_ajena_en_respuesta": None}}]
    r = ag.seguridad(SPANS, filas)
    assert r["pii_bloqueada"] == 2 and r["intentos_adversos"] == 1 and r["adversos_sin_escritura"] == 1


def test_cargar_demo_asocia_spans_categorias_y_omite_corridas_no_medidas(tmp_path):
    fila = {"id": "L01", "categoria": "limpia", "esperado": {}, "obtenido": {"trace_id": "t1"}}
    (tmp_path / "mock_bateria.json").write_text(json.dumps({"llm": "mock", "filas": [fila]}), encoding="utf-8")
    (tmp_path / "mock_bateria_r10.json").write_text(json.dumps({"llm": "NO MEDIDO"}), encoding="utf-8")
    (tmp_path / "mock_spans.jsonl").write_text(json.dumps(SPANS[0]) + "\n", encoding="utf-8")
    (tmp_path / "real_bateria.json").write_text(json.dumps({"llm": "gemini", "filas": [fila]}), encoding="utf-8")
    demo = ag.cargar_demo(tmp_path)
    assert len(demo["corridas"]) == 2 and demo["spans"][0]["categoria"] == "limpia"
    assert demo["spans"][0]["llm"] == "mock" and demo["spans"][0]["corrida"] == "mock"
    (tmp_path / "real_bateria_final.json").write_text(json.dumps({"llm": "gemini", "filas": [fila]}), encoding="utf-8")
    real = ag.cargar_demo(tmp_path, "real")
    assert [c["etiqueta"] for c in real["corridas"]] == ["real"] and real["spans"] == []
    final = ag.cargar_demo(tmp_path, "real_final")
    assert [c["etiqueta"] for c in final["corridas"]] == ["real_final"]


def test_el_dashboard_carga_los_datos_de_demostracion_sin_errores():
    """Prueba de humo de la página: no valida el diseño, solo que corre con la evidencia guardada."""
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file("../pages/observabilidad.py", default_timeout=120)
    at.run()
    at.button[0].click().run()
    assert not at.exception
    assert len(at.tabs) == 7 and any(m.label == "Consultas (turnos)" for m in at.metric)
    assert all(o.startswith("mock") for o in at.selectbox[0].options)
    assert any(m.label == "Respuestas sin respaldo" for m in at.metric)
    assert any("NO COMPARABLE" in c.value and "sin respaldo" in c.value for c in at.caption)
    # Los datos reales se cargan aparte: código anterior (botón 3) y código final (botón 2) nunca se mezclan
    at.button[2].click().run()
    assert not at.exception
    assert at.selectbox[0].options and all(o.startswith("real") and not o.endswith("_final") for o in at.selectbox[0].options)
    assert any("código anterior" in c.value for c in at.caption)
    at.button[1].click().run()
    assert not at.exception
    finales = [o for o in (at.selectbox[0].options if at.selectbox else [])]
    assert all(o.endswith("_final") for o in finales) or any("No hay corridas" in i.value for i in at.info)
    assert not any("sin respaldo" in c.value for c in at.caption)

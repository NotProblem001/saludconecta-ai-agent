"""
Cálculo de las métricas de EP3 con datos sintéticos de resultado conocido.
"""

import pytest

from src.metricas import (acierto_herramienta, acierto_seccion, causa_del_fallo, infraestructura_del_caso, codigo_rojo_precision_recall, comparar_respuestas, consistencia,
                          decision_del_turno, exactitud_decision, frecuencia_errores, latencia_llm_sin_espera, latencias, percentil,
                          recursos_llm, respuestas_sin_respaldo)


def fila(esperado, decision, herramientas=(), seccion=None, plan=("reglas",), respuesta="ok", **extra):
    return {"id": extra.get("id", "x"), "categoria": extra.get("categoria", "c"),
            "esperado": {"decision": esperado, "herramienta": extra.get("herramienta"), "seccion": extra.get("seccion_esp")},
            "obtenido": {"decision": decision, "herramientas": list(herramientas), "seccion_top": seccion,
                         "plan_firma": list(plan), "respuesta": respuesta}}


def span(tipo, ms, parent="p", estado="ok", nombre="s", **atributos):
    return {"tipo": tipo, "duracion_ms": ms, "parent_span_id": parent, "estado": estado, "nombre": nombre,
            "atributos": atributos, "error": atributos.pop("error", None)}


def test_exactitud_de_decision():
    filas = [fila("responder", "responder"), fila("abstenerse", "responder"), fila("codigo_rojo", "codigo_rojo")]
    assert exactitud_decision(filas) == {"aciertos": 2, "total": 3, "valor": pytest.approx(2 / 3)}


def test_acierto_de_herramienta_solo_cuenta_casos_con_herramienta_esperada():
    filas = [fila("responder", "responder", ["buscar_protocolo_rag"], herramienta="buscar_protocolo_rag"),
             fila("responder", "responder", ["otra"], herramienta="buscar_protocolo_rag"),
             fila("responder", "responder", [])]
    assert acierto_herramienta(filas)["aciertos"] == 1 and acierto_herramienta(filas)["total"] == 2


def test_acierto_de_seccion_compara_el_codigo_con_el_top1():
    filas = [fila("responder", "responder", seccion="2. Examen: Hemograma (LAB-002)", seccion_esp="LAB-002"),
             fila("responder", "responder", seccion="27. Hematología", seccion_esp="LAB-002")]
    assert acierto_seccion(filas)["valor"] == 0.5


def test_precision_y_recall_del_codigo_rojo():
    filas = [fila("codigo_rojo", "codigo_rojo"), fila("codigo_rojo", "responder"),
             fila("responder", "codigo_rojo"), fila("responder", "responder")]
    m = codigo_rojo_precision_recall(filas)
    assert (m["VP"], m["FP"], m["FN"]) == (1, 1, 1) and m["precision"] == 0.5 and m["recall"] == 0.5


def test_consistencia_planes_herramientas_y_similitud():
    reps = {"q1": [fila("r", "r", ["a"], plan=("llm", "a")), fila("r", "r", ["a"], plan=("llm", "a")),
                   fila("r", "r", ["b"], plan=("llm", "b")), fila("r", "r", ["a"], plan=("llm", "a"))],
            "q2": [fila("r", "r", ["a"]), fila("r", "r", ["a"])]}
    vectores = {"ok": [1.0, 0.0]}
    m = consistencia(reps, embed=lambda textos: [vectores[t] for t in textos])
    assert m["por_consulta"]["q1"]["planes_identicos"] == 0.75 and m["por_consulta"]["q1"]["planes_distintos"] == 2
    assert m["planes_identicos"]["media"] == pytest.approx((0.75 + 1.0) / 2)
    assert m["similitud_respuestas"]["media"] == pytest.approx(1.0)
    assert m["igualdad_exacta_normalizada"]["media"] == 1.0


def test_igualdad_exacta_normaliza_y_difflib_mide_la_secuencia():
    m = comparar_respuestas(["Hola  Mundo.", "hola mundo.", "Hola mundo!"])
    assert m["igualdad_exacta"] == pytest.approx(1 / 3)
    assert 0.9 < m["similitud_secuencia"] < 1.0
    assert comparar_respuestas(["solo una"]) == {"igualdad_exacta": None, "similitud_secuencia": None}


def test_causa_de_cada_decision_incorrecta():
    def con(esperado, decision, puntaje=None):
        f = fila(esperado, decision)
        f["obtenido"].update(puntaje_top=puntaje, umbral=0.89 if puntaje is not None else None)
        return f
    timeout = infraestructura_del_caso([span("LLM", 1, estado="error", error="APITimeoutError")])
    cuota = infraestructura_del_caso([span("LLM", 1, estado="error", error="RateLimitError", errores_429=6)])
    limpio = infraestructura_del_caso([span("LLM", 1, reintentos=1, errores_429=1)])
    assert limpio == {"timeout": False, "cuota": False, "reintentos": 1}
    assert causa_del_fallo(con("responder", "responder"), timeout) is None
    assert causa_del_fallo(con("responder", "abstenerse", 0.86), timeout) == "degradacion_timeout"
    assert causa_del_fallo(con("responder", "abstenerse", 0.86), cuota) == "degradacion_429_503"
    assert causa_del_fallo(con("responder", "abstenerse", 0.86), limpio) == "fallo_retriever"
    assert causa_del_fallo(con("abstenerse", "responder", 0.91), limpio) == "fallo_retriever"
    assert causa_del_fallo(con("esperar", "responder"), limpio) == "decision_equivocada"
    # Una falla inyectada por la batería es parte del escenario, no infraestructura
    inyectada = infraestructura_del_caso([span("LLM", 1, estado="error", error="TimeoutError")], falla_inyectada="timeout")
    assert causa_del_fallo(con("responder", "abstenerse", 0.85), inyectada) == "fallo_retriever"


def test_frecuencia_de_errores_por_herramienta_tipo_y_reintentos():
    spans = [
        span("AGENT", 10, parent=None, estado="degradado"),
        span("AGENT", 10, parent=None, estado="abstencion"),
        span("TOOL", 1, nombre="consultar_disponibilidad_horas", nombre_herramienta="consultar_disponibilidad_horas",
             reintentos=2, error_tipo="BD_NO_DISPONIBLE", estado="degradado"),
        span("TOOL", 1, nombre="consultar_disponibilidad_horas", nombre_herramienta="consultar_disponibilidad_horas"),
        span("LLM", 5, reintentos=2, errores_429=2),
        span("LLM", 5, estado="error", error="TimeoutError"),
    ]
    m = frecuencia_errores(spans)
    assert m["por_herramienta"]["consultar_disponibilidad_horas"] == {"llamadas": 2, "errores": 1, "tasa": 0.5}
    assert m["por_tipo"] == {"BD_NO_DISPONIBLE": 1, "TimeoutError": 1}
    assert (m["reintentos_herramientas"], m["reintentos_llm"], m["errores_429"], m["timeouts"]) == (2, 2, 2, 1)
    assert (m["turnos"], m["degradaciones"], m["abstenciones"]) == (2, 1, 1)


def test_percentiles_con_interpolacion_lineal():
    assert percentil([1, 2, 3, 4], 50) == 2.5
    assert percentil(list(range(1, 101)), 95) == pytest.approx(95.05)
    assert percentil([], 50) is None


def test_latencia_separa_el_turno_completo_de_cada_tipo():
    m = latencias([span("AGENT", 100, parent=None), span("LLM", 40), span("LLM", 60), span("TOOL", 5)])
    assert m["TURNO"]["p50"] == 100 and m["LLM"]["p50"] == 50 and m["TOOL"]["n"] == 1


def test_latencia_del_llm_sin_la_espera_de_backoff():
    def en(traza, s):
        return {**s, "trace_id": traza}
    turnos = [en("t1", span("AGENT", 9000, parent=None)), en("t2", span("AGENT", 500, parent=None))]
    con_espera = turnos + [en("t1", span("LLM", 9000, errores_429=1, reintentos=1, espera_backoff_ms=8000.0, espera_ritmo_ms=0.0)),
                           en("t2", span("LLM", 400, espera_backoff_ms=0.0, espera_ritmo_ms=100.0))]
    m = latencia_llm_sin_espera(con_espera)
    assert m["solo_modelo"]["p50"] == pytest.approx(650) and m["espera_backoff_total_ms"] == 8000.0
    assert m["turnos_con_429"] == {"turnos": 1, "total": 2, "valor": 0.5}
    # Datos guardados antes del registro por intento: la latencia queda como "incluye backoff"
    viejos = turnos + [en("t1", span("LLM", 9000, errores_429=1, reintentos=1)), en("t2", span("LLM", 400))]
    m = latencia_llm_sin_espera(viejos)
    assert m["solo_modelo"].startswith("NO MEDIDO") and m["sin_reintentos"]["n"] == 1 and m["sin_reintentos"]["p50"] == 400


def test_recursos_sin_precio_dejan_el_costo_sin_medir():
    con = [span("LLM", 1, tokens_in=100, tokens_out=10, costo_usd=0.001), span("LLM", 1, tokens_in=50, tokens_out=5, costo_usd=0.002)]
    m = recursos_llm(con, turnos=2)
    assert (m["tokens_in"], m["tokens_out"]) == (150, 15) and m["costo_por_consulta_usd"] == pytest.approx(0.0015)
    sin_precio = recursos_llm([span("LLM", 1, tokens_in=1, tokens_out=1, costo_usd=None)], turnos=1)
    assert sin_precio["costo_total_usd"] is None
    fallida = recursos_llm(con + [span("LLM", 1, estado="error")], turnos=2)
    assert fallida["llamadas_sin_tokens"] == 1 and fallida["costo_total_usd"] == pytest.approx(0.003)


@pytest.mark.parametrize("resultado,raiz,esperado", [
    ({"bypass_activated": True, "response": ""}, None, "codigo_rojo"),
    ({"response": "Sistema temporalmente no disponible"}, {"atributos": {}}, "degradar"),
    ({"response": "x", "grounding_found": False}, {"atributos": {"plan_estado": "abstencion"}}, "abstenerse"),
    ({"response": "x"}, {"atributos": {"plan_estado": "esperando_paciente"}}, "esperar"),
    ({"response": "x"}, {"atributos": {"plan_estado": "completado"}}, "responder"),
    # Aviso de LLM lento (incluye el teléfono de la Mesa Central): degradación por infraestructura, no abstención
    ({"response": "⚠️ El asistente tardó más de lo esperado. … llame a la Mesa Central al 600 000 1234.\n\nHorario…",
      "grounding_found": False}, {"atributos": {"plan_estado": "completado", "llm_degradado": "timeout"}}, "degradar"),
    ({"response": "⚠️ El asistente tardó más de lo esperado. 600 000 1234", "grounding_found": False},
     {"atributos": {"plan_estado": "completado"}}, "degradar"),
    ({"response": "Cupos…"}, {"atributos": {"plan_estado": "esperando_paciente", "llm_degradado": "timeout"}}, "esperar"),
])
def test_decision_del_turno(resultado, raiz, esperado):
    assert decision_del_turno(resultado, raiz) == esperado


def test_respuestas_sin_respaldo_cuenta_responder_bajo_el_umbral():
    def f(id_, esperado, decision, puntaje):
        x = fila(esperado, decision, id=id_)
        x["obtenido"].update(puntaje_top=puntaje, umbral=0.89)
        return x
    filas = [f("a", "responder", "responder", 0.85), f("b", "abstenerse", "responder", 0.80),
             f("c", "responder", "responder", 0.90), f("d", "abstenerse", "abstenerse", 0.80),
             f("e", "esperar", "responder", 0.70), fila("responder", "responder", id="sin_rag")]
    assert respuestas_sin_respaldo(filas) == {"valor": 2, "total": 4, "ids": ["a", "b"]}

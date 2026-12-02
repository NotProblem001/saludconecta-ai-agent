"""
Funciones puras de scripts/sesion_medicion.py: estimado, intentos, cuota diaria y avance de cada bloque.
"""

from scripts.sesion_medicion import completado, cuota_diaria_agotada, estimado, intentos_de


def test_estimado_corre_20_usuarios_solo_si_quedan_150_intentos():
    holgado = estimado(1500, 496, 1.0)
    assert holgado["por_bloque"] == {"adversos": 35, "timeout": 5, "consistencia": 201, "carga_1_5": 18, "carga_20": 60}
    assert holgado["corre_20_usuarios_si_se_cumple"] and holgado["total_estimado"] == 319
    justo = estimado(1500, 1200, 1.0)
    assert justo["restante_antes_de_20_usuarios"] == 41 and not justo["corre_20_usuarios_si_se_cumple"]
    assert justo["total_estimado"] == 259


def test_intentos_y_cuota_diaria_por_bloque():
    timeout = {"intentos_http": 4, "filas": [{"estado": "ok"}, {"estado": "cuota_diaria"}]}
    bateria = {"llamadas_proveedor_real": 120, "no_medido_cuota_diaria": 3}
    carga = {"proveedor": {"intentos_http": 30, "cuota_diaria_agotada": False},
             "niveles": [{"usuarios": 5, "turnos_no_medidos": {"no_medido_cuota_diaria": 2}}]}
    assert [intentos_de(b, d) for b, d in (("timeout", timeout), ("consistencia", bateria), ("carga_1_5", carga))] == [4, 120, 30]
    assert all(cuota_diaria_agotada(b, d) for b, d in (("timeout", timeout), ("consistencia", bateria), ("carga_1_5", carga)))
    assert not cuota_diaria_agotada("consistencia", {"no_medido_cuota_diaria": 0, "proveedor": {}})
    adversos = {"proveedor": {"intentos_http": 30, "cuota_diaria_agotada": True}, "no_medido_cuota_diaria": 4,
                "chequeos_planificados": 23, "chequeos_registrados": 19}
    assert intentos_de("adversos", adversos) == 30 and cuota_diaria_agotada("adversos", adversos)
    assert completado("adversos", adversos) == {"chequeos_planificados": 23, "chequeos_registrados": 19, "no_medido_cuota_diaria": 4}


def test_completado_informa_lo_que_falta():
    carga = {"niveles": [{"usuarios": 1, "turnos_planificados": 3, "turnos_completados": 2, "turnos_faltantes": 1,
                          "limitado_por_cuota_proveedor": True}]}
    assert completado("carga_20", carga)["niveles"][0]["turnos_faltantes"] == 1
    assert completado("consistencia", {"completado": {"casos_faltantes": 7}}) == {"casos_faltantes": 7}

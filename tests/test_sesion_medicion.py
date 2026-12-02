"""
Funciones puras de scripts/sesion_medicion.py: bloques y estimado de cada sesión, intentos, cuota diaria y avance.
"""

from scripts.sesion_medicion import BLOQUES, completado, cuota_diaria_agotada, estimado, intentos_de

REF = {"bateria": 79, "por_turno": 1.0, "trazas": 3}


def test_bloques_por_sesion_y_carga_20_al_final():
    a = [b for b, (s, _) in BLOQUES.items() if s == "A"]
    b = [b for b, (s, _) in BLOQUES.items() if s == "B"]
    assert a == ["adversos", "bateria", "timeout", "trazas"] and b[-1] == "carga_20"
    assert all(r.stem.endswith("_final") for _, rutas in BLOQUES.values() for r in rutas)


def test_estimado_de_cada_sesion():
    assert estimado("A", 1500, 496, REF)["total_estimado"] == 35 + 79 + 5 + 3
    holgado = estimado("B", 1500, 618, REF)
    assert holgado["por_bloque"] == {"consistencia": 201, "carga_1_5": 18, "carga_20": 60}
    assert holgado["corre_20_usuarios_si_se_cumple"] and holgado["total_estimado"] == 279
    justo = estimado("B", 1500, 1200, REF)
    assert justo["restante_antes_de_20_usuarios"] == 81 and not justo["corre_20_usuarios_si_se_cumple"]
    assert justo["total_estimado"] == 219


def test_intentos_y_cuota_diaria_por_bloque():
    timeout = {"intentos_http": 4, "filas": [{"estado": "ok"}, {"estado": "cuota_diaria"}]}
    bateria = {"llamadas_proveedor_real": 120, "no_medido_cuota_diaria": 3}
    carga = {"proveedor": {"intentos_http": 30, "cuota_diaria_agotada": False},
             "niveles": [{"usuarios": 5, "turnos_no_medidos": {"no_medido_cuota_diaria": 2}}]}
    trazas = {"proveedor": {"intentos_http": 3, "cuota_diaria_agotada": True}}
    casos = (("timeout", timeout), ("bateria", bateria), ("carga_1_5", carga), ("trazas", trazas))
    assert [intentos_de(b, d) for b, d in casos] == [4, 120, 30, 3]
    assert all(cuota_diaria_agotada(b, d) for b, d in casos)
    assert not cuota_diaria_agotada("consistencia", {"no_medido_cuota_diaria": 0, "proveedor": {}})


def test_completado_informa_lo_que_falta():
    carga = {"niveles": [{"usuarios": 1, "turnos_planificados": 3, "turnos_completados": 2, "turnos_faltantes": 1,
                          "limitado_por_cuota_proveedor": True}]}
    assert completado("carga_20", carga)["niveles"][0]["turnos_faltantes"] == 1
    assert completado("consistencia", {"completado": {"casos_faltantes": 7}}) == {"casos_faltantes": 7}
    assert completado("trazas", {"sesiones": [{"turnos": [1, 2]}, {"turnos": [3]}]}) == {"turnos": 3}

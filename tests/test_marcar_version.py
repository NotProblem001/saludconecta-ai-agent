"""
marcar_version_evidencia: completa la versión sin tocar lo que ya la trae y etiqueta lo anterior a las invariantes.
"""

import pytest

from scripts.marcar_version_evidencia import INVARIANTES, RAIZ, anterior_a, marcar

# Comparan commits del historial: en una copia sin .git (git archive) no hay historial que consultar
con_historial = pytest.mark.skipif(not (RAIZ / ".git").exists(), reason="requiere el historial de git del repositorio")


@con_historial
def test_marca_corridas_reales_anteriores_y_no_toca_las_marcadas():
    real = marcar({"commit": "c9ef908", "x": 1}, "real_bateria.json")
    assert real["codigo_commit"] == "c9ef908" and real["codigo_sucio"] is None and INVARIANTES in real["nota_version"]
    otro = marcar({"commit": None}, "retriever_aislado.json")
    assert "código anterior al código final" in otro["nota_version"]
    ya = {"codigo_commit": "abc", "codigo_sucio": False}
    assert marcar(ya, "mock_bateria.json") is ya


@con_historial
def test_anterior_a_es_estricto():
    assert anterior_a("c9ef908") and not anterior_a(INVARIANTES) and anterior_a(None)


def test_con_final_prefiere_la_corrida_con_codigo_final(tmp_path):
    from scripts.generar_hallazgos import con_final
    (tmp_path / "real_bateria.json").write_text("{}")
    assert con_final("real_bateria.json", tmp_path) == ("real_bateria.json", "código anterior a d307e82")
    (tmp_path / "real_bateria_final.json").write_text("{}")
    assert con_final("real_bateria.json", tmp_path) == ("real_bateria_final.json", "código final")

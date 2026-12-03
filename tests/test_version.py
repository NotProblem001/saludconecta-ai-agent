"""
version_codigo: hash corto y "sucio" solo por cambios de código (no por evidence/, docs/ ni logs/).
"""

import subprocess

from src.version import version_codigo


def test_sucio_solo_por_cambios_de_codigo(tmp_path):
    git = lambda *a: subprocess.run(["git", "-c", "user.email=t@t", "-c", "user.name=t", *a], cwd=tmp_path,
                                    capture_output=True, check=True)
    git("init", "-q")
    (tmp_path / "app.py").write_text("x = 1\n")
    git("add", ".")
    git("commit", "-q", "-m", "inicio")
    v = version_codigo(tmp_path)
    assert len(v["codigo_commit"]) >= 7 and v["codigo_sucio"] is False
    (tmp_path / "evidence").mkdir()
    (tmp_path / "evidence" / "x.json").write_text("{}")
    assert version_codigo(tmp_path)["codigo_sucio"] is False
    (tmp_path / "app.py").write_text("x = 2\n")
    assert version_codigo(tmp_path)["codigo_sucio"] is True


def test_fuera_de_un_repositorio_no_falla(tmp_path):
    assert version_codigo(tmp_path) == {"codigo_commit": None, "codigo_sucio": None}

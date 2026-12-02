"""
verificar_readme: rutas y scripts del README; un script sin argparse no se ejecuta.
"""

from scripts.verificar_readme import extraer, verificar

README = """
# Proyecto
```bash
python scripts/con_ayuda.py --x 1
python scripts/sin_ayuda.py
python scripts/no_existe.py
```
Vea `docs/guia.md`, `docs/falta.md`, `https://ejemplo.cl/a.md` y `evidence/*.json`.
```text
├── modulo.py
```
"""


def test_extrae_scripts_y_rutas_sin_urls_ni_comodines():
    scripts, rutas = extraer(README)
    assert scripts == ["scripts/con_ayuda.py", "scripts/no_existe.py", "scripts/sin_ayuda.py"]
    assert rutas == ["docs/falta.md", "docs/guia.md", "modulo.py"]


def test_verifica_existencia_y_help(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guia.md").write_text("x")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "modulo.py").write_text("x = 1")
    (tmp_path / "scripts" / "con_ayuda.py").write_text("import argparse\nargparse.ArgumentParser().parse_args()\n")
    (tmp_path / "scripts" / "sin_ayuda.py").write_text("open('efecto.txt', 'w').write('x')\n")
    (tmp_path / "README.md").write_text(README, encoding="utf-8")
    estados = {nombre: estado for _, nombre, estado in verificar(tmp_path / "README.md", tmp_path)}
    assert estados["scripts/con_ayuda.py"] == "ok" and estados["scripts/no_existe.py"] == "NO EXISTE"
    assert estados["scripts/sin_ayuda.py"].startswith("sin --help") and not (tmp_path / "efecto.txt").exists()
    assert estados["docs/guia.md"] == "ok" and estados["docs/falta.md"] == "NO EXISTE" and estados["modulo.py"] == "ok"

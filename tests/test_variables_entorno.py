"""
El código solo lee variables de entorno de la lista permitida de src/config.py.
Las claves de proveedores heredados (VARIABLES_HEREDADAS) solo puede leerlas src/config.py.
"""
import ast
import re
from pathlib import Path

from src.config import VARIABLES_HEREDADAS, VARIABLES_PERMITIDAS

RAIZ = Path(__file__).resolve().parent.parent
SECRETA = re.compile(r"KEY|SECRET|PASSWORD|(^|_)TOKEN($|_)", re.I)


def _es_environ(nodo):
    return isinstance(nodo, ast.Attribute) and nodo.attr == "environ" or isinstance(nodo, ast.Name) and nodo.id == "environ"


def accesos(codigo: str):
    """(nombre de variable, línea) de cada getenv / environ.get / environ[...] / setdefault con literal; y volcados."""
    for n in ast.walk(ast.parse(codigo)):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            f = n.func
            lectura = f.attr == "getenv" or (f.attr in ("get", "setdefault", "pop") and _es_environ(f.value))
            if lectura and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                yield n.args[0].value, n.lineno
            elif lectura:
                yield "<dinámica>", n.lineno
        if isinstance(n, ast.Subscript) and _es_environ(n.value):
            clave = n.slice.value if isinstance(n.slice, ast.Constant) else "<dinámica>"
            yield clave, n.lineno
        # print(os.environ) / print(dict(os.environ)) / os.environ.items() expuestos
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("print", "repr", "str"):
            if any(_es_environ(a) or isinstance(a, ast.Call) and any(_es_environ(b) for b in a.args) for a in n.args):
                yield "<volcado de environ>", n.lineno


def archivos():
    for carpeta in ("src", "scripts", "pages"):
        yield from (RAIZ / carpeta).rglob("*.py")
    yield RAIZ / "app.py"


def violaciones(ruta: Path, codigo: str):
    propio = ruta.resolve() == (RAIZ / "src" / "config.py").resolve()
    for nombre, linea in accesos(codigo):
        if nombre in VARIABLES_PERMITIDAS or (propio and nombre in VARIABLES_HEREDADAS):
            continue
        yield f"{ruta.relative_to(RAIZ)}:{linea} {nombre}" + (" (secreta)" if SECRETA.search(nombre) else "")


def test_solo_variables_permitidas():
    encontradas = [v for r in archivos() for v in violaciones(r, r.read_text(encoding="utf-8"))]
    assert encontradas == []


def test_la_unica_clave_permitida_es_la_del_llm():
    assert [v for v in VARIABLES_PERMITIDAS if SECRETA.search(v)] == ["OPENAI_API_KEY"]


def test_detecta_clave_heredada_fuera_de_config():
    falso = RAIZ / "scripts" / "falso.py"
    codigo = 'import os\nos.getenv("OPENROUTER_API_KEY")\nos.environ["GROQ_API_KEY"] = ""\nprint(os.environ)\n'
    assert len(list(violaciones(falso, codigo))) == 3
    assert list(violaciones(RAIZ / "src" / "config.py", 'import os\nos.getenv("OPENROUTER_API_KEY")\n')) == []

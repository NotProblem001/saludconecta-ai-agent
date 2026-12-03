"""
Auditoría de solo lectura de documentos .docx, .pptx y .md: marcadores pendientes, cifras obsoletas (de
docs/CIFRAS_OBSOLETAS.json, con el valor vigente de docs/CIFRAS_VIGENTES.md) y presencia de secciones que pide la
pauta EP3. Extrae el texto con zipfile y xml.etree (sin dependencias nuevas) y nunca modifica los archivos.

Uso:
    python scripts/auditar_documentos.py entrega_ep2/*.docx entrega_ep2/*.pptx [--salida docs/AUDITORIA_DOCUMENTOS_EP2.md]
"""

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

RAIZ = Path(__file__).resolve().parent.parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
MARCADORES = ["[NOMBRE", "A COMPLETAR", "[Completar", "[Redactar", "[Conclusión", "[Sección a redactar", "[Agregar"]
SECCIONES = {
    "declaración de uso de IA": r"declaraci[oó]n\s+(de(l)?\s+)?(uso\s+de\s+)?(la\s+)?(IA|inteligencia artificial)",
    "reflexión individual": r"reflexi[oó]n(es)?\s+individual",
    "referencias APA": r"[A-ZÁÉÍÓÚ][\w'-]+,\s+[A-Z]\.(\s?[A-Z]\.)*\s*(,|&|y)?.{0,120}?\(\d{4}[a-z]?\)",
    "capturas o figuras": r"\b(captura|figura|imagen)\s*\d*",
}


def bloques_docx(ruta: Path):
    """[(ubicación, texto)] por párrafo; la ubicación es el último título visto."""
    with zipfile.ZipFile(ruta) as z:
        raiz = ElementTree.fromstring(z.read("word/document.xml"))
        imagenes = sum(1 for n in z.namelist() if n.startswith("word/media/"))
    salida, seccion = [], "inicio del documento"
    for p in raiz.iter(f"{W}p"):
        texto = "".join(t.text or "" for t in p.iter(f"{W}t")).strip()
        estilo = p.find(f"{W}pPr/{W}pStyle")
        nombre = (estilo.get(f"{W}val") if estilo is not None else "") or ""
        corridas = [r for r in p.iter(f"{W}r") if "".join(t.text or "" for t in r.iter(f"{W}t")).strip()]
        # Sin estilos de título, un párrafo corto todo en negrita y sin punto final se toma como título
        negrita = bool(corridas) and all(r.find(f"{W}rPr/{W}b") is not None for r in corridas)
        if texto and (re.match(r"(heading|t[ií]tulo|title)", nombre, re.I)
                      or (negrita and len(texto) <= 90 and not texto.endswith((".", ":")) and not texto.startswith("["))):
            seccion = texto[:80]
        if texto:
            salida.append((f"sección «{seccion}»", texto))
    return salida, imagenes


def bloques_pptx(ruta: Path):
    with zipfile.ZipFile(ruta) as z:
        nombres = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                         key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)))
        imagenes = sum(1 for n in z.namelist() if n.startswith("ppt/media/"))
        salida = []
        for n in nombres:
            raiz = ElementTree.fromstring(z.read(n))
            numero = re.search(r"slide(\d+)", n).group(1)
            for p in raiz.iter(f"{A}p"):
                texto = "".join(t.text or "" for t in p.iter(f"{A}t")).strip()
                if texto:
                    salida.append((f"diapositiva {numero}", texto))
    return salida, imagenes


def bloques_md(ruta: Path):
    salida, seccion = [], "inicio del documento"
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.startswith("#"):
            seccion = linea.lstrip("#").strip()[:80]
        if linea.strip():
            salida.append((f"sección «{seccion}»", linea.strip()))
    imagenes = len(re.findall(r"!\[[^\]]*\]\(", ruta.read_text(encoding="utf-8")))
    return salida, imagenes


def vigentes(ruta: Path = RAIZ / "docs" / "CIFRAS_VIGENTES.md") -> dict:
    """{clave: valor} de la tabla de cifras vigentes."""
    if not ruta.exists():
        return {}
    filas = re.findall(r"^\| `([^`]+)` \| [^|]+ \| ([^|]+) \|", ruta.read_text(encoding="utf-8"), re.M)
    return {k: v.strip() for k, v in filas}


def auditar(ruta: Path, obsoletas: list, vigente: dict) -> dict:
    lector = {".docx": bloques_docx, ".pptx": bloques_pptx, ".md": bloques_md}[ruta.suffix.lower()]
    bloques, imagenes = lector(ruta)
    marcadores, cifras = [], []
    for ubicacion, texto in bloques:
        for m in MARCADORES:
            if m.lower() in texto.lower():
                marcadores.append({"ubicacion": ubicacion, "marcador": m, "extracto": texto[:80]})
        for c in obsoletas:
            hallado = re.search(c["patron"], texto, re.IGNORECASE)
            if hallado and (not c.get("contexto") or re.search(c["contexto"], texto, re.IGNORECASE)):
                inicio = max(0, hallado.start() - 30)
                cifras.append({"ubicacion": ubicacion, "id": c["id"], "valor": hallado.group(0), "extracto": texto[inicio:inicio + 80],
                               "motivo": c["motivo"], "vigente": vigente.get(c["cifra_vigente"], c["cifra_vigente"])})
    todo = "\n".join(t for _, t in bloques)
    secciones = {nombre: bool(re.search(patron, todo, re.IGNORECASE)) for nombre, patron in SECCIONES.items()}
    secciones["capturas o figuras"] = secciones["capturas o figuras"] or imagenes > 0
    return {"archivo": ruta, "parrafos": len(bloques), "imagenes": imagenes, "marcadores": marcadores, "cifras": cifras,
            "secciones": secciones}


def informe(resultados: list) -> str:
    celda = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    out = ["# Auditoría de documentos", "",
           "Generado por `python scripts/auditar_documentos.py` (solo lectura: extrae texto con zipfile y xml, no modifica "
           "los archivos). Cifras obsoletas según `docs/CIFRAS_OBSOLETAS.json`; valor vigente de `docs/CIFRAS_VIGENTES.md`.", "",
           "## Resumen", "", "| Archivo | Párrafos | Imágenes | Marcadores pendientes | Cifras obsoletas |", "|---|---:|---:|---:|---:|",
           *[f"| `{r['archivo'].name}` | {r['parrafos']} | {r['imagenes']} | {len(r['marcadores'])} | {len(r['cifras'])} |" for r in resultados], ""]
    for r in resultados:
        out += [f"## {r['archivo'].name}", "", "### (a) Marcadores pendientes", ""]
        out += (["| Ubicación | Marcador | Extracto (80 caracteres) |", "|---|---|---|",
                 *[f"| {celda(m['ubicacion'])} | `{m['marcador']}` | {celda(m['extracto'])} |" for m in r["marcadores"]]]
                if r["marcadores"] else ["Ninguno."])
        out += ["", "### (b) Cifras obsoletas", ""]
        out += (["| Ubicación | Valor | Extracto | Motivo | Valor vigente |", "|---|---|---|---|---|",
                 *[f"| {celda(c['ubicacion'])} | {celda(c['valor'])} | {celda(c['extracto'])} | {celda(c['motivo'])} | {celda(c['vigente'])} |"
                   for c in r["cifras"]]]
                if r["cifras"] else ["Ninguna."])
        out += ["", "### (c) Secciones que pide la pauta EP3 (presencia)", "",
                "Presente = el título o el patrón aparece en el texto (o hay imágenes, para capturas); no indica si el "
                "contenido está completo: un marcador pendiente en esa sección aparece en (a).", "",
                "| Sección | Presente |", "|---|---|",
                *[f"| {s} | {'sí' if v else 'no'} |" for s, v in r["secciones"].items()], ""]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("rutas", nargs="+")
    parser.add_argument("--salida", default=None, help="archivo Markdown del informe (por defecto, la salida estándar)")
    parser.add_argument("--obsoletas", default=str(RAIZ / "docs" / "CIFRAS_OBSOLETAS.json"))
    args = parser.parse_args()
    obsoletas = json.loads(Path(args.obsoletas).read_text(encoding="utf-8"))["cifras"]
    resultados = [auditar(Path(r), obsoletas, vigentes()) for r in args.rutas]
    texto = informe(resultados)
    if args.salida:
        Path(args.salida).write_text(texto + "\n", encoding="utf-8")
    else:
        sys.stdout.reconfigure(errors="replace")
        print(texto)
    for r in resultados:
        print(f"{r['archivo'].name}: {len(r['marcadores'])} marcadores, {len(r['cifras'])} cifras obsoletas, "
              f"secciones presentes {sum(r['secciones'].values())}/{len(r['secciones'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

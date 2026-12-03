"""
auditar_documentos: marcadores, cifras obsoletas con ubicación y presencia de secciones en docx, pptx y md de juguete;
los archivos no se modifican.
"""

import hashlib
import zipfile

from scripts.auditar_documentos import auditar

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
OBSOLETAS = [
    {"id": "pruebas", "patron": r"\b19[28]\s+pruebas", "motivo": "EP2", "cifra_vigente": "pruebas"},
    {"id": "umbral", "patron": r"\b0[.,]75\b", "contexto": "umbral|e5", "motivo": "umbral EP2", "cifra_vigente": "umbral_e5"},
]
VIGENTES = {"pruebas": "324 / 1", "umbral_e5": "0,89"}


def parrafo(texto, estilo=None):
    p_pr = f'<w:pPr><w:pStyle w:val="{estilo}"/></w:pPr>' if estilo else ""
    return f"<w:p>{p_pr}<w:r><w:t>{texto}</w:t></w:r></w:p>"


def docx(ruta, parrafos, imagen=False):
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("word/document.xml", f"<w:document {W}><w:body>{''.join(parrafos)}</w:body></w:document>")
        if imagen:
            z.writestr("word/media/image1.png", b"png")


def pptx(ruta, diapositivas):
    with zipfile.ZipFile(ruta, "w") as z:
        for i, textos in enumerate(diapositivas, 1):
            cuerpo = "".join(f"<a:p><a:r><a:t>{t}</a:t></a:r></a:p>" for t in textos)
            z.writestr(f"ppt/slides/slide{i}.xml", f"<p:sld {A} xmlns:p='p'><p:cSld>{cuerpo}</p:cSld></p:sld>")


def test_docx_marcadores_cifras_y_secciones(tmp_path):
    ruta = tmp_path / "informe.docx"
    docx(ruta, [parrafo("Resultados", "Heading1"), parrafo("Se ejecutaron 198 pruebas con el umbral 0,75 de e5."),
                parrafo("Conclusiones", "Heading1"), parrafo("[Conclusión a redactar por el equipo]"),
                parrafo("Declaración de uso de IA"), parrafo("Pérez, J. (2024). Título. Editorial.")], imagen=True)
    antes = hashlib.sha256(ruta.read_bytes()).hexdigest()
    r = auditar(ruta, OBSOLETAS, VIGENTES)
    assert hashlib.sha256(ruta.read_bytes()).hexdigest() == antes
    assert [(c["id"], c["ubicacion"], c["vigente"]) for c in r["cifras"]] == [
        ("pruebas", "sección «Resultados»", "324 / 1"), ("umbral", "sección «Resultados»", "0,89")]
    assert r["marcadores"][0]["ubicacion"] == "sección «Conclusiones»" and r["marcadores"][0]["marcador"] == "[Conclusión"
    assert r["secciones"] == {"declaración de uso de IA": True, "reflexión individual": False, "referencias APA": True,
                              "capturas o figuras": True}


def test_pptx_por_diapositiva_y_contexto_obligatorio(tmp_path):
    ruta = tmp_path / "presentacion.pptx"
    pptx(ruta, [["Portada"], ["Se usó un descuento de 0,75 en la tarifa"], ["Umbral de abstención 0.75", "A COMPLETAR POR EL EQUIPO"]])
    r = auditar(ruta, OBSOLETAS, VIGENTES)
    assert [(c["id"], c["ubicacion"]) for c in r["cifras"]] == [("umbral", "diapositiva 3")]
    assert [(m["marcador"], m["ubicacion"]) for m in r["marcadores"]] == [("A COMPLETAR", "diapositiva 3")]
    assert not r["secciones"]["declaración de uso de IA"]


def test_md(tmp_path):
    ruta = tmp_path / "notas.md"
    ruta.write_text("# Reflexión individual\nTexto [Agregar cifra]\n![figura](x.png)\n", encoding="utf-8")
    r = auditar(ruta, OBSOLETAS, VIGENTES)
    assert r["marcadores"][0]["ubicacion"] == "sección «Reflexión individual»"
    assert r["secciones"]["reflexión individual"] and r["secciones"]["capturas o figuras"]

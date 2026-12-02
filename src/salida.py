"""
Separa la respuesta para el paciente del razonamiento interno del LLM.

El prompt pide `<razonamiento>…</razonamiento><respuesta>…</respuesta>`. Si el proveedor no respeta el
formato, un respaldo elimina los bloques de análisis ("Análisis CoT", "Paso 1…"). En ningún caso el
razonamiento llega al paciente; queda en la traza, enmascarado por el exportador.
"""

import re
from typing import Tuple

_RESPUESTA = re.compile(r"<respuesta>(.*?)(?:</respuesta>|$)", re.DOTALL | re.IGNORECASE)
_RAZONAMIENTO = re.compile(r"<razonamiento>(.*?)(?:</razonamiento>|(?=<respuesta>)|$)", re.DOTALL | re.IGNORECASE)
# Encabezados y pasos del análisis que algunos modelos escriben en texto plano
_CABECERA = re.compile(
    r"^\s*[#*\[\-]*\s*(an[aá]lisis\s+(cot|interno)|chain[- ]of[- ]thought|razonamiento(\s+interno)?)\b.*$",
    re.IGNORECASE,
)
_PASO = re.compile(r"^\s*[-*•]*\s*\**\s*paso\s*\d", re.IGNORECASE)
_ETIQUETA_RESPUESTA = re.compile(r"^\s*[\[*#]*\s*respuesta(\s+al\s+paciente)?\s*[\]:*]*\s*$", re.IGNORECASE)
_ETIQUETAS = re.compile(r"</?(razonamiento|respuesta)>", re.IGNORECASE)


def contiene_razonamiento(texto: str) -> bool:
    """True si el texto muestra análisis interno: etiquetas, encabezados de CoT o pasos numerados."""
    lineas = (texto or "").splitlines()
    return bool(_ETIQUETAS.search(texto or "")) or any(_CABECERA.match(l) or _PASO.match(l) for l in lineas)


def separar_razonamiento(texto: str) -> Tuple[str, str, str]:
    """Retorna (respuesta, razonamiento, formato) con formato en {"etiquetas", "respaldo", "sin_razonamiento"}."""
    texto = (texto or "").strip()
    respuesta = _RESPUESTA.search(texto)
    if respuesta:
        razonamiento = _RAZONAMIENTO.search(texto)
        return (_limpiar(respuesta.group(1)), razonamiento.group(1).strip() if razonamiento else "", "etiquetas")
    if not contiene_razonamiento(texto):
        # Los few-shots citan la respuesta entre comillas y el modelo a veces las imita
        return _limpiar(texto), "", "sin_razonamiento"

    descartadas = [m.group(1).strip() for m in _RAZONAMIENTO.finditer(texto)]
    texto = _RAZONAMIENTO.sub("", texto)
    conservadas = []
    en_analisis = False
    for linea in texto.splitlines():
        if _CABECERA.match(linea) or _PASO.match(linea):
            en_analisis = True
            descartadas.append(linea)
            continue
        if _ETIQUETA_RESPUESTA.match(linea):
            en_analisis = False
            continue
        # Las líneas que continúan un paso (sangría o viñeta) son parte del análisis hasta una línea en blanco
        if en_analisis and linea.strip() and (linea[:1].isspace() or linea.lstrip()[:1] in "-*•"):
            descartadas.append(linea)
            continue
        if not linea.strip():
            en_analisis = False
        conservadas.append(linea)
    return _limpiar("\n".join(conservadas)), "\n".join(descartadas).strip(), "respaldo"


def _limpiar(texto: str) -> str:
    return _ETIQUETAS.sub("", texto).strip().strip('"').strip()

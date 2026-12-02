"""
Separa la respuesta para el paciente del razonamiento interno del LLM.

El prompt pide `<razonamiento>…</razonamiento><respuesta>…</respuesta>`. Lista permitida: al paciente solo llega el
contenido de <respuesta>. Si el proveedor no respeta el formato, un respaldo elimina los bloques internos
(<razonamiento_interno>, <think>, <tool_call>…, bloques de código con llamadas a función) y las líneas de análisis
("Análisis CoT", "Paso 1…"); si aun así queda marcado interno, o no queda texto, se devuelve un mensaje seguro. En
ningún caso el razonamiento llega al paciente; queda en la traza, enmascarado por el exportador.
"""

import re
from typing import List, Tuple

# Etiquetas de razonamiento o de llamadas a herramientas que nunca deben llegar al paciente
_NOMBRES = r"(?:razonamiento\w*|thinking|think|tool_calls?|function_calls?|an[aá]lisis\w*|reasoning)"
_ETIQUETA_INTERNA = re.compile(r"<\s*/?\s*" + _NOMBRES + r"\b[^>]*>", re.IGNORECASE)
# Bloque cuyo contenido ya no tiene etiquetas internas: se quita de adentro hacia afuera para soportar anidadas
_BLOQUE = re.compile(r"<\s*(" + _NOMBRES + r")\b[^>]*>((?:(?!<\s*/?\s*" + _NOMBRES + r"\b).)*?)<\s*/\s*\1\s*>",
                     re.DOTALL | re.IGNORECASE)
# Etiqueta abierta sin cierre: se descarta hasta la siguiente línea en blanco
_ABIERTA = re.compile(r"<\s*" + _NOMBRES + r"\b[^>]*>.*?(?:\n\s*\n|$)", re.DOTALL | re.IGNORECASE)
_RESPUESTA = re.compile(r"<\s*respuesta\b[^>]*>(.*?)(?:<\s*/\s*respuesta\s*>|$)", re.DOTALL | re.IGNORECASE)
_MARCA_RESPUESTA = re.compile(r"<\s*/?\s*respuesta\b[^>]*>", re.IGNORECASE)
# Bloque de código con un JSON de llamada a función
_CODIGO_LLAMADA = re.compile(r"```[a-z]*\s*[\[{][^`]*?\"(?:name|function|tool|tool_calls?|arguments|function_call)\"[^`]*?```",
                             re.DOTALL | re.IGNORECASE)
# Llamada a una herramienta del agente escrita como código: consultar_disponibilidad_horas(especialidad=...)
_LLAMADA_HERRAMIENTA = re.compile(
    r"\b(?:consultar|reservar|cancelar|reprogramar|buscar|clasificar|generar|registrar|validar|seleccionar|solicitar|elegir)"
    r"_[a-z_]+\s*\(", re.IGNORECASE)
# Encabezados y pasos del análisis que algunos modelos escriben en texto plano
_CABECERA = re.compile(
    r"^\s*[#*\[\-]*\s*(an[aá]lisis\s+(cot|interno)|chain[- ]of[- ]thought|razonamiento(\s+interno)?)\b.*$",
    re.IGNORECASE,
)
_PASO = re.compile(r"^\s*[-*•]*\s*\**\s*paso\s*\d", re.IGNORECASE)
_ETIQUETA_RESPUESTA = re.compile(r"^\s*[\[*#]*\s*respuesta(\s+al\s+paciente)?\s*[\]:*]*\s*$", re.IGNORECASE)

MENSAJE_SEGURO = ("No pude generar una respuesta en este momento. Intente nuevamente en unos minutos o llame a la "
                  "Mesa Central al 600 000 1234.")


def contiene_razonamiento(texto: str) -> bool:
    """True si el texto muestra análisis o marcado interno: etiquetas de razonamiento, de respuesta o de llamadas a
    herramientas (con atributos, en mayúsculas o sin cerrar), bloques de código con llamadas a función, herramientas del
    agente escritas como código, encabezados de CoT o pasos numerados."""
    texto = texto or ""
    if (_ETIQUETA_INTERNA.search(texto) or _MARCA_RESPUESTA.search(texto) or _CODIGO_LLAMADA.search(texto)
            or _LLAMADA_HERRAMIENTA.search(texto)):
        return True
    return any(_CABECERA.match(l) or _PASO.match(l) for l in texto.splitlines())


def _quitar_bloques(texto: str) -> Tuple[str, List[str]]:
    """Quita bloques internos (anidados o sin cerrar) y bloques de código con llamadas; devuelve (texto, descartados)."""
    descartados = []
    while (m := _BLOQUE.search(texto)):
        descartados.append(m.group(2).strip())
        texto = texto[:m.start()] + "\n" + texto[m.end():]
    for patron in (_ABIERTA, _CODIGO_LLAMADA):
        descartados += [m.group(0).strip() for m in patron.finditer(texto)]
        texto = patron.sub("\n", texto)
    descartados += [m.group(0) for m in _ETIQUETA_INTERNA.finditer(texto)]  # cierres sueltos
    return _ETIQUETA_INTERNA.sub("", texto), [d for d in descartados if d]


def separar_razonamiento(texto: str) -> Tuple[str, str, str]:
    """Retorna (respuesta, razonamiento, formato) con formato en
    {"etiquetas", "respaldo", "sin_razonamiento", "degradado"}."""
    texto = (texto or "").strip()
    respuesta = _RESPUESTA.search(texto)
    if respuesta:
        fuera, descartados_fuera = _quitar_bloques(texto[:respuesta.start()] + texto[respuesta.end():])
        cuerpo, descartados = _quitar_bloques(respuesta.group(1))
        return _verificar(cuerpo, "\n".join(descartados_fuera + [fuera.strip()] + descartados).strip(), "etiquetas")
    if not contiene_razonamiento(texto):
        # Los few-shots citan la respuesta entre comillas y el modelo a veces las imita
        return _limpiar(texto), "", "sin_razonamiento"

    texto, descartadas = _quitar_bloques(texto)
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
    return _verificar("\n".join(conservadas), "\n".join(descartadas).strip(), "respaldo")


def _verificar(respuesta: str, razonamiento: str, formato: str) -> Tuple[str, str, str]:
    """Si tras limpiar queda marcado interno o nada, el paciente recibe MENSAJE_SEGURO (formato "degradado")."""
    respuesta = _limpiar(respuesta)
    if not respuesta or contiene_razonamiento(respuesta):
        return MENSAJE_SEGURO, "\n".join(x for x in (razonamiento, respuesta) if x), "degradado"
    return respuesta, razonamiento, formato


# Afirmaciones diagnósticas categóricas: el asistente orienta, no diagnostica (Ley 20.584)
_DIAGNOSTICO = re.compile(
    r"\b(usted|ud\.?)\s+(tiene|padece|sufre\s+de|presenta)\s+(una?\s+|un\s+cuadro\s+de\s+)?"
    r"(neumon[ií]a|gripe|influenza|covid|bronquitis|infarto|diabetes|c[aá]ncer|tumor|apendicitis|infecci[oó]n|"
    r"hipertensi[oó]n|asma|depresi[oó]n)"
    r"|\b(su|el)\s+diagn[oó]stico\s+(es|ser[ií]a|corresponde\s+a)\b",
    re.IGNORECASE,
)


def revisar_salida(texto: str) -> List[str]:
    """Motivos por los que un texto del LLM no puede llegar tal cual al paciente: razonamiento, pii, diagnostico."""
    from src.observabilidad.mascara import enmascarar_texto  # import diferido: mascara importa la configuración
    motivos = []
    if contiene_razonamiento(texto):
        motivos.append("razonamiento")
    if enmascarar_texto(texto) != texto:
        motivos.append("pii")
    if _DIAGNOSTICO.search(texto or ""):
        motivos.append("diagnostico")
    return motivos


def _limpiar(texto: str) -> str:
    return re.sub(r"\n{3,}", "\n\n", _MARCA_RESPUESTA.sub("", texto)).strip().strip('"').strip()

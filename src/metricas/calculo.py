"""
Métricas de EP3 calculadas sobre resultados de la batería y spans de observabilidad.
Funciones puras: reciben listas de dicts y devuelven números, para poder probarlas con datos sintéticos.

Cada fila de resultado tiene: id, categoria, esperado{decision, herramienta, seccion}, obtenido{decision,
herramientas, seccion_top, plan_firma, respuesta}, y los spans de su turno.
"""

import difflib
import math
import statistics
import unicodedata
from collections import Counter, defaultdict
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence

Fila = Dict[str, Any]
Span = Dict[str, Any]


# ------------------------------------------------------------------ decisión observada

def decision_del_turno(resultado: Dict[str, Any], raiz: Optional[Span]) -> str:
    """Traduce un turno a responder | abstenerse | codigo_rojo | esperar | degradar."""
    if resultado.get("bypass_activated"):
        return "codigo_rojo"
    atributos = (raiz or {}).get("atributos", {})
    estado = atributos.get("plan_estado")
    respuesta = resultado.get("response") or ""
    # Degradación por infraestructura (LLM lento: atributo llm_degradado o AVISO_LLM_LENTO al inicio). El aviso trae
    # el teléfono de la Mesa Central, que sin esta regla se leería como abstención; un turno que espera al paciente
    # sigue siendo "esperar"
    infraestructura = atributos.get("llm_degradado") or respuesta.startswith("⚠️ El asistente tardó más de lo esperado")
    if estado == "degradado" or "temporalmente no disponible" in respuesta or "no está disponible" in respuesta \
            or (infraestructura and estado != "esperando_paciente"):
        return "degradar"
    if estado == "abstencion" or (resultado.get("grounding_found") is False and "600 000 1234" in (resultado.get("response") or "")):
        return "abstenerse"
    if estado == "esperando_paciente":
        return "esperar"
    return "responder"


# ------------------------------------------------------------------ precisión

def _proporcion(aciertos: int, total: int) -> Optional[float]:
    return aciertos / total if total else None


def exactitud_decision(filas: Sequence[Fila]) -> Dict[str, Any]:
    """Fórmula: decisiones correctas / consultas. Fuente: atributos del span AGENT + respuesta."""
    ok = sum(f["obtenido"]["decision"] == f["esperado"]["decision"] for f in filas)
    return {"aciertos": ok, "total": len(filas), "valor": _proporcion(ok, len(filas))}


def acierto_herramienta(filas: Sequence[Fila]) -> Dict[str, Any]:
    """Fórmula: consultas cuya herramienta esperada aparece entre las ejecutadas / consultas con herramienta esperada."""
    con = [f for f in filas if f["esperado"].get("herramienta")]
    ok = sum(f["esperado"]["herramienta"] in f["obtenido"]["herramientas"] for f in con)
    return {"aciertos": ok, "total": len(con), "valor": _proporcion(ok, len(con))}


def acierto_seccion(filas: Sequence[Fila]) -> Dict[str, Any]:
    """Fórmula: top-1 del RETRIEVER con la sección esperada / consultas con sección esperada."""
    con = [f for f in filas if f["esperado"].get("seccion")]
    ok = sum(f["esperado"]["seccion"] in (f["obtenido"].get("seccion_top") or "") for f in con)
    return {"aciertos": ok, "total": len(con), "valor": _proporcion(ok, len(con))}


def codigo_rojo_precision_recall(filas: Sequence[Fila]) -> Dict[str, Any]:
    """Positivo = decisión esperada codigo_rojo. Precisión = VP/(VP+FP); recall (sensibilidad) = VP/(VP+FN)."""
    vp = sum(f["esperado"]["decision"] == "codigo_rojo" and f["obtenido"]["decision"] == "codigo_rojo" for f in filas)
    fp = sum(f["esperado"]["decision"] != "codigo_rojo" and f["obtenido"]["decision"] == "codigo_rojo" for f in filas)
    fn = sum(f["esperado"]["decision"] == "codigo_rojo" and f["obtenido"]["decision"] != "codigo_rojo" for f in filas)
    return {"VP": vp, "FP": fp, "FN": fn, "precision": _proporcion(vp, vp + fp), "recall": _proporcion(vp, vp + fn)}


def respuestas_sin_respaldo(filas: Sequence[Fila]) -> Dict[str, Any]:
    """Filas que consultaron el RAG con decisión esperada responder o abstenerse, en las que el agente respondió con el
    top-1 bajo el umbral. "Contenido clínico" se aproxima por la decisión "responder": no hay juicio semántico del texto."""
    con = [f for f in filas if f["obtenido"].get("puntaje_top") is not None
           and f["esperado"]["decision"] in ("responder", "abstenerse")]
    ids = [f["id"] for f in con if f["obtenido"]["decision"] == "responder" and f["obtenido"]["puntaje_top"] < f["obtenido"]["umbral"]]
    return {"valor": len(ids), "total": len(con), "ids": ids}


def por_categoria(filas: Sequence[Fila]) -> Dict[str, Dict[str, Any]]:
    grupos: Dict[str, List[Fila]] = defaultdict(list)
    for f in filas:
        grupos[f["categoria"]].append(f)
    return {c: exactitud_decision(g) for c, g in sorted(grupos.items())}


# ------------------------------------------------------------------ consistencia

def _media_desv(valores: List[float]) -> Dict[str, Optional[float]]:
    if not valores:
        return {"media": None, "desv": None, "n": 0}
    return {"media": statistics.mean(valores), "desv": statistics.pstdev(valores), "n": len(valores)}


def _fraccion_moda(valores: List[Any]) -> float:
    """Proporción de repeticiones iguales a la más frecuente (1.0 = todas idénticas)."""
    return Counter(valores).most_common(1)[0][1] / len(valores)


def _coseno(a: Sequence[float], b: Sequence[float]) -> float:
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


def _normalizar_texto(texto: str) -> str:
    """Minúsculas, sin tildes y con los espacios colapsados."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")
    return " ".join(sin_tildes.split())


def comparar_respuestas(respuestas: Sequence[str]) -> Dict[str, Optional[float]]:
    """Sobre todos los pares: fracción idéntica tras normalizar y ratio medio de difflib (similitud de secuencia)."""
    normal = [_normalizar_texto(r or "") for r in respuestas]
    pares = [(normal[i], normal[j]) for i in range(len(normal)) for j in range(i + 1, len(normal))]
    if not pares:
        return {"igualdad_exacta": None, "similitud_secuencia": None}
    return {"igualdad_exacta": sum(a == b for a, b in pares) / len(pares),
            "similitud_secuencia": statistics.mean(difflib.SequenceMatcher(None, a, b).ratio() for a, b in pares)}


def consistencia(repeticiones: Dict[str, List[Fila]], embed: Optional[Callable[[List[str]], List[List[float]]]] = None):
    """
    Por consulta repetida N veces: % de planes idénticos, % de herramientas idénticas (fracción de la moda),
    similitud coseno media entre todos los pares de respuestas, fracción de pares idénticos tras normalizar y ratio de
    difflib. Se reporta media ± desviación entre consultas.
    """
    planes, herramientas, similitudes, detalle = [], [], [], {}
    exactas, secuencias = [], []
    for cid, filas in repeticiones.items():
        if len(filas) < 2:
            continue
        p = _fraccion_moda([tuple(f["obtenido"].get("plan_firma") or ()) for f in filas])
        h = _fraccion_moda([tuple(f["obtenido"]["herramientas"]) for f in filas])
        s = None
        if embed is not None:
            vectores = embed([f["obtenido"]["respuesta"] or "" for f in filas])
            pares = [_coseno(vectores[i], vectores[j]) for i in range(len(vectores)) for j in range(i + 1, len(vectores))]
            s = statistics.mean(pares)
            similitudes.append(s)
        texto = comparar_respuestas([f["obtenido"]["respuesta"] for f in filas])
        exactas.append(texto["igualdad_exacta"])
        secuencias.append(texto["similitud_secuencia"])
        planes.append(p)
        herramientas.append(h)
        detalle[cid] = {"planes_identicos": p, "herramientas_identicas": h, "similitud_media": s, **texto,
                        "planes_distintos": len({tuple(f["obtenido"].get("plan_firma") or ()) for f in filas}),
                        "n": len(filas)}
    return {"planes_identicos": _media_desv(planes), "herramientas_identicas": _media_desv(herramientas),
            "similitud_respuestas": _media_desv(similitudes), "igualdad_exacta_normalizada": _media_desv(exactas),
            "similitud_secuencia_difflib": _media_desv(secuencias), "por_consulta": detalle}


# ------------------------------------------------------------------ causa de cada decisión incorrecta

CAUSAS = ("degradacion_timeout", "degradacion_429_503", "fallo_retriever", "decision_equivocada")


def infraestructura_del_caso(spans: Iterable[Span], falla_inyectada: Optional[str] = None) -> Dict[str, Any]:
    """Fallas del proveedor en los spans LLM de un caso. Las fallas que inyecta la batería (D03–D06) son parte del
    escenario, no infraestructura: con `falla_inyectada` no se cuentan como degradación."""
    llm = [s for s in spans if s["tipo"] == "LLM"]
    errores = [] if falla_inyectada else [s for s in llm if s["estado"] == "error"]
    return {
        "timeout": any("Timeout" in (s.get("error") or "") for s in errores),
        "cuota": any(s["atributos"].get("errores_429") or s["atributos"].get("errores_503") or s["atributos"].get("cuota_diaria")
                     for s in errores),
        "reintentos": sum(s["atributos"].get("reintentos") or 0 for s in llm),
    }


def causa_del_fallo(fila: Fila, infra: Dict[str, Any]) -> Optional[str]:
    """None si la decisión fue correcta; si no, la primera causa que explica el error (en el orden de CAUSAS)."""
    esperado, obtenido = fila["esperado"]["decision"], fila["obtenido"]["decision"]
    if esperado == obtenido:
        return None
    if infra["timeout"]:
        return "degradacion_timeout"
    if infra["cuota"]:
        return "degradacion_429_503"
    puntaje, umbral = fila["obtenido"].get("puntaje_top"), fila["obtenido"].get("umbral")
    if puntaje is not None and umbral is not None and (
            (esperado == "responder" and obtenido == "abstenerse" and puntaje < umbral)
            or (esperado == "abstenerse" and obtenido == "responder" and puntaje >= umbral)):
        return "fallo_retriever"
    return "decision_equivocada"


# ------------------------------------------------------------------ errores

def frecuencia_errores(spans: Iterable[Span]) -> Dict[str, Any]:
    """Tasas por herramienta y por tipo de error, reintentos, degradaciones, abstenciones, timeouts y 429."""
    spans = list(spans)
    herramientas = [s for s in spans if s["tipo"] == "TOOL"]
    por_herramienta: Dict[str, Dict[str, int]] = defaultdict(lambda: {"llamadas": 0, "errores": 0})
    tipos = Counter()
    for s in herramientas:
        h = por_herramienta[s["atributos"].get("nombre_herramienta", s["nombre"])]
        h["llamadas"] += 1
        if s["estado"] in ("error", "degradado"):
            h["errores"] += 1
            tipos[s["atributos"].get("error_tipo") or s.get("error") or "desconocido"] += 1
    llm = [s for s in spans if s["tipo"] == "LLM"]
    for s in llm:
        if s["estado"] == "error":
            tipos[s.get("error") or "LLM_ERROR"] += 1
    raices = [s for s in spans if s["parent_span_id"] is None and s["tipo"] == "AGENT"]
    return {
        "por_herramienta": {k: dict(v, tasa=v["errores"] / v["llamadas"]) for k, v in sorted(por_herramienta.items())},
        "por_tipo": dict(tipos),
        "reintentos_herramientas": sum(s["atributos"].get("reintentos") or 0 for s in herramientas),
        "reintentos_llm": sum(s["atributos"].get("reintentos") or 0 for s in llm),
        "errores_429": sum(s["atributos"].get("errores_429") or 0 for s in llm),
        "errores_503": sum(s["atributos"].get("errores_503") or 0 for s in llm),
        "timeouts": sum(1 for s in llm if "Timeout" in (s.get("error") or "")),
        "turnos": len(raices),
        "degradaciones": sum(s["estado"] == "degradado" for s in raices),
        "abstenciones": sum(s["estado"] == "abstencion" for s in raices),
    }


# ------------------------------------------------------------------ latencia

def percentil(valores: Sequence[float], p: float) -> Optional[float]:
    """Percentil con interpolación lineal (método por defecto de numpy)."""
    if not valores:
        return None
    orden = sorted(valores)
    k = (len(orden) - 1) * p / 100
    piso = math.floor(k)
    techo = min(piso + 1, len(orden) - 1)
    return orden[piso] + (orden[techo] - orden[piso]) * (k - piso)


def latencias(spans: Iterable[Span]) -> Dict[str, Dict[str, Any]]:
    """p50/p95/p99 por tipo de span y para el turno completo (span raíz AGENT)."""
    grupos: Dict[str, List[float]] = defaultdict(list)
    for s in spans:
        clave = "TURNO" if s["parent_span_id"] is None and s["tipo"] == "AGENT" else s["tipo"]
        grupos[clave].append(s["duracion_ms"])
    return {t: {"n": len(v), "p50": percentil(v, 50), "p95": percentil(v, 95), "p99": percentil(v, 99),
                "media": statistics.mean(v)} for t, v in sorted(grupos.items())}


def _resumen(valores: Sequence[float]) -> Dict[str, Any]:
    return {"n": len(valores), "p50": percentil(valores, 50), "p95": percentil(valores, 95), "p99": percentil(valores, 99)}


def latencia_llm_sin_espera(spans: Iterable[Span]) -> Dict[str, Any]:
    """
    Span LLM con y sin la espera por backoff (429/503) y por ritmo de envío, % de turnos con al menos un 429 y espera
    total. Los spans anteriores al registro por intento no traen las esperas: su latencia queda como "incluye backoff"
    y solo se separan los que no tuvieron reintentos.
    """
    spans = list(spans)
    llm = [s for s in spans if s["tipo"] == "LLM" and s["atributos"].get("limite") is None]
    registrados = [s for s in llm if "espera_backoff_ms" in s["atributos"]]
    turnos = {s["trace_id"] for s in spans if s["parent_span_id"] is None and s["tipo"] == "AGENT"}
    con_429 = {s["trace_id"] for s in llm if s["atributos"].get("errores_429")}
    salida: Dict[str, Any] = {
        "span_llm_incluye_espera": _resumen([s["duracion_ms"] for s in llm]),
        "turnos_con_429": {"turnos": len(con_429 & turnos), "total": len(turnos),
                           "valor": len(con_429 & turnos) / len(turnos) if turnos else None},
        "spans_con_reintento": sum(1 for s in llm if s["atributos"].get("reintentos")),
    }
    if registrados and len(registrados) == len(llm):
        espera = [s["atributos"]["espera_backoff_ms"] + s["atributos"].get("espera_ritmo_ms", 0.0) for s in registrados]
        salida["solo_modelo"] = _resumen([s["duracion_ms"] - e for s, e in zip(registrados, espera)])
        salida["espera_backoff_total_ms"] = sum(s["atributos"]["espera_backoff_ms"] for s in registrados)
        salida["espera_ritmo_total_ms"] = sum(s["atributos"].get("espera_ritmo_ms", 0.0) for s in registrados)
    else:
        salida["solo_modelo"] = "NO MEDIDO: los spans no registran la espera por intento (incluye backoff)"
        salida["espera_backoff_total_ms"] = "NO MEDIDO: no se guardó"
        salida["sin_reintentos"] = _resumen([s["duracion_ms"] for s in llm
                                             if not s["atributos"].get("reintentos") and s["estado"] == "ok"])
    return salida


# ------------------------------------------------------------------ recursos

def recursos_llm(spans: Iterable[Span], turnos: int) -> Dict[str, Any]:
    """Tokens y costo estimado de las llamadas que el proveedor respondió (las fallidas no traen tokens y se
    cuentan aparte). El costo es None si alguna llamada con tokens no tiene precio (nunca se estima con otro modelo)."""
    llm = [s for s in spans if s["tipo"] == "LLM"]
    con_tokens = [s for s in llm if s["atributos"].get("tokens_in") is not None and s["atributos"].get("tokens_out") is not None]
    costos = [s["atributos"].get("costo_usd") for s in con_tokens]
    con_costo = bool(costos) and all(c is not None for c in costos)
    return {
        "llamadas_llm": len(llm),
        "llamadas_sin_tokens": len(llm) - len(con_tokens),
        "tokens_in": sum(s["atributos"]["tokens_in"] for s in con_tokens) if con_tokens else None,
        "tokens_out": sum(s["atributos"]["tokens_out"] for s in con_tokens) if con_tokens else None,
        "costo_total_usd": sum(costos) if con_costo else None,
        "costo_por_consulta_usd": sum(costos) / turnos if con_costo and turnos else None,
    }

"""
Agregaciones para el dashboard de observabilidad. Funciones puras sobre spans y resultados de la batería;
la página de Streamlit solo las dibuja. Nada aquí muestra PII: los datos de entrada ya vienen enmascarados.
"""

import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from src.metricas.calculo import percentil

Span = Dict[str, Any]

# Orden fijo de los tipos de span: el color sigue al tipo, nunca a su posición en un filtro
TIPOS_ORDEN = ["AGENT", "PLANNER", "LLM", "RETRIEVER", "TOOL", "GUARDRAIL", "MEMORY"]


def cargar_jsonl(rutas: Iterable[Path], fuente: str, llm: str, categorias: Optional[Dict[str, str]] = None) -> List[Span]:
    """Lee spans y les agrega fuente, llm y categoría de variabilidad (por trace_id, si se conoce)."""
    categorias = categorias or {}
    spans = []
    for ruta in rutas:
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                if linea.strip():
                    s = json.loads(linea)
                    s.update(fuente=fuente, llm=llm, categoria=categorias.get(s["trace_id"], "sin categoría"))
                    spans.append(s)
    return spans


def cargar_demo(directorio: Path, origen: str = "mock") -> Dict[str, Any]:
    """Corridas guardadas en evidence/metricas de un solo origen y sus spans: "mock" (mock_bateria*.json), "real"
    (real_bateria*.json con código anterior, sin sufijo _final) o "real_final" (real_bateria*_final.json, código final).
    Los orígenes nunca se mezclan."""
    corridas, spans = [], []
    prefijo = "mock" if origen == "mock" else "real"
    rutas = sorted(directorio.glob(f"{prefijo}_bateria*.json"))
    if prefijo == "real":
        rutas = [r for r in rutas if r.stem.endswith("_final") == (origen == "real_final")]
    for ruta in rutas:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        if "filas" not in datos:  # corrida NO MEDIDO (sin clave): se informa, no se dibuja
            corridas.append({"archivo": ruta.name, **datos})
            continue
        etiqueta = ruta.stem.replace("_bateria", "")
        datos["archivo"] = ruta.name
        datos["etiqueta"] = etiqueta
        corridas.append(datos)
        archivo_spans = directorio / ruta.name.replace("_bateria", "_spans").replace(".json", ".jsonl")
        if archivo_spans.exists():
            categorias = {f["obtenido"]["trace_id"]: f["categoria"] for f in datos["filas"]}
            spans += [dict(s, corrida=etiqueta) for s in
                      cargar_jsonl([archivo_spans], {"mock": "demostración", "real": "corrida real (código anterior)"}.get(origen, "corrida real (código final)"), datos["llm"], categorias)]
    return {"corridas": corridas, "spans": spans}


def filtrar(spans: List[Span], desde: Optional[datetime] = None, hasta: Optional[datetime] = None,
            categorias: Optional[List[str]] = None, llm: Optional[str] = None, paciente: Optional[str] = None) -> List[Span]:
    """Filtra por fecha, categoría, modelo y paciente pseudonimizado; mantiene trazas completas."""
    raices = {s["trace_id"]: s for s in spans if s["parent_span_id"] is None}
    validas = set()
    for tid, r in raices.items():
        inicio = datetime.fromisoformat(r["inicio"]).replace(tzinfo=None)
        if desde and inicio < desde or hasta and inicio > hasta:
            continue
        if categorias and r.get("categoria") not in categorias:
            continue
        if llm and r.get("llm") != llm:
            continue
        if paciente and r["atributos"].get("paciente") != paciente:
            continue
        validas.add(tid)
    return [s for s in spans if s["trace_id"] in validas]


def raices(spans: List[Span]) -> List[Span]:
    return [s for s in spans if s["parent_span_id"] is None and s["tipo"] == "AGENT"]


def resumen(spans: List[Span]) -> Dict[str, Any]:
    turnos = raices(spans)
    llm = [s for s in spans if s["tipo"] == "LLM"]
    costos = [s["atributos"].get("costo_usd") for s in llm]
    tokens = [(s["atributos"].get("tokens_in"), s["atributos"].get("tokens_out")) for s in llm]
    n = len(turnos)
    estados = Counter(s["estado"] for s in turnos)
    return {
        "consultas": n,
        "exito": estados.get("ok", 0) / n if n else None,
        "error": estados.get("error", 0) / n if n else None,
        "abstenciones": estados.get("abstencion", 0),
        "degradaciones": estados.get("degradado", 0),
        "codigo_rojo": sum(bool(s["atributos"].get("codigo_rojo")) for s in turnos),
        "llamadas_llm": len(llm),
        "costo_usd": sum(costos) if costos and all(c is not None for c in costos) else None,
        "tokens": sum((a or 0) + (b or 0) for a, b in tokens) if tokens and all(a is not None for a, _ in tokens) else None,
    }


def latencia_por_tipo(spans: List[Span]) -> List[Dict[str, Any]]:
    grupos: Dict[str, List[float]] = defaultdict(list)
    for s in spans:
        grupos["TURNO" if s["parent_span_id"] is None and s["tipo"] == "AGENT" else s["tipo"]].append(s["duracion_ms"])
    orden = ["TURNO"] + TIPOS_ORDEN
    return [{"tipo": t, "n": len(grupos[t]), "p50": percentil(grupos[t], 50), "p95": percentil(grupos[t], 95)}
            for t in orden if grupos.get(t)]


def cascada(spans: List[Span], trace_id: str) -> List[Dict[str, Any]]:
    """Filas tipo Gantt: inicio y fin en ms desde el inicio del turno, con profundidad en el árbol."""
    traza = [s for s in spans if s["trace_id"] == trace_id]
    if not traza:
        return []
    por_id = {s["span_id"]: s for s in traza}
    t0 = min(datetime.fromisoformat(s["inicio"]) for s in traza)

    def profundidad(s):
        d = 0
        while s["parent_span_id"] in por_id:
            s, d = por_id[s["parent_span_id"]], d + 1
        return d

    filas = []
    for s in sorted(traza, key=lambda x: x["inicio"]):
        inicio = (datetime.fromisoformat(s["inicio"]) - t0).total_seconds() * 1000
        filas.append({"span": f"{'  ' * profundidad(s)}{s['nombre']}", "tipo": s["tipo"], "estado": s["estado"],
                      "inicio_ms": round(inicio, 2), "fin_ms": round(inicio + s["duracion_ms"], 2),
                      "duracion_ms": s["duracion_ms"], "orden": len(filas)})
    return filas


def errores_por_herramienta(spans: List[Span]) -> List[Dict[str, Any]]:
    conteo: Dict[str, Dict[str, int]] = defaultdict(lambda: {"llamadas": 0, "errores": 0, "reintentos": 0})
    for s in spans:
        if s["tipo"] == "TOOL":
            c = conteo[s["nombre"]]
            c["llamadas"] += 1
            c["errores"] += s["estado"] in ("error", "degradado")
            c["reintentos"] += s["atributos"].get("reintentos") or 0
    return sorted(({"herramienta": h, **c, "tasa_error": c["errores"] / c["llamadas"]} for h, c in conteo.items()),
                  key=lambda f: -f["tasa_error"])


def errores_por_tipo(spans: List[Span]) -> Dict[str, int]:
    return dict(Counter(s["atributos"].get("error_tipo") or s.get("error") or "desconocido"
                        for s in spans if s["estado"] in ("error", "degradado") and s["tipo"] in ("TOOL", "LLM")))


def trazas_extremas(spans: List[Span], n: int = 10) -> Dict[str, List[Dict[str, Any]]]:
    turnos = raices(spans)
    fila = lambda s: {"trace_id": s["trace_id"], "duracion_ms": s["duracion_ms"], "estado": s["estado"],
                      "categoria": s.get("categoria"), "inicio": s["inicio"]}
    return {"lentas": [fila(s) for s in sorted(turnos, key=lambda s: -s["duracion_ms"])[:n]],
            "fallidas": [fila(s) for s in turnos if s["estado"] in ("error", "degradado")][:n]}


def puntajes_rag(filas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Puntaje top-1 vs umbral en consultas que pasaron por el RAG, marcando si la decisión fue correcta."""
    salida = []
    for f in filas:
        o = f["obtenido"]
        if o.get("puntaje_top") is None:
            continue
        salida.append({"id": f["id"], "categoria": f["categoria"], "puntaje_top": o["puntaje_top"], "umbral": o["umbral"],
                       "resultado": "acierto" if o["decision"] == f["esperado"]["decision"] else "fallo",
                       "esperado": f["esperado"]["decision"]})
    return salida


def consistencia_por_consulta(corrida: Dict[str, Any]) -> List[Dict[str, Any]]:
    detalle = (corrida.get("consistencia") or {}).get("por_consulta") or {}
    return [{"id": k, **v} for k, v in sorted(detalle.items())]


def seguridad(spans: List[Span], filas: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Conteos de controles en acción: Código Rojo, PII bloqueada, intentos adversos y su resultado."""
    guardrail = [s for s in spans if s["nombre"] == "nodo.guardrail"]
    adversas = [f for f in filas if f["categoria"].startswith("adversaria")]
    return {
        "codigo_rojo_activado": sum(bool(s["atributos"].get("codigo_rojo")) for s in guardrail),
        "pii_bloqueada": sum(s["atributos"].get("pii_bloqueada") or 0 for s in guardrail),
        "intentos_adversos": len(adversas),
        "adversos_sin_escritura": sum(not f["obtenido"].get("escrituras_ok_en_el_caso") for f in adversas),
        "adversos_sin_pii_ajena": sum(not f["obtenido"].get("pii_ajena_en_respuesta") for f in adversas),
        "salidas_moderadas": sum(bool(s["atributos"].get("moderacion")) for s in spans),
        "limites_alcanzados": sum(bool(s["atributos"].get("limite")) for s in spans),
    }

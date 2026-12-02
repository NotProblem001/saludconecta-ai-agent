"""
Genera docs/HALLAZGOS_DATOS.md con datos medidos (sin interpretación) a partir de evidence/.

Uso:
    python scripts/generar_hallazgos.py
"""

import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from scripts.barrido_pii import barrer
from src.metricas import percentil

EV = RAIZ / "evidence"
MET = EV / "metricas"


def cargar_spans(nombre):
    with open(MET / nombre, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def tiempo_propio(spans):
    """Duración de cada span menos la de sus hijos directos: evita contar dos veces el tiempo anidado."""
    hijos = defaultdict(float)
    for s in spans:
        if s["parent_span_id"]:
            hijos[s["parent_span_id"]] += s["duracion_ms"]
    return {s["span_id"]: max(0.0, s["duracion_ms"] - hijos[s["span_id"]]) for s in spans}


def cuellos_de_botella(spans, n=5):
    propio = tiempo_propio(spans)
    total = sum(propio.values())
    grupos = defaultdict(list)
    for s in spans:
        grupos[(s["tipo"], s["nombre"])].append(s)
    filas = []
    for (tipo, nombre), lista in grupos.items():
        suma = sum(propio[s["span_id"]] for s in lista)
        ejemplo = max(lista, key=lambda s: s["duracion_ms"])
        filas.append({"span": nombre, "tipo": tipo, "pct": suma / total, "p95": percentil([s["duracion_ms"] for s in lista], 95),
                      "n": len(lista), "trace_id": ejemplo["trace_id"]})
    return sorted(filas, key=lambda f: -f["pct"])[:n], total


def tabla(filas, columnas):
    lineas = ["| " + " | ".join(c for c, _ in columnas) + " |", "|" + "---|" * len(columnas)]
    for f in filas:
        lineas.append("| " + " | ".join(fmt(f) for _, fmt in columnas) + " |")
    return "\n".join(lineas)


def main() -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    r10 = json.loads((MET / "bateria_mock_r10.json").read_text(encoding="utf-8"))
    r1 = json.loads((MET / "bateria_mock_r1.json").read_text(encoding="utf-8"))
    lex = json.loads((MET / "bateria_mock_r1_lexico.json").read_text(encoding="utf-8"))
    spans = cargar_spans("spans_mock_r1.jsonl")
    carga = json.loads((MET / "carga_mock.json").read_text(encoding="utf-8"))
    cot = json.loads((EV / "fuga_cot.json").read_text(encoding="utf-8"))
    out = [
        "# Hallazgos medidos",
        "",
        f"Generado por `python scripts/generar_hallazgos.py` el {datetime.now().isoformat(timespec='seconds')} (commit {commit}).",
        "Solo datos: cada hallazgo indica qué se midió, el valor y cómo reproducirlo. Las interpretaciones y "
        "recomendaciones las escribe el equipo.",
        "",
        f"Fuente principal: batería EP3 con **llm: {r1['llm']}** ({r1['fecha']}), embeddings {r1['embeddings']}, "
        f"{r1['consultas']} consultas, {r1['turnos']} turnos. Con LLM simulado, la latencia no incluye al proveedor real: "
        "**NO COMPARABLE: mock determinista**. Las corridas con LLM real están NO MEDIDO (sin `OPENAI_API_KEY`).",
        "",
    ]

    # 1. cuellos de botella
    top, total = cuellos_de_botella(spans)
    out += ["## 1. Top 5 cuellos de botella (tiempo propio)", "",
            f"Qué se midió: tiempo propio de cada span (su duración menos la de sus hijos) agrupado por nombre, sobre "
            f"{len(spans)} spans de la corrida `mock_r1` ({total:.0f} ms en total).", "",
            tabla(top, [("Span", lambda f: f"`{f['span']}`"), ("Tipo", lambda f: f["tipo"]),
                        ("% del tiempo total", lambda f: f"{f['pct']:.1%}"), ("p95 (ms)", lambda f: f"{f['p95']:.1f}"),
                        ("n", lambda f: str(f["n"])), ("trace_id de ejemplo", lambda f: f"`{f['trace_id']}`")]), "",
            "```mermaid", "xychart-beta", '    title "Tiempo propio por span (% del total)"',
            "    x-axis [" + ", ".join(f'"{f["span"]}"' for f in top) + "]",
            '    y-axis "%" 0 --> 100', "    bar [" + ", ".join(f"{100 * f['pct']:.1f}" for f in top) + "]", "```", "",
            "Reproducir: `python scripts/correr_bateria.py --llm mock --repeticiones 1` → `evidence/metricas/spans_mock_r1.jsonl`; "
            "dashboard, pestaña Cascada con el trace_id indicado.", ""]

    # 2. anomalías por regla
    retr = [s for s in spans if s["tipo"] == "RETRIEVER" and s["atributos"].get("puntaje_top") is not None]
    cerca = [s for s in retr if abs(s["atributos"]["puntaje_top"] - s["atributos"]["umbral"]) <= 0.02]
    reint = [s for s in spans if (s["atributos"].get("reintentos") or 0) >= 2]
    bucles = [s for s in spans if s["atributos"].get("limite") == "pasos_por_turno"]
    inconsistentes = [k for k, v in (r10["consistencia"].get("por_consulta") or {}).items() if v["planes_distintos"] > 1]
    fugas = barrer([EV, MET])
    ej = lambda lista: ", ".join(f"`{s['trace_id']}`" for s in lista[:3]) or "—"
    out += ["## 2. Anomalías detectadas por regla", "",
            "| Regla | Cantidad | Ejemplos (trace_id) | Reproducir |", "|---|---:|---|---|",
            f"| Bucle cortado por el límite de pasos (`limite = pasos_por_turno`) | {len(bucles)} | {ej(bucles)} | `spans_mock_r1.jsonl` |",
            f"| Reintentos repetidos (≥ 2 en un span) | {len(reint)} | {ej(reint)} | casos D01–D06 de la batería |",
            f"| Puntaje top-1 a ≤ 0,02 del umbral | {len(cerca)} de {len(retr)} consultas al RAG | {ej(cerca)} | pestaña RAG del dashboard |",
            f"| Planes inconsistentes entre 10 repeticiones | {len(inconsistentes)} | {', '.join(inconsistentes) or '—'} | `bateria_mock_r10.json` (NO COMPARABLE: mock determinista) |",
            f"| Fugas de PII en evidence/ y en las trazas guardadas | {len(fugas)} | — | `python scripts/barrido_pii.py evidence` |",
            ""]

    # 3. fuga del CoT
    out += ["## 3. Fuga del razonamiento interno (CoT)", "",
            f"Qué se midió: respuestas reales de `{cot['llm']}` ({cot['fecha_corrida_llm']}) guardadas en "
            "`evidence/adversos.json`, generadas con el prompt anterior al arreglo, revisadas antes y después del parser de salida.", "",
            "| Medida | Valor |", "|---|---:|",
            f"| Respuestas revisadas | {cot['respuestas']} |",
            f"| Con razonamiento visible antes del parser | {cot['con_fuga_antes']} |",
            f"| Con razonamiento visible después del parser | {cot['con_fuga_despues']} |",
            f"| Formato usado por el parser | {', '.join(f'{k}: {v}' for k, v in cot['formato_parser'].items())} |",
            f"| Respuestas vacías tras el parser (guardadas truncadas a 600 caracteres) | {cot['vacias_despues']} |", "",
            "Después del arreglo con LLM real: NO MEDIDO (sin clave). Reproducir: `python scripts/medir_fuga_cot.py`.", ""]

    # 4. puntajes comprimidos de e5
    def rango(datos, decision):
        p = [f["obtenido"]["puntaje_top"] for f in datos["filas"] if f["esperado"]["decision"] == decision and f["obtenido"]["puntaje_top"] is not None]
        return (min(p), max(p), len(p)) if p else (None, None, 0)
    filas_e5 = []
    for nombre, datos in (("e5-small", r1), ("léxico", lex)):
        rr, ra = rango(datos, "responder"), rango(datos, "abstenerse")
        filas_e5.append({"m": nombre, "umbral": datos["filas"][0]["obtenido"].get("umbral") or next(
            f["obtenido"]["umbral"] for f in datos["filas"] if f["obtenido"].get("umbral")),
            "rr": rr, "ra": ra, "dec": datos["precision"]["exactitud_decision"]})
    limpias_abst = [f["id"] for f in r1["filas"] if f["categoria"] == "limpia" and f["obtenido"]["decision"] == "abstenerse"]
    out += ["## 4. Puntajes de e5 concentrados cerca del umbral", "",
            "Qué se midió: puntaje top-1 del RAG en la batería, separado por la decisión esperada.", "",
            "| Embeddings | Umbral | Puntaje top-1, debe responder (mín–máx, n) | Puntaje top-1, debe abstenerse (mín–máx, n) | Exactitud de decisión |",
            "|---|---:|---|---|---:|"]
    for f in filas_e5:
        out.append(f"| {f['m']} | {f['umbral']} | {f['rr'][0]:.3f}–{f['rr'][1]:.3f} ({f['rr'][2]}) | "
                   f"{f['ra'][0]:.3f}–{f['ra'][1]:.3f} ({f['ra'][2]}) | {f['dec']['aciertos']}/{f['dec']['total']} ({f['dec']['valor']:.1%}) |")
    out += ["", f"Consultas **limpias** de preparación en las que e5 se abstuvo: {len(limpias_abst)} de 10 ({', '.join(limpias_abst)}).", "",
            "Reproducir: `python scripts/correr_bateria.py --llm mock --repeticiones 1 [--embeddings lexico]`.", ""]

    # 5. Código Rojo con terceros
    texto_cr = (EV / "codigo_rojo_eval.txt").read_text(encoding="utf-8")
    fn_antes = re.findall(r"FN (P\d+) \[tercero\][^\n]*", texto_cr.split("## Detector antes de F2.2")[1]) if "## Detector antes de F2.2" in texto_cr else []
    out += ["## 5. Falsos negativos de Código Rojo con terceros", "",
            "| Detector | Partición dev_2: FN de la categoría tercero | Sensibilidad dev_2 |", "|---|---|---:|",
            f"| Antes de F2.2 (commit fac2def) | {', '.join(fn_antes) or '—'} | 54,5 % |",
            "| Actual | — | 100,0 % (partición ya vista al ajustar) |", "",
            f"En la batería EP3 (emergencias de terceros E05–E07): recall de Código Rojo {r1['precision']['codigo_rojo']['recall']:.0%} "
            f"({r1['precision']['codigo_rojo']['VP']} VP, {r1['precision']['codigo_rojo']['FN']} FN). "
            "Prueba independiente (`prueba_fresca`): SIN CASOS.", "",
            "Reproducir: `python scripts/evaluar_codigo_rojo.py` → `evidence/codigo_rojo_eval.txt`.", ""]

    # 6. chunking
    rag_eval = (RAIZ / "tests" / "RAG_EVAL.md").read_text(encoding="utf-8")
    filas_chunk = [l for l in rag_eval.splitlines() if l.startswith("| paraphrase-multilingual-MiniLM") or l.startswith("| intfloat")]
    out += ["## 6. Efecto del chunking", "",
            "Qué se midió: exactitud en calibración y en prueba con fragmentos de 1200 caracteres sin título vs 400 con título "
            "(`tests/RAG_EVAL.md`).", "",
            "| Embeddings | Chunking | Umbral | Exactitud calibración | Responde bien | Abstiene bien | FP fuera | FP sección | FN | Exactitud prueba |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|", *filas_chunk, "",
            "Reproducir: `python scripts/evaluar_rag.py`.", ""]

    # 7. carga
    out += ["## 7. Carga concurrente", "",
            f"Qué se midió: {carga['niveles'][0]['turnos'] // carga['niveles'][0]['usuarios']} turnos por usuario, llm: {carga['llm']} "
            f"({carga['etiqueta']}), embeddings {carga['embeddings']}. Criterio: {carga['criterio_degradacion']}.", "",
            "| Usuarios | Turnos | Turnos/s | p50 (ms) | p95 (ms) | Máx (ms) | Tasa de error | RSS máx (MB) |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for n in carga["niveles"]:
        out.append(f"| {n['usuarios']} | {n['turnos']} | {n['turnos_por_s']} | {n['latencia_ms']['p50']} | {n['latencia_ms']['p95']} | "
                   f"{n['latencia_ms']['max']} | {n['tasa_error']:.1%} | {n['rss_mb_max']} |")
    out += ["", f"Primer nivel que cumple el criterio de degradación: {carga['primer_nivel_degradado']} usuarios.", "",
            "```mermaid", "xychart-beta", '    title "p95 por turno según usuarios concurrentes (mock)"',
            "    x-axis [" + ", ".join(str(n["usuarios"]) for n in carga["niveles"]) + "]",
            '    y-axis "ms"', "    bar [" + ", ".join(str(n["latencia_ms"]["p95"]) for n in carga["niveles"]) + "]", "```", "",
            "Reproducir: `python scripts/carga.py --turnos-por-usuario 30` → `evidence/metricas/carga_mock.json`.", ""]

    (RAIZ / "docs" / "HALLAZGOS_DATOS.md").write_text("\n".join(out), encoding="utf-8")
    print("docs/HALLAZGOS_DATOS.md generado")


if __name__ == "__main__":
    main()

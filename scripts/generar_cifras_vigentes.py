"""
Tabla de cifras vigentes, leída de evidence/ (sin LLM): cifra, valor, archivo fuente, codigo_commit, tipo (mock, real,
offline o pruebas) y versión del código («final» o «código anterior», según `nota_version` del JSON).

Uso:
    python scripts/generar_cifras_vigentes.py   → docs/CIFRAS_VIGENTES.md
"""

import argparse
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
EV = RAIZ / "evidence"


def leer(rel: str) -> dict:
    return json.loads((EV / rel).read_text(encoding="utf-8"))


def version(d: dict) -> str:
    nota = d.get("nota_version") or ""
    return "código anterior" if "anterior" in nota else "final"


def pct(v) -> str:
    return f"{v * 100:.1f} %".replace(".", ",")


def frac(d: dict) -> str:
    return f"{d['aciertos']}/{d['total']} ({pct(d['valor'])})"


def ms(v) -> str:
    return f"{v:,.1f} ms".replace(",", "_").replace(".", ",").replace("_", ".")


def cifras():
    """[(clave, cifra, valor, archivo, datos_del_json, tipo)]."""
    filas = []

    def agregar(clave, cifra, valor, archivo, datos, tipo):
        filas.append((clave, cifra, valor, archivo, datos, tipo))

    cov = (EV / "pytest_cov.txt").read_text(encoding="utf-8")
    m_res = re.search(r"(\d+) passed, (\d+) skipped", cov)
    m_tot = re.search(r"^TOTAL\s+\d+\s+\d+\s+(\d+)%", cov, re.M)
    m_com = re.search(r"commit (\w+)", cov)
    pruebas = {"codigo_commit": m_com.group(1) if m_com else None}
    agregar("pruebas", "Pruebas aprobadas / omitidas", f"{m_res.group(1)} / {m_res.group(2)}", "pytest_cov.txt", pruebas, "pruebas")
    agregar("cobertura", "Cobertura de src/", f"{m_tot.group(1)} %", "pytest_cov.txt", pruebas, "pruebas")

    sys.path.insert(0, str(RAIZ))
    from src import config
    cfg = {"codigo_commit": "src/config.py"}
    agregar("umbral_e5", "Umbral RAG e5-small", str(config.UMBRAL_SEMANTICO).replace(".", ","), "src/config.py", cfg, "configuración")
    agregar("umbral_lexico", "Umbral RAG léxico", str(config.UMBRAL_LEXICO).replace(".", ","), "src/config.py", cfg, "configuración")

    real = leer("metricas/real_bateria.json")
    p = real["precision"]
    agregar("real_decision", "Exactitud de decisión (LLM real)", frac(p["exactitud_decision"]), "metricas/real_bateria.json", real, "real")
    agregar("real_herramienta", "Herramienta correcta (LLM real)", frac(p["acierto_herramienta"]), "metricas/real_bateria.json", real, "real")
    agregar("real_seccion", "Sección RAG correcta (LLM real)", frac(p["acierto_seccion_rag"]), "metricas/real_bateria.json", real, "real")
    cr = p["codigo_rojo"]
    agregar("real_codigo_rojo", "Código Rojo VP / FN / FP (LLM real)", f"{cr['VP']} / {cr['FN']} / {cr['FP']}", "metricas/real_bateria.json", real, "real")
    t = real["latencia_ms"]["TURNO"]
    agregar("real_turno", "Turno p50 / p95 / p99 (LLM real)", f"{ms(t['p50'])} / {ms(t['p95'])} / {ms(t['p99'])}", "metricas/real_bateria.json", real, "real")
    rec = real["recursos"]
    agregar("real_tokens", "Tokens entrada / salida (LLM real)", f"{rec['tokens_in']:,} / {rec['tokens_out']:,}".replace(",", "."), "metricas/real_bateria.json", real, "real")

    cons = leer("metricas/real_bateria_r10_s20.json")["consistencia"]
    cons_d = leer("metricas/real_bateria_r10_s20.json")
    agregar("real_consistencia", "Planes / herramientas / similitud idénticos (LLM real, N=10)",
            f"{cons['planes_identicos']['media']:.2f} / {cons['herramientas_identicas']['media']:.2f} / {cons['similitud_respuestas']['media']:.3f}".replace(".", ","),
            "metricas/real_bateria_r10_s20.json", cons_d, "real")

    off = leer("metricas/real_analisis_offline.json")
    ex = off["clasificacion_errores"]["exactitud"]
    agregar("real_decision_sin_infra", "Exactitud sin turnos degradados por infraestructura (LLM real)",
            frac(ex["sin_turnos_degradados_por_infraestructura"]), "metricas/real_analisis_offline.json", off, "offline sobre real")
    sr = off["respuestas_sin_respaldo"]
    agregar("real_sin_respaldo", "Respuestas sin respaldo (LLM real)", f"{sr['real']['valor']} de {sr['real']['total']}",
            "metricas/real_analisis_offline.json", off, "offline sobre real")
    agregar("mock_sin_respaldo", "Respuestas sin respaldo (mock, NO COMPARABLE)", f"{sr['mock']['valor']} de {sr['mock']['total']}",
            "metricas/real_analisis_offline.json", off, "offline sobre mock")
    rd = off["rag_descompuesto"]
    agregar("rag_retriever", "RAG: retriever correcto (real y mock)", f"{rd['real']['retriever_correcto']}/{rd['real']['filas']}",
            "metricas/real_analisis_offline.json", off, "offline")
    agregar("rag_decision_real", "RAG: decisión del agente correcta (LLM real)", f"{rd['real']['decision_del_agente_correcta']}/{rd['real']['filas']}",
            "metricas/real_analisis_offline.json", off, "offline sobre real")
    agregar("rag_decision_mock", "RAG: decisión del agente correcta (mock)", f"{rd['mock']['decision_del_agente_correcta']}/{rd['mock']['filas']}",
            "metricas/real_analisis_offline.json", off, "offline sobre mock")

    for archivo, clave, nombre in (("metricas/mock_bateria.json", "mock_decision", "Exactitud de decisión (mock, e5)"),
                                   ("metricas/mock_bateria_lexico.json", "mock_lexico_decision", "Exactitud de decisión (mock, léxico)")):
        d = leer(archivo)
        agregar(clave, nombre, frac(d["precision"]["exactitud_decision"]), archivo, d, "mock")
    mock = leer("metricas/mock_bateria.json")
    agregar("mock_herramienta", "Herramienta correcta (mock)", frac(mock["precision"]["acierto_herramienta"]), "metricas/mock_bateria.json", mock, "mock")
    agregar("mock_seccion", "Sección RAG correcta (mock)", frac(mock["precision"]["acierto_seccion_rag"]), "metricas/mock_bateria.json", mock, "mock")

    aislado = leer("metricas/retriever_aislado.json")
    for m in aislado["modos"]:
        corto = {"intfloat/multilingual-e5-small": "e5"}.get(m["embeddings"], "léxico" if "léxico" in m["embeddings"] else "MiniLM")
        agregar(f"aislado_{corto}", f"Retriever aislado {corto}: exactitud, FP, FN (umbral {m['umbral']})",
                f"{pct(m['exactitud'])}, {m['fp']}, {m['fn']}", "metricas/retriever_aislado.json", aislado, "offline")

    vis = leer("metricas/razonamiento_visible_recalculo.json")
    ep3 = [f for f in vis["fuentes"] if f["descripcion"].startswith("EP3")]
    agregar("razonamiento_visible", "Razonamiento visible en respuestas EP3: detector anterior → actual",
            f"{sum(f['visible_detector_viejo'] for f in ep3)} → {sum(f['visible_detector_nuevo'] for f in ep3)} de {sum(f['respuestas'] for f in ep3)}",
            "metricas/razonamiento_visible_recalculo.json", vis, "offline sobre real")

    carga = leer("metricas/mock_carga.json")
    p95 = [n["latencia_ms"]["p95"] for n in carga["niveles"]]
    agregar("mock_carga", "Carga mock p95 con 1 / 5 / 20 usuarios", " / ".join(ms(v) for v in p95), "metricas/mock_carga.json", carga, "mock")
    cache = leer("mejoras/real_cache_semantica.json")
    agregar("real_cache", "Caché semántica (LLM real): llamadas antes → después, aciertos",
            f"{cache['antes']['llamadas_llm']} → {cache['despues']['llamadas_llm']}, {pct(cache['despues']['tasa_aciertos'])}",
            "mejoras/real_cache_semantica.json", cache, "real")
    sin = leer("metricas/sin_clave_verificacion.json")
    agregar("sin_clave", "Modo sin clave: decisión correcta, intentos HTTP", f"{sin['decision_correcta']}/{sin['casos']}, {sin['llamadas_total_proveedor']}",
            "metricas/sin_clave_verificacion.json", sin, "offline")
    return filas


def main() -> None:
    argparse.ArgumentParser(description=__doc__.split("\n")[1]).parse_args()
    lineas = ["# Cifras vigentes", "",
              "Generado por `python scripts/generar_cifras_vigentes.py` desde `evidence/`. Versión: «código anterior» = corrida "
              "anterior a las invariantes 8 y 9 (`d307e82`); «final» = código final.", "",
              "| Clave | Cifra | Valor | Archivo fuente | `codigo_commit` | Tipo | Versión |", "|---|---|---|---|---|---|---|"]
    for clave, cifra, valor, archivo, datos, tipo in cifras():
        ver = "—" if tipo in ("pruebas", "configuración") else version(datos)
        if tipo.endswith("sobre real"):  # análisis con el código final sobre corridas reales anteriores a d307e82
            ver = "análisis final sobre corrida de código anterior"
        lineas.append(f"| `{clave}` | {cifra} | {valor} | `evidence/{archivo}` | `{datos.get('codigo_commit')}` | {tipo} | {ver} |"
                      if not archivo.startswith("src/") else
                      f"| `{clave}` | {cifra} | {valor} | `{archivo}` | — | {tipo} | final |")
    (RAIZ / "docs" / "CIFRAS_VIGENTES.md").write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(len(lineas) - 6, "cifras")


if __name__ == "__main__":
    main()

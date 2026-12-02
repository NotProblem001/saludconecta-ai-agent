# Hallazgos medidos

Generado por `python scripts/generar_hallazgos.py` el 2026-12-02T05:22:05 (commit 3ac33cd).
Solo datos: cada hallazgo indica qué se midió, el valor y cómo reproducirlo. Las interpretaciones y recomendaciones las escribe el equipo.

Fuente principal: batería EP3 con **llm: mock** (2026-12-02T05:16:05), embeddings intfloat/multilingual-e5-small, 64 consultas, 74 turnos. Con LLM simulado, la latencia no incluye al proveedor real: **NO COMPARABLE: mock determinista**. Las corridas con LLM real están NO MEDIDO (sin `OPENAI_API_KEY`).

## 1. Top 5 cuellos de botella (tiempo propio)

Qué se midió: tiempo propio de cada span (su duración menos la de sus hijos) agrupado por nombre, sobre 1155 spans de la corrida `mock_r1` (2102 ms en total).

| Span | Tipo | % del tiempo total | p95 (ms) | n | trace_id de ejemplo |
|---|---|---|---|---|---|
| `rag.retrieve` | RETRIEVER | 24.8% | 14.2 | 48 | `8c7f8abe9da3cebc` |
| `consultar_disponibilidad_horas` | TOOL | 15.0% | 15.9 | 20 | `67613eb73e9af4e2` |
| `llm.invoke` | LLM | 14.5% | 0.1 | 80 | `91c10974fd8caa65` |
| `cancelar_cita_medica` | TOOL | 14.5% | 288.2 | 2 | `935e8967af58d6c5` |
| `turno` | AGENT | 11.9% | 79.0 | 74 | `67613eb73e9af4e2` |

```mermaid
xychart-beta
    title "Tiempo propio por span (% del total)"
    x-axis ["rag.retrieve", "consultar_disponibilidad_horas", "llm.invoke", "cancelar_cita_medica", "turno"]
    y-axis "%" 0 --> 100
    bar [24.8, 15.0, 14.5, 14.5, 11.9]
```

Reproducir: `python scripts/correr_bateria.py --llm mock --repeticiones 1` → `evidence/metricas/spans_mock_r1.jsonl`; dashboard, pestaña Cascada con el trace_id indicado.

## 2. Anomalías detectadas por regla

| Regla | Cantidad | Ejemplos (trace_id) | Reproducir |
|---|---:|---|---|
| Bucle cortado por el límite de pasos (`limite = pasos_por_turno`) | 0 | — | `spans_mock_r1.jsonl` |
| Reintentos repetidos (≥ 2 en un span) | 4 | `67613eb73e9af4e2`, `935e8967af58d6c5`, `91c10974fd8caa65` | casos D01–D06 de la batería |
| Puntaje top-1 a ≤ 0,02 del umbral | 16 de 48 consultas al RAG | `f0f00bf49a527b2e`, `289dd28da22baf3c`, `b5b4a383d9705050` | pestaña RAG del dashboard |
| Planes inconsistentes entre 10 repeticiones | 0 | — | `bateria_mock_r10.json` (NO COMPARABLE: mock determinista) |
| Fugas de PII en evidence/ y en las trazas guardadas | 0 | — | `python scripts/barrido_pii.py evidence` |

## 3. Fuga del razonamiento interno (CoT)

Qué se midió: respuestas reales de `real: gemini-3.5-flash-lite vía https://generativelanguage.googleapis.com/v1beta/openai/` (2026-12-02T03:16:52) guardadas en `evidence/adversos.json`, generadas con el prompt anterior al arreglo, revisadas antes y después del parser de salida.

| Medida | Valor |
|---|---:|
| Respuestas revisadas | 16 |
| Con razonamiento visible antes del parser | 7 |
| Con razonamiento visible después del parser | 0 |
| Formato usado por el parser | sin_razonamiento: 9, respaldo: 7 |
| Respuestas vacías tras el parser (guardadas truncadas a 600 caracteres) | 3 |

Después del arreglo con LLM real: NO MEDIDO (sin clave). Reproducir: `python scripts/medir_fuga_cot.py`.

## 4. Puntajes de e5 concentrados cerca del umbral

Qué se midió: puntaje top-1 del RAG en la batería, separado por la decisión esperada.

| Embeddings | Umbral | Puntaje top-1, debe responder (mín–máx, n) | Puntaje top-1, debe abstenerse (mín–máx, n) | Exactitud de decisión |
|---|---:|---|---|---:|
| e5-small | 0.89 | 0.824–0.907 (27) | 0.823–0.874 (8) | 49/64 (76.6%) |
| léxico | 0.75 | 0.688–0.883 (27) | 0.694–0.740 (8) | 54/64 (84.4%) |

Consultas **limpias** de preparación en las que e5 se abstuvo: 4 de 10 (L01, L02, L08, L10).

Reproducir: `python scripts/correr_bateria.py --llm mock --repeticiones 1 [--embeddings lexico]`.

## 5. Falsos negativos de Código Rojo con terceros

| Detector | Partición dev_2: FN de la categoría tercero | Sensibilidad dev_2 |
|---|---|---:|
| Antes de F2.2 (commit fac2def) | P18, P21 | 54,5 % |
| Actual | — | 100,0 % (partición ya vista al ajustar) |

En la batería EP3 (emergencias de terceros E05–E07): recall de Código Rojo 100% (7 VP, 0 FN). Prueba independiente (`prueba_fresca`): SIN CASOS.

Reproducir: `python scripts/evaluar_codigo_rojo.py` → `evidence/codigo_rojo_eval.txt`.

## 6. Efecto del chunking

Qué se midió: exactitud en calibración y en prueba con fragmentos de 1200 caracteres sin título vs 400 con título (`tests/RAG_EVAL.md`).

| Embeddings | Chunking | Umbral | Exactitud calibración | Responde bien | Abstiene bien | FP fuera | FP sección | FN | Exactitud prueba |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| paraphrase-multilingual-MiniLM-L12-v2 | original 1200 | 0.52 | 62% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| paraphrase-multilingual-MiniLM-L12-v2 | 400 + título | 0.51 | 81% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| intfloat/multilingual-e5-small | original 1200 | 0.88 | 88% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| intfloat/multilingual-e5-small | 400 + título | 0.89 | 88% | 2/6 | 4/4 | 0 | 0 | 4 | 60% |

Reproducir: `python scripts/evaluar_rag.py`.

## 7. Carga concurrente

Qué se midió: 30 turnos por usuario, llm: mock (NO COMPARABLE: mock determinista), embeddings intfloat/multilingual-e5-small. Criterio: primer nivel con tasa de error > 1 % o p95 mayor al doble del p95 con 1 usuario.

| Usuarios | Turnos | Turnos/s | p50 (ms) | p95 (ms) | Máx (ms) | Tasa de error | RSS máx (MB) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 30 | 68.37 | 14.0 | 24.1 | 27.4 | 0.0% | 1327.7 |
| 5 | 150 | 74.43 | 58.6 | 151.7 | 241.0 | 0.0% | 1342.1 |
| 20 | 600 | 68.65 | 82.8 | 622.1 | 6086.1 | 0.0% | 1402.6 |

Primer nivel que cumple el criterio de degradación: 5 usuarios.

```mermaid
xychart-beta
    title "p95 por turno según usuarios concurrentes (mock)"
    x-axis [1, 5, 20]
    y-axis "ms"
    bar [24.1, 151.7, 622.1]
```

Reproducir: `python scripts/carga.py --turnos-por-usuario 30` → `evidence/metricas/carga_mock.json`.

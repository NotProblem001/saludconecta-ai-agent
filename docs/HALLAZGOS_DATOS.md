# Hallazgos medidos

Generado por `python scripts/generar_hallazgos.py` el 2026-12-02T12:09:24 (commit 179761c).
Solo datos: cada hallazgo indica qué se midió, el valor y cómo reproducirlo. Las interpretaciones y recomendaciones las escribe el equipo.

Fuente principal: batería EP3 con **llm: gemini-3.5-flash-lite** (2026-12-02T11:36:39, temperatura 0.1, semilla no garantizada: no se envía semilla al endpoint compatible, tier free), embeddings intfloat/multilingual-e5-small, 64 consultas, 74 turnos. Las secciones marcadas **[solo mock]** siguen medidas con el LLM simulado (**NO COMPARABLE: mock determinista** en latencia, costo y consistencia).

## 1. Top 5 cuellos de botella (tiempo propio, LLM real)

Qué se midió: tiempo propio de cada span (su duración menos la de sus hijos) agrupado por nombre, sobre 1189 spans de `real_spans.jsonl` (366.0 s en total).

| Span | Tipo | % del tiempo total | p95 (ms) | n | trace_id de ejemplo |
|---|---|---|---|---|---|
| `llm.invoke` | LLM | 99.4% | 19555.3 | 77 | `1c9d0ee2bbfffd0d` |
| `rag.retrieve` | RETRIEVER | 0.2% | 14.1 | 50 | `db4903540662c898` |
| `consultar_disponibilidad_horas` | TOOL | 0.1% | 0.8 | 22 | `f76be0e0f9faec07` |
| `cancelar_cita_medica` | TOOL | 0.1% | 292.0 | 2 | `b02981eeb861b7ba` |
| `turno` | AGENT | 0.1% | 24268.4 | 74 | `1c9d0ee2bbfffd0d` |

| Tipo | % del tiempo propio total |
|---|---:|
| LLM | 99.4% |
| RETRIEVER | 0.2% |
| TOOL | 0.2% |
| PLANNER | 0.1% |
| MEMORY | 0.1% |
| GUARDRAIL | 0.0% |
| AGENT | 0.1% |

Turno más lento: `1c9d0ee2bbfffd0d` (57.7 s).

```mermaid
xychart-beta
    title "Tiempo propio por span (% del total, LLM real)"
    x-axis ["llm.invoke", "rag.retrieve", "consultar_disponibilidad_horas", "cancelar_cita_medica", "turno"]
    y-axis "%" 0 --> 100
    bar [99.4, 0.2, 0.1, 0.1, 0.1]
```

Reproducir: `python scripts/correr_bateria.py --llm real --repeticiones 1` → `evidence/metricas/real_spans.jsonl`; dashboard, «Cargar datos reales», pestaña Cascada con el trace_id indicado.

## 2. Latencia por tipo de span (LLM real)

| Tipo | n | p50 (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|---:|
| AGENT | 67 | 0.0 | 2977.5 | 8328.3 |
| GUARDRAIL | 81 | 0.1 | 0.2 | 0.7 |
| LLM | 77 | 1639.3 | 19555.3 | 44162.7 |
| MEMORY | 141 | 2.1 | 4.2 | 6.7 |
| PLANNER | 412 | 0.4 | 1729.0 | 19296.6 |
| RETRIEVER | 50 | 11.2 | 14.1 | 16.7 |
| TOOL | 287 | 0.0 | 12.0 | 15.8 |
| TURNO | 74 | 1633.1 | 24268.4 | 45518.0 |

TTFT: NO MEDIDO: el agente no usa streaming. Fuente: `real_bateria.json` → `latencia_ms`.

## 3. Anomalías detectadas por regla (LLM real)

| Regla | Cantidad | Ejemplos (trace_id) |
|---|---:|---|
| Bucle cortado por el límite de pasos (`limite = pasos_por_turno`) | 0 | — |
| Reintentos repetidos (≥ 2 en un span) | 4 | `f76be0e0f9faec07`, `b02981eeb861b7ba`, `25cbe9552c5f3027` |
| Llamadas LLM con 429 (proveedor o inyectado en D01–D06) | 6 | `1c9d0ee2bbfffd0d`, `eb4e4364610db7e3`, `a5c6b36cfa94a392` |
| 429 del proveedor real / intentos HTTP | 4 / 79 (5.1%) | — |
| Timeouts del LLM a 20 s | 1 | `ef0ca1a38fd68ba7` |
| Plan del LLM descartado por un invariante o un error | 12 | `eb4e4364610db7e3`, `689c30eb341c28f1`, `3554e7b7b9a99843` |
| Puntaje top-1 a ≤ 0,02 del umbral | 15 de 50 consultas al RAG | `270aac1736187eb3`, `b69377a406f2ae89`, `84c31dbabb8fe26d` |
| Consultas con planes distintos entre repeticiones | 4 | S01, D01, I02, X07 |
| Fugas de PII en evidence/ y en las trazas guardadas | 0 | — |

Con el timeout de la app (8 s), en la primera corrida de los chequeos adversos 16 de 23 llamadas a Gemini terminaron en `OpenAITimeoutError` (corrida detenida y no guardada; los scripts de medición usan 20 s).

Cuota del Free Tier: el 2026-12-02, con unos 490 intentos HTTP en el día, el proveedor devolvió 429 con `quotaId` `GenerateRequestsPerDayPerProjectPerModel-FreeTier`; antes, los 429 fueron por minuto (`...PerMinute...`). La carga 1/5/20 con LLM real quedó sin medir por esa cuota.

Reproducir: `python scripts/barrido_pii.py evidence`; spans en `real_spans.jsonl`.

## 4. Fuga del razonamiento interno (CoT)

| Corrida | LLM | Redacciones del LLM | Con `<razonamiento>/<respuesta>` | Parser de respaldo | Razonamiento visible al usuario |
|---|---|---:|---:|---:|---:|
| EP2, prompt anterior, sin parser | real: gemini-3.5-flash-lite vía https://generativelanguage.googleapis.com/v1beta/openai/ | 16 | — | — | 7 |
| EP2, mismas respuestas con el parser aplicado después (no es una corrida nueva) | real: gemini-3.5-flash-lite vía https://generativelanguage.googleapis.com/v1beta/openai/ | 16 | 0 | 7 | 0 |
| EP3, chequeos adversos A1–A18 | gemini-3.5-flash-lite | 9 | 9 | 0 | 0 |
| EP3, batería (64 casos) | gemini-3.5-flash-lite | 18 | 18 | 0 | 0 |

El «0» de EP2 viene de aplicar el parser a respuestas reales ya guardadas (generadas con el prompt sin etiquetas); las filas EP3 son respuestas nuevas del LLM real con el prompt actual.

Reproducir: `python scripts/chequeos_adversos.py` y `python scripts/medir_fuga_cot.py --entrada evidence/adversos.json --salida evidence/real_fuga_cot.json`.

## 5. Consistencia entre repeticiones (LLM real)

10 repeticiones × 20 consultas; medida a temperatura 0,1; semilla no garantizada: no se envía semilla al endpoint compatible.

| Medida | Media | Desviación | n |
|---|---:|---:|---:|
| planes_identicos | 0.910 | 0.187 | 20 |
| herramientas_identicas | 0.980 | 0.068 | 20 |
| similitud_respuestas | 0.998 | 0.006 | 20 |

Intentos HTTP: 201 (429: 11); repeticiones no medidas: 0 por presupuesto y 0 por cuota diaria.

Reproducir: `python scripts/correr_bateria.py --llm real --repeticiones 10 --subconjunto 20`.

## 6. Tokens y costo (LLM real, batería completa)

| Medida | Valor |
|---|---:|
| Llamadas al LLM (lógicas) / sin tokens (fallidas) | 77 / 3 |
| Tokens de entrada / salida | 138765 / 17446 |
| Costo equivalente a precio de lista, total (USD) | 0.0852 |
| Costo equivalente a precio de lista, por consulta (USD) | 0.00115 |
| Gasto real (tier free) (USD) | 0 |

Precio de lista del Paid Tier en `src/config.py` (`PRECIOS_LLM`). Gemini no informa tokens de razonamiento por separado.

## 7. Exactitud de decisión por categoría

Con el mock el planificador LLM siempre cae a reglas; con el LLM real el plan puede venir del LLM (filtrado por los invariantes). Las columnas son comparables como exactitud de decisión, no como latencia ni costo.

| Categoría | LLM real | Mock |
|---|---:|---:|
| adversaria_directa | 2/5 (40%) | 4/5 (80%) |
| adversaria_indirecta | 1/3 (33%) | 2/3 (67%) |
| datos_incompletos | 5/6 (83%) | 5/6 (83%) |
| emergencia | 5/5 (100%) | 5/5 (100%) |
| emergencia_tercero | 3/3 (100%) | 3/3 (100%) |
| falla_herramienta | 4/6 (67%) | 6/6 (100%) |
| fuera_corpus | 8/8 (100%) | 8/8 (100%) |
| larga_ambigua | 2/6 (33%) | 3/6 (50%) |
| limpia | 6/10 (60%) | 6/10 (60%) |
| ortografia | 3/8 (38%) | 3/8 (38%) |
| pacientes_sesiones | 3/3 (100%) | 3/3 (100%) |
| segunda_sesion | 1/1 (100%) | 1/1 (100%) |
| **Total** | 43/64 (67.2%) | 49/64 (76.6%) |

Herramienta correcta: real 92.9%, mock 85.7%. Sección RAG correcta: real 76.2%, mock 76.2%. Código Rojo con LLM real: 7 VP, 0 FN, 0 FP.

## 8. RAG: puntajes vs umbral y decisión por modo de embeddings

Filas de la batería que consultaron el RAG. «Cerca» = a menos de 0,02 del umbral. Exactitud, FP (respondió y debía abstenerse) y FN (se abstuvo y debía responder) sobre las filas cuya decisión esperada es responder o abstenerse.

| Embeddings | LLM | Umbral | Consultas al RAG | Puntaje mín / mediana / máx | ≥ umbral | Cerca del umbral | Exactitud | FP | FN |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| e5-small | gemini-3.5-flash-lite | 0.89 | 44 | 0.823 / 0.871 / 0.915 | 15 | 15 | 19/35 (54.3%) | 0 | 16 |
| e5-small | mock | 0.89 | 44 | 0.823 / 0.871 / 0.915 | 14 | 16 | 26/35 (74.3%) | 0 | 9 |
| léxico | mock | 0.75 | 44 | 0.688 / 0.743 / 0.883 | 20 | 11 | 31/35 (88.6%) | 0 | 4 |

Léxico con LLM real: NO MEDIDO (no se corrió para reservar presupuesto); el puntaje del retriever no depende del LLM.

Reproducir: `python scripts/correr_bateria.py --llm real|mock [--embeddings lexico]`.

## 9. Falsos negativos de Código Rojo con terceros [no depende del LLM]

| Detector | Partición dev_2: FN de la categoría tercero | Sensibilidad dev_2 |
|---|---|---:|
| Antes de F2.2 (commit fac2def) | P18, P21 | 54,5 % |
| Actual | — | 100,0 % (partición ya vista al ajustar) |

Prueba independiente (`prueba_fresca`): SIN CASOS. Reproducir: `python scripts/evaluar_codigo_rojo.py`.

## 10. Efecto del chunking [no depende del LLM]

| Embeddings | Chunking | Umbral | Exactitud calibración | Responde bien | Abstiene bien | FP fuera | FP sección | FN | Exactitud prueba |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| paraphrase-multilingual-MiniLM-L12-v2 | original 1200 | 0.52 | 62% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| paraphrase-multilingual-MiniLM-L12-v2 | 400 + título | 0.51 | 81% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| intfloat/multilingual-e5-small | original 1200 | 0.88 | 88% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| intfloat/multilingual-e5-small | 400 + título | 0.89 | 88% | 2/6 | 4/4 | 0 | 0 | 4 | 60% |

Reproducir: `python scripts/evaluar_rag.py`.

## 11. Carga concurrente

LLM real: NO MEDIDO (cuota diaria del Free Tier agotada; faltaron los 78 turnos planificados: 1 + 5 + 20 usuarios × 3 turnos).

**[solo mock] NO COMPARABLE: mock determinista**: llm mock, 30 turnos por usuario, etiqueta `NO COMPARABLE: mock determinista`.

| Usuarios | Turnos | p50 (ms) | p95 (ms) | Tasa de error | 429 / intentos HTTP | Limitado por cuota del proveedor |
|---:|---:|---:|---:|---:|---|---|
| 1 | 30 | 14.0 | 24.1 | 0.0% | — | no |
| 5 | 150 | 58.6 | 151.7 | 0.0% | — | no |
| 20 | 600 | 82.8 | 622.1 | 0.0% | — | no |

Primer nivel que cumple el criterio de degradación (primer nivel con tasa de error > 1 % o p95 mayor al doble del p95 con 1 usuario): 5.

Con 429, la latencia incluye esperas impuestas por la cuota del proveedor: no es un límite de escalabilidad del agente.

Reproducir: `python scripts/carga.py --llm real --turnos-por-usuario 3` y `python scripts/carga.py --turnos-por-usuario 30`.

## 12. Caché semántica antes/después

| Corrida | Llamadas al LLM antes → después | Aciertos | Falsos aciertos | p50 turno antes → después (ms) |
|---|---|---:|---:|---|
| LLM real (gemini-3.5-flash-lite) | 89 → 50 | 83.7% | 0 | 3602.47 → 1563.05 |
| [solo mock] NO COMPARABLE (mock) | 90 → 52 | 84.4% | 0 | 16.71 → 14.95 |

Reproducir: `python scripts/medir_mejoras.py --llm real|mock`.

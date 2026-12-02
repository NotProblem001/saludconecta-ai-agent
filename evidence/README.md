# Evidencia de EP2 y EP3

Cada archivo indica en su encabezado o en sus campos `fecha`/`generado`, `commit` y `llm` cómo se generó.
`llm: mock` significa LLM simulado determinista: sus cifras de latencia, costo y consistencia son
**NO COMPARABLE: mock determinista**. Las corridas con LLM real que no se pudieron hacer figuran como **NO MEDIDO**.
Todo pasó por el enmascarador central (`src/observabilidad/mascara.py`); `python scripts/barrido_pii.py evidence` da 0 coincidencias.

| Archivo | Contenido | Cómo regenerarlo |
|---|---|---|
| `pytest_cov.txt` | Salida de la suite con cobertura de `src/` | `pytest --cov=src -q` |
| `overhead_instrumentacion.txt` | Costo de los spans sobre un turno (200 pares intercalados) | `python scripts/benchmark_overhead.py --repeticiones 200` |
| `rag_eval.txt` | Evaluación del RAG: 3 modelos y el léxico, 2 esquemas de chunking, partición calibración/prueba (detalle en `tests/RAG_EVAL.md`) | `python scripts/evaluar_rag.py` |
| `embeddings/` | e5-small con PyTorch vs MiniLM-L12 con fastembed: RAM, latencia, exactitud y tamaños | `python scripts/comparar_embeddings.py --backend st|fastembed --modelo …` |
| `codigo_rojo_eval.txt` | Matriz de confusión del Código Rojo por partición (desarrollo, dev_2, prueba_fresca), detector actual y anteriores | `python scripts/evaluar_codigo_rojo.py` |
| `traza_planificador_pac001.json`, `traza_planificador_replanificacion.json` | Traza del planificador con spans por turno, en el modo por defecto (e5) y `llm: mock` | `python scripts/exportar_traza.py` |
| `ep2_gemini/` | Las mismas trazas de EP2 con `gemini-3.5-flash-lite` y embeddings léxicos | — (corrida histórica) |
| `adversos.json` | 16 chequeos adversos con `gemini-3.5-flash-lite` (EP2, antes del arreglo del CoT); A17–A18 sin correr | `python scripts/chequeos_adversos.py` (requiere clave en `.env`) |
| `fuga_cot.json` | Respuestas reales de `adversos.json` con y sin el parser de salida | `python scripts/medir_fuga_cot.py` |
| `metricas/<mock|real>_bateria*.json` | Batería EP3: precisión, consistencia, errores, latencia y recursos, con cada fila | `python scripts/correr_bateria.py …` |
| `metricas/<mock|real>_spans*.jsonl` | Spans de la primera repetición de cada corrida (los usa el dashboard) | idem |
| `metricas/resumen.csv` | Una fila por métrica y corrida, con la columna `nota` para las no comparables | idem |
| `metricas/mock_carga.json` | 1, 5 y 20 usuarios concurrentes | `python scripts/carga.py --turnos-por-usuario 30` |
| `mejoras/mock_cache_semantica.json`, `mejoras/mock_memoria_backend.json` | Antes/después de las mejoras de escalabilidad | `python scripts/medir_mejoras.py` |
| `CAPTURAS_PENDIENTES.md` | Capturas de la app y del dashboard que se toman a mano | — |

Para usar un LLM real, ponga la clave en `.env` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`); los scripts nunca la reciben por argumento.

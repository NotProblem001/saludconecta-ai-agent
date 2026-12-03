# Evidencia de EP2 y EP3

Cada archivo indica en su encabezado o en sus campos `fecha`/`generado`, `commit` y `llm` cómo se generó.
Versión: cada JSON lleva `codigo_commit` y `codigo_sucio` (`src/version.py`); los no regenerados, además `nota_version` (`python scripts/marcar_version_evidencia.py`). Los `mock_*` y los resultados offline son del código final; los `real_*`, `adversos.json`, `real_fuga_cot.json` y `traza_planificador_*.json`, de código anterior a `d307e82`.

Prefijo `mock_`: LLM simulado; prefijo `real_` (y `adversos.json`, `traza_planificador_*.json`): LLM real `gemini-3.5-flash-lite` por su API compatible con OpenAI, Free Tier (`tier_usado: free`, `costo_real_usd: 0`; el costo se informa como `costo_equivalente_lista_usd`), temperatura 0,1 y semilla no garantizada. Cada resultado real informa llamadas lógicas, intentos HTTP y 429 en `proveedor`.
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
| `traza_planificador_pac001.json`, `traza_planificador_replanificacion.json` | Traza del planificador con spans por turno, modo por defecto (e5) y LLM real | `python scripts/exportar_traza.py` (requiere clave en `.env`) |
| `mock_traza_planificador_*.json` | Las mismas trazas con LLM mock (generadas antes del arreglo que conserva el nombre de cada span) | — |
| `ep2_gemini/` | Trazas y chequeos adversos de EP2 con `gemini-3.5-flash-lite` (prompt anterior al arreglo del CoT) | — (corrida histórica) |
| `adversos.json` | 18 chequeos adversos (A1–A18) con `gemini-3.5-flash-lite` y el prompt actual, con el formato de salida de cada redacción | `python scripts/chequeos_adversos.py` (requiere clave en `.env`) |
| `fuga_cot.json` | Respuestas reales de EP2 (`ep2_gemini/adversos.json`) con y sin el parser de salida | `python scripts/medir_fuga_cot.py --entrada evidence/ep2_gemini/adversos.json --salida evidence/fuga_cot.json` |
| `real_fuga_cot.json` | EP3: redacciones con etiquetas, con parser de respaldo y respuestas con razonamiento visible | `python scripts/medir_fuga_cot.py --entrada evidence/adversos.json --salida evidence/real_fuga_cot.json` |
| `metricas/{mock,real}_bateria*.json` | Batería EP3: precisión, consistencia, errores, latencia y recursos, con cada fila | `python scripts/correr_bateria.py …` |
| `metricas/{mock,real}_spans*.jsonl` | Spans de la primera repetición de cada corrida (los usa el dashboard) | idem |
| `metricas/real_analisis_offline.json` | Sin llamadas al LLM: causa de cada decisión incorrecta de la batería real, exactitud en tres versiones, RAG separado en retriever y decisión (real, mock y léxico), validez de la consistencia, latencia del LLM sin backoff, 8 casos revisados, conciliación de plan_firma en X06 y A01 y respuestas sin respaldo (real y mock NO COMPARABLE) | `python scripts/analizar_corridas_reales.py` |
| `metricas/retriever_aislado.json` | Sin LLM: top-1 y decisión del retriever en las 64 consultas con e5, léxico y MiniLM; terciles de Jaccard consulta–sección (`por_tercil_jaccard`) | `python scripts/retriever_aislado.py` |
| `metricas/razonamiento_visible_recalculo.json` | Sin LLM: razonamiento visible con el detector anterior y el actual sobre todas las respuestas reales guardadas (EP3: 0 → 1 de 102, A05; EP2 crudo: 7 → 7 de 16; 0 tras el parser actual) | `python scripts/recontar_razonamiento_visible.py` |
| `metricas/sin_clave_verificacion.json` | Sin LLM: agente con credenciales anuladas en 5 casos (consulta, escritura, abstención, Código Rojo, segunda sesión de PAC-001), 0 intentos HTTP, latencia del primer turno con carga del modelo aparte | `python scripts/verificar_modo_sin_clave.py` |
| `metricas/real_*_final.json`, `traza_planificador_*_final.json` y `metricas/real_sesion_{A,B}_final.json` | Aún no existen: los escriben las sesiones A y B con LLM real y el código final (adversos A1–A23 con respuestas crudas, batería completa, timeout, trazas; consistencia N=10 sin caché, carga). Los `*.parcial.jsonl` solo quedan si una corrida se corta | `python scripts/sesion_medicion.py` |
| `metricas/rag_prueba_fresca.json` | Sin LLM: retriever aislado sobre la prueba fresca del equipo (`tests/data/rag_prueba_fresca.json`) con umbrales ya calibrados; hoy NO MEDIDO (solo ejemplos). Flujo de dos pasos: (1) escribir las preguntas y marcar `esperado` = responder / abstenerse, correr el script (mide la decisión); (2) completar `seccion_esperada` en las que deben responderse y correrlo otra vez (mide además la sección) | `python scripts/evaluar_rag_fresca.py` |
| `metricas/real_verificacion_timeout.json` | Timeout de la app (30 s) con LLM real: 3 de 3 sin timeout, 2 NO MEDIDO por cuota diaria, 4 intentos HTTP | `python scripts/verificar_timeout_real.py` |
| `metricas/resumen.csv` | Una fila por métrica y corrida, con la columna `nota` para las no comparables | idem |
| `metricas/mock_carga.json` | 1, 5 y 20 usuarios concurrentes (mock) | `python scripts/carga.py --turnos-por-usuario 30` |
| `metricas/real_carga.json` | NO MEDIDO: cuota diaria del Free Tier agotada el 2026-12-02 | Comandos para 1 y 5 usuarios (y 20 si queda cuota) en `docs/CIERRE.md` §6 |
| `mejoras/mock_cache_semantica.json`, `mejoras/mock_memoria_backend.json` | Antes/después de las mejoras de escalabilidad (mock) | `python scripts/medir_mejoras.py` |
| `mejoras/real_cache_semantica.json` | Caché antes/después con LLM real (2 turnos NO MEDIDO por cuota diaria) | `python scripts/medir_mejoras.py --llm real --presupuesto 250` |
| `capturas/` | 20 capturas con Playwright: dashboard (datos reales de código anterior y mock, 7 pestañas cada uno; fuente final vacía) y chat en modo sin LLM (5 pantallas); índice con fuente y `codigo_commit` en `capturas/README.md` | Playwright fuera del repo (ver `docs/CIERRE.md`) |
| `CAPTURAS_PENDIENTES.md` | Estado de las capturas: cubiertas en `capturas/`; pendientes las con Gemini real | — |

Para usar un LLM real, ponga la clave en `.env` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`); los scripts nunca la reciben por argumento.

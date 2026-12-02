# Lo que te toca a ti

Se actualiza al cierre de cada fase. Solo ubicaciones y datos; ningún texto de autoría está escrito aquí.

## a) Textos sin IA

_(se completa en las fases siguientes)_

## b) .docx / .pptx de EP2

_(se completa en las fases siguientes)_

## c) Informe y PPT de EP3

_(se completa en las fases siguientes)_

## Decisión pendiente: modelo de embeddings (F2.3)

El modelo por defecto **no se cambió**. Datos medidos el 2026-12-02 (`evidence/embeddings/`):

| Backend | Modelo | venv | Modelo en disco | Carga | RSS con índice | ¿Cabe en 512 MB? | Latencia retriever p50 / p95 | Umbral calibrado | Prueba (10 preguntas) |
|---|---|---:|---:|---:|---:|:---:|---:|---:|---|
| sentence-transformers (PyTorch), actual | intfloat/multilingual-e5-small | 1805 MB | 471 MB | 18,8 s | 1348 MB | No | 9,67 / 11,19 ms | 0,89 | 2/6 responde, 4/4 abstiene, 0 FP, 4 FN (60 %) |
| fastembed (ONNX, sin torch) | paraphrase-multilingual-MiniLM-L12-v2 | 823 MB | 241 MB | 8,8 s | 1135 MB | No | 4,87 / 5,82 ms | 0,51 | 3/6 responde, 4/4 abstiene, 0 FP, 3 FN (70 %) |

- fastembed no ofrece `multilingual-e5-small`; su único e5 multilingüe es `e5-large` (2,24 GB).
- Ninguno cabe en 512 MB: el proceso completo (Chroma, LangChain y el modelo) supera 1,1 GB.
- La diferencia de exactitud (6 vs 7 aciertos de 10) es de una pregunta; la muestra es muy pequeña para distinguirlos.
- **Recomendación de Claude Code (tú decides):** fastembed con MiniLM-L12, por el venv de la mitad de tamaño, la mitad de latencia y la carga 2 veces más rápida, con exactitud igual o mejor en esta muestra. Cambiarlo implica reemplazar `sentence-transformers` por `fastembed` en `requirements.txt`, agregar el adaptador `FastEmbedEmbeddings` (hoy en `scripts/comparar_embeddings.py`) a `src/rag_engine.py` y fijar el umbral en 0,51.

Si cambias el modelo, regenera la evidencia en este orden:

```bash
python scripts/evaluar_rag.py                          # tabla y umbral en tests/RAG_EVAL.md
OPENROUTER_API_KEY= python scripts/exportar_traza.py   # evidence/traza_planificador_*.json
python scripts/chequeos_adversos.py                    # evidence/adversos.json (requiere clave en .env)
python scripts/preparar_demo.py                        # deja el modelo nuevo en caché
```

## d) Casos frescos y capturas

_(se completa en las fases siguientes)_

## e) Para la declaración de IA: lo que Claude Code escribió o generó

### Fase 1
- Paquete `src/observabilidad/` (ids, spans, mascara, exportador, llm) y su instrumentación en `src/agent_orchestrator.py`, `src/agent_graph.py`, `src/planner.py`, `src/tools/base.py`, `src/rag_engine.py`, `src/decision_trace.py`, `src/config.py` (tabla de precios).
- `tests/test_observabilidad.py`, `scripts/benchmark_overhead.py`, `scripts/barrido_pii.py`, `evidence/overhead_instrumentacion.txt`.
- Re-enmascarado de `evidence/adversos.json`.

### Fase 2
- `src/salida.py`, cambios de formato en `src/prompts.py` (system prompt y few-shots con etiquetas), `tests/test_salida_cot.py`, `scripts/medir_fuga_cot.py`, `evidence/fuga_cot.json`, chequeos A17 y A18.
- Cambios del detector de Código Rojo (`src/security_guardrails.py`), los 60 casos de `tests/data/codigo_rojo_casos.json` (escritos por Claude Code en EP2, renombrada la partición), el esquema de `codigo_rojo_prueba_fresca.json` y sus 2 ejemplos, y los tests.
- `scripts/comparar_embeddings.py`, `scripts/preparar_demo.py`, `evidence/embeddings/`, la reescritura de `scripts/exportar_traza.py` y las trazas regeneradas.

### Fase 3
- Las 64 consultas de `tests/data/bateria_ep3.json` y sus etiquetas esperadas (la de S03 corregida tras la primera corrida).
- `src/metricas/`, `scripts/correr_bateria.py`, `scripts/carga.py`, `tests/test_metricas.py` y todo `evidence/metricas/`.

## f) Pendientes administrativos

- Poner una clave rotada en `.env` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`) si quieres mediciones con LLM real. Hoy no está: todo lo de LLM real queda "NO MEDIDO".
- El historial de `fix/feedback-ep2` (commit `74f7326`) contiene `evidence/adversos.json` con RUT, nombre y correo **simulados** sin enmascarar. Reescribir el historial es irreversible: decide tú si lo haces antes del push.

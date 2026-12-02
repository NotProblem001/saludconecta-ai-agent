# Lo que te toca a ti

Solo ubicaciones y datos medidos. Ningún texto de autoría (conclusiones, reflexiones, justificaciones, recomendaciones, normativa, declaración de IA) está escrito aquí.
Rama: `feat/ep3-observabilidad` (desde `fix/feedback-ep2`), sin push.

## a) Textos sin IA

| Dónde | Qué falta | Datos nuevos que puedes citar (con su fuente) |
|---|---|---|
| Informe EP2 §8 y `README.md:267` | Declaración de uso de IA | Lista fiel de lo hecho por Claude Code en la sección **e)** |
| Informe EP2 §9, diapositiva 12, `README.md:271`, `docs/estructura_ppt.md:45`, `tests/TEST_EVIDENCE.md:500` | Conclusiones y reflexión individual | 265 pruebas aprobadas, 1 omitida, 91 % (`evidence/pytest_cov.txt`); fuga del CoT 7/16 → 0/16 (`evidence/fuga_cot.json`); Código Rojo de terceros (`evidence/codigo_rojo_eval.txt`) |
| `docs/guion_demo.md:81` | Frase de cierre de la demo | — |
| `docs/decisiones_diseno.md:21` (ADR-001), `:39` (ADR-002) | Justificación crítica | Sin datos nuevos |
| `docs/decisiones_diseno.md:56` (ADR-003) | Justificación, incluido el escalado de la persistencia | Hechos medidos: hoy un solo archivo SQLite guarda HIS, memoria y traza (`get_db_connection` en `src/tools_agenda.py`); el estado de la sesión (`EstadoTarea`, `MemoriaVentana`) vive en la memoria del proceso; no hay checkpointer de LangGraph. Nueva interfaz `AlmacenMemoria` (`src/memory/long_term.py`) con SQLite y un almacén en proceso (`MEMORIA_BACKEND=proceso`): escritura de preferencia p50 1,644 ms en SQLite vs 0,0004 ms en proceso; lectura 0,308 vs 0,0004 ms (`evidence/mejoras/mock_memoria_backend.json`). Carga: p95 por turno 23,8 / 132,7 / 683,9 ms con 1 / 5 / 20 usuarios, 0 % de error, RSS máx. 1404 MB, degrada desde 5 usuarios (`evidence/metricas/mock_carga.json`, mock) |
| `docs/decisiones_diseno.md:58-77` (ADR-004) | Título "Umbral RAG de 0.75", decisión "Mantener 0.75", tabla de 6 consultas y la línea 75 ("10 consultas de prueba, no un conjunto etiquetado") | Hoy: 26 preguntas etiquetadas (16 responder, 10 abstenerse), calibración 16 / prueba 10, e5-small con umbral 0,89 (`tests/RAG_EVAL.md`); en prueba: 2/6 responde, 4/4 abstiene, 0 FP, 4 FN. Batería EP3: exactitud de decisión 76,6 % con e5 vs 84,4 % con léxico; 4 de 10 consultas limpias se abstienen con e5; 16 de 48 consultas al RAG quedan a ≤ 0,02 del umbral (`docs/HALLAZGOS_DATOS.md` §2 y §4) |
| `docs/decisiones_diseno.md:99` (ADR-005, guardrails) | Justificación | Cláusulas, negación, antecedentes ≥ semanas, normalización de faltas, terceros con mensaje propio, suicidio nunca descartado; dev_2 54,5 % → 100 % (partición ya vista); prueba fresca sin casos |
| Informe EP3 | Conclusiones, reflexión individual, declaración de IA, **recomendaciones**, justificación normativa (Ley 21.719, Ley 20.584, OWASP Top 10 LLM) | Inventario de 19 controles en `docs/SEGURIDAD_Y_ETICA.md`; hallazgos en `docs/HALLAZGOS_DATOS.md` |

## b) .docx y .pptx de EP2 (no los toqué en esta rama)

| Ubicación | Dato actual | Dato nuevo |
|---|---|---|
| Informe §6, primer párrafo | "198 pruebas en 61 s con 90 %"; "planificación 47, guardrails 25, otras 31" | 265 aprobadas y 1 omitida en 28 s, 91 % (92 % en venv limpio). Por módulo: `evidence/pytest_cov.txt` y `tests/TEST_EVIDENCE.md` §1 |
| Informe §6, chequeos adversos | "16 de 16 con gemini-3.5-flash-lite" | Se mantiene para esa corrida; agregar que la corrida es anterior al arreglo del CoT y que 7 de sus 16 respuestas mostraban razonamiento (0 tras el parser, `evidence/fuga_cot.json`); A17–A18 NO MEDIDO |
| Informe §7, viñeta de Código Rojo | "En 24 casos de prueba no usados para ajustarlo … 54,5 % y 100 %" | Esos 24 casos se usaron después para ajustar (ahora `dev_2`, 100 % / 100 %, no independiente). Prueba independiente: pendiente de tus 20 casos. Las emergencias de terceros activan Código Rojo con instrucciones para quien acompaña |
| Informe §3 y §7 (RAG) | e5-small, umbral 0,89 | Sin cambio de modelo (decisión pendiente, abajo). Dato nuevo: batería EP3 76,6 % e5 vs 84,4 % léxico |
| Diapositiva 10 | "198 pruebas aprobadas en 61 s" | "265 pruebas aprobadas en 28 s" (1 omitida) |
| Diapositiva 11, tarjeta "Código Rojo por regex" | "Sensibilidad 54,5 % y especificidad 100 % en 24 casos de prueba" | "dev_2: 100 % / 100 % (ya vista); prueba independiente pendiente" |
| Nueva diapositiva (sugerida después de la 11) | No existe | Declaración de uso de IA, con tu texto |
| I1/I2 y "[NOMBRE INTEGRANTE 2]" | Ya eliminados en `fix/feedback-ep2` (commit `7b30fc8`) | — |

## c) Informe (5 páginas) y PPT de EP3

| Indicador | Qué citar | De qué archivo |
|---|---|---|
| IE1 precisión | Exactitud de decisión 49/64 (76,6 %); herramienta correcta 85,7 %; sección RAG 16/21 (76,2 %); Código Rojo recall 7/7, 0 FP; exactitud por categoría | `evidence/metricas/mock_bateria.json` → `precision` (llm: mock; las decisiones no dependen del LLM en modo mock) |
| IE1 consistencia | Solo con LLM real: **NO MEDIDO**. El mock da 1,0 por construcción (no citable) | `mock_bateria_r10.json` → `consistencia` (NO COMPARABLE) |
| IE1 errores | 2 degradaciones, 17 abstenciones, 4 errores 429 inyectados con reintentos, 2 timeouts, tasa de error por herramienta | `mock_bateria.json` → `errores`; dashboard, pestaña Errores |
| IE2 latencia | p50/p95/p99 por tipo de span y por turno (mock, NO COMPARABLE); TTFT NO MEDIDO | `mock_bateria_r10.json` → `latencia_ms`; dashboard, pestaña Latencia |
| IE2 recursos | RSS en reposo y bajo carga, CPU; e5 471 MB en disco; venv 1805 MB con torch vs 823 MB con fastembed; overhead de spans 3,4 % | `<mock|real>_bateria*.json` → `recursos`; `evidence/embeddings/`; `evidence/overhead_instrumentacion.txt` |
| IE3 logs y cuellos de botella | Formato de span y jerarquía; top 5 por tiempo propio (`rag.retrieve` 24,8 %) | `docs/bocetos/spans.mmd`; `docs/HALLAZGOS_DATOS.md` §1 |
| IE4 dashboard | Capturas `dash_01` a `dash_06` | `evidence/CAPTURAS_PENDIENTES.md` |
| IE6 patrones y anomalías | Tabla de anomalías por regla; puntajes de e5 cerca del umbral | `docs/HALLAZGOS_DATOS.md` §2 y §4; dashboard, pestaña RAG |
| IE7 mejoras | Caché: aciertos 84,4 %, 0 falsos aciertos, llamadas al LLM 90 → 52; memoria externalizable; carga; enrutamiento de modelos fuera (no medible) | `evidence/mejoras/`; `evidence/metricas/mock_carga.json` |
| IE8 seguridad | 19 controles con su test | `docs/SEGURIDAD_Y_ETICA.md` |
| Diagramas | Jerarquía de spans y flujo de datos | `docs/bocetos/*.mmd` |

### Decisión pendiente: modelo de embeddings

El modelo por defecto **no se cambió**. Datos medidos el 2026-12-02 (`evidence/embeddings/`):

| Backend | Modelo | venv | Modelo en disco | Carga | RSS con índice | ¿Cabe en 512 MB? | Latencia retriever p50 / p95 | Umbral calibrado | Prueba (10 preguntas) |
|---|---|---:|---:|---:|---:|:---:|---:|---:|---|
| sentence-transformers (PyTorch), actual | intfloat/multilingual-e5-small | 1805 MB | 471 MB | 18,8 s | 1348 MB | No | 9,67 / 11,19 ms | 0,89 | 2/6 responde, 4/4 abstiene, 0 FP, 4 FN (60 %) |
| fastembed (ONNX, sin torch) | paraphrase-multilingual-MiniLM-L12-v2 | 823 MB | 241 MB | 8,8 s | 1135 MB | No | 4,87 / 5,82 ms | 0,51 | 3/6 responde, 4/4 abstiene, 0 FP, 3 FN (70 %) |

- fastembed no ofrece `multilingual-e5-small`; su único e5 multilingüe es `e5-large` (2,24 GB).
- Ninguno cabe en 512 MB: el proceso completo (Chroma, LangChain y el modelo) supera 1,1 GB.
- La diferencia de exactitud (6 vs 7 aciertos de 10) es de una pregunta: la muestra es muy pequeña para distinguirlos. En la batería EP3, el léxico acierta más decisiones que e5 (84,4 % vs 76,6 %).
- **Recomendación de Claude Code (tú decides):** fastembed con MiniLM-L12, por el venv de la mitad de tamaño, la mitad de latencia y la carga 2 veces más rápida, con exactitud igual o mejor en esta muestra. El cambio implica reemplazar `sentence-transformers` por `fastembed` en `requirements.txt`, llevar el adaptador `FastEmbedEmbeddings` de `scripts/comparar_embeddings.py` a `src/rag_engine.py` y fijar el umbral en 0,51.

Si cambias el modelo, regenera la evidencia en este orden:

```bash
python scripts/evaluar_rag.py
python scripts/preparar_demo.py
python scripts/exportar_traza.py
python scripts/chequeos_adversos.py                 # requiere clave en .env
python scripts/correr_bateria.py --llm mock --repeticiones 10
python scripts/correr_bateria.py --llm mock --repeticiones 1
python scripts/generar_hallazgos.py
```

## d) Casos frescos y capturas

- [ ] **20 casos de Código Rojo** en `tests/data/codigo_rojo_prueba_fresca.json` (esquema y 2 ejemplos en el archivo; mezcla positivos claros, terceros, negaciones, antecedentes, coloquiales y faltas). Sin mirar el detector. Luego `python scripts/evaluar_codigo_rojo.py`: el test de sensibilidad mínima (0,80) deja de omitirse.
- [ ] **20 consultas de la batería** en `casos_del_equipo` de `tests/data/bateria_ep3.json` (mismo formato que `casos`). Luego regenerar la batería.
- [ ] **11 capturas** listadas en `evidence/CAPTURAS_PENDIENTES.md` (5 de la app, 6 del dashboard).

## e) Para la declaración de IA: lo que Claude Code escribió o generó

### EP2 (ramas anteriores)
- Implementación y tests del agente, documentación técnica de `docs/`, los 60 casos de Código Rojo, el RAG semántico y sus scripts, `evidence/` de EP2, y la edición de datos (cifras, umbral, modelo, presentador único) del .docx y el .pptx de EP2.

### Fase 1
- Paquete `src/observabilidad/` (ids, spans, mascara, exportador, llm) y su instrumentación en `src/agent_orchestrator.py`, `src/agent_graph.py`, `src/planner.py`, `src/tools/base.py`, `src/rag_engine.py`, `src/decision_trace.py`, `src/config.py` (tabla de precios).
- `tests/test_observabilidad.py`, `scripts/benchmark_overhead.py`, `scripts/barrido_pii.py`, `evidence/overhead_instrumentacion.txt`; re-enmascarado de `evidence/adversos.json`.

### Fase 2
- `src/salida.py`, el formato con etiquetas en `src/prompts.py` (system prompt y few-shots), `tests/test_salida_cot.py`, `scripts/medir_fuga_cot.py`, `evidence/fuga_cot.json`, chequeos A17 y A18.
- Cambios del detector de Código Rojo (`src/security_guardrails.py`), renombre de la partición a `dev_2`, el esquema de `codigo_rojo_prueba_fresca.json` y sus 2 ejemplos, y los tests.
- `scripts/comparar_embeddings.py`, `scripts/preparar_demo.py`, `evidence/embeddings/`, la reescritura de `scripts/exportar_traza.py` y las trazas regeneradas.

### Fase 3
- Las 64 consultas de `tests/data/bateria_ep3.json` y sus etiquetas esperadas (la de S03 corregida tras la primera corrida).
- `src/metricas/calculo.py`, `scripts/correr_bateria.py`, `scripts/carga.py`, `tests/test_metricas.py` y todo `evidence/metricas/`.

### Fase 4
- Límites de pasos y tokens, verificación de integridad del corpus, delimitadores de datos no confiables, retención y purga, moderación de salida; `tests/test_seguridad_ep3.py`; `docs/SEGURIDAD_Y_ETICA.md` (solo el inventario).

### Fase 5
- `src/metricas/agregaciones.py`, `pages/observabilidad.py`, `tests/test_agregaciones.py`, la lista de capturas del dashboard.

### Fase 6
- `scripts/generar_hallazgos.py` y `docs/HALLAZGOS_DATOS.md` (solo datos).

### Fase 7
- `src/cache_semantica.py`, `AlmacenMemoria` y `MemoriaEnProceso` en `src/memory/long_term.py`, `scripts/medir_mejoras.py`, `tests/test_mejoras_ep3.py`, `evidence/mejoras/`.

### Fases 8 y 9
- Secciones de observabilidad del README, `docs/bocetos/*.mmd`, `evidence/README.md`, cifras de `tests/TEST_EVIDENCE.md`, `docs/DECISIONES_FASE.md`, este archivo y `docs/CIERRE.md`; auditoría final.

## f) Pendientes administrativos

- [ ] **Rotar la clave de Gemini** que se pegó en el chat el 2026-12-02 (sigue válida hasta que la revoques).
- [ ] Poner una clave en `.env` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`) si quieres las mediciones con LLM real. Luego, sin pasarla por argumentos:
  `python scripts/correr_bateria.py --llm real --repeticiones 1`, `python scripts/correr_bateria.py --llm real --repeticiones 10 --subconjunto 20 --presupuesto 1500`, `python scripts/carga.py --llm real --turnos-por-usuario 3`, `python scripts/chequeos_adversos.py`.
- [ ] La `OPENROUTER_API_KEY` de `.env` es inválida (3 llamadas fallaron por autenticación el 2026-12-02): bórrala o renuévala.
- [ ] Decidir el modelo de embeddings (tabla de la sección c).
- [ ] Confirmar por correo con el docente la presentación individual.
- [ ] Verificar el estado vigente de la Ley 21.719 (proyecto de postergación en revisión).
- [ ] El historial de `fix/feedback-ep2` (commit `74f7326`) contiene `evidence/adversos.json` con RUT, nombre y correo **simulados** sin enmascarar. Reescribir el historial es irreversible: decide antes del push.
- [ ] Merge de `fix/feedback-ep2` y `feat/ep3-observabilidad` a `main`, y push.
- [ ] El informe de EP2 y el README dicen que el agente acepta OpenRouter, GitHub Models y Groq. Esas ramas siguen en `src/config.py`, fuera de la lista permitida (`VARIABLES_HEREDADAS`): decide si las mantienes (y el informe sigue siendo cierto) o si las quitas y corriges el informe.

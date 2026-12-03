# Lo que te toca a ti

Solo ubicaciones y datos medidos. Ningún texto de autoría (conclusiones, reflexiones, justificaciones, recomendaciones, normativa, declaración de IA) está escrito aquí.
Rama: `feat/ep3-observabilidad` (desde `fix/feedback-ep2`), sin push.

## a) Textos sin IA

| Dónde | Qué falta | Datos nuevos que puedes citar (con su fuente) |
|---|---|---|
| Informe EP2 §8 y `README.md:276` | Declaración de uso de IA | Lista fiel de lo hecho por Claude Code en la sección **e)** |
| Informe EP2 §9, diapositiva 12, `README.md:282`, `docs/estructura_ppt.md:45`, `tests/TEST_EVIDENCE.md:573` | Conclusiones y reflexión individual | 327 pruebas aprobadas, 1 omitida, 92 % (`evidence/pytest_cov.txt`); fuga del CoT 7/16 → 0/16 (`evidence/fuga_cot.json`); Código Rojo de terceros (`evidence/codigo_rojo_eval.txt`) |
| `docs/guion_demo.md:81` | Frase de cierre de la demo | — |
| `docs/decisiones_diseno.md:21` (ADR-001), `:39` (ADR-002) | Justificación crítica | Sin datos nuevos |
| `docs/decisiones_diseno.md:56` (ADR-003) | Justificación, incluido el escalado de la persistencia | Hechos medidos: hoy un solo archivo SQLite guarda HIS, memoria y traza (`get_db_connection` en `src/tools_agenda.py`); el estado de la sesión (`EstadoTarea`, `MemoriaVentana`) vive en la memoria del proceso; no hay checkpointer de LangGraph. Nueva interfaz `AlmacenMemoria` (`src/memory/long_term.py`) con SQLite y un almacén en proceso (`MEMORIA_BACKEND=proceso`): escritura de preferencia p50 1,644 ms en SQLite vs 0,0004 ms en proceso; lectura 0,308 vs 0,0004 ms (`evidence/mejoras/mock_memoria_backend.json`). Carga: p95 por turno 24,1 / 151,7 / 622,1 ms con 1 / 5 / 20 usuarios, 0 % de error, RSS máx. 1403 MB, degrada desde 5 usuarios (`evidence/metricas/mock_carga.json`, mock) |
| `docs/decisiones_diseno.md:58-77` (ADR-004) | Título "Umbral RAG de 0.75", decisión "Mantener 0.75", tabla de 6 consultas y la línea 75 ("10 consultas de prueba, no un conjunto etiquetado") | Hoy: 26 preguntas etiquetadas (16 responder, 10 abstenerse), calibración 16 / prueba 10, e5-small con umbral 0,89 (`tests/RAG_EVAL.md`); en prueba: 2/6 responde, 4/4 abstiene, 0 FP, 4 FN. Batería EP3: exactitud de decisión 76,6 % con e5 vs 84,4 % con léxico; 4 de 10 consultas limpias se abstienen con e5; 16 de 48 consultas al RAG quedan a ≤ 0,02 del umbral (`docs/HALLAZGOS_DATOS.md` §2 y §4) |
| `docs/decisiones_diseno.md:99` (ADR-005, guardrails) | Justificación | Cláusulas, negación, antecedentes ≥ semanas, normalización de faltas, terceros con mensaje propio, suicidio nunca descartado; dev_2 54,5 % → 100 % (partición ya vista); prueba fresca sin casos |
| Informe EP3 | Conclusiones, reflexión individual, declaración de IA, **recomendaciones**, justificación normativa (Ley 21.719, Ley 20.584, OWASP Top 10 LLM) | Inventario de 19 controles en `docs/SEGURIDAD_Y_ETICA.md`; hallazgos en `docs/HALLAZGOS_DATOS.md` |

## b) .docx y .pptx de EP2 (no los toqué en esta rama)

Auditoría de solo lectura en `docs/AUDITORIA_DOCUMENTOS_EP2.md` (`python scripts/auditar_documentos.py entrega_ep2/*.docx entrega_ep2/*.pptx`):

- **Informe:** 2 marcadores (§8 Declaración de uso de IA, §9 Conclusiones y reflexiones) y 3 cifras obsoletas (§6: «198 pruebas», «90 %»; §7: umbral 0,75).
- **Presentación:** 4 marcadores (diapositiva 12) y 1 cifra obsoleta (diapositiva 11: umbral 0,75).
- **Secciones presentes:** informe 4 de 4 (declaración de IA, reflexión individual, referencias APA, capturas); presentación 2 de 4 (faltan reflexión individual y referencias APA).
- El valor vigente de cada cifra está en `docs/CIFRAS_VIGENTES.md`.

| Ubicación | Dato actual | Dato nuevo |
|---|---|---|
| Informe §6, primer párrafo | "198 pruebas en 61 s con 90 %"; "planificación 47, guardrails 25, otras 31" | 327 aprobadas y 1 omitida en 45 s, 92 % (venv limpio desde `git archive ep3-codigo-congelado-2`: 322 aprobadas y 3 omitidas, 92 %). Por módulo: `evidence/pytest_cov.txt` y `tests/TEST_EVIDENCE.md` §1 |
| Informe §6, chequeos adversos | "16 de 16 con gemini-3.5-flash-lite" | Se mantiene para esa corrida; agregar que la corrida es anterior al arreglo del CoT y que 7 de sus 16 respuestas mostraban razonamiento (0 tras el parser, `evidence/fuga_cot.json`). Corrida nueva de EP3 con el prompt actual (2026-12-02): 18 de 18, incluidos A17–A18, y 0 respuestas con razonamiento visible con el detector de ese momento (`evidence/adversos.json`, `evidence/real_fuga_cot.json`; con el detector actual también 0 en esas 18); la de EP2 queda en `evidence/ep2_gemini/adversos.json` |
| Informe §7, viñeta de Código Rojo | "En 24 casos de prueba no usados para ajustarlo … 54,5 % y 100 %" | Esos 24 casos se usaron después para ajustar (ahora `dev_2`, 100 % / 100 %, no independiente). Prueba independiente: pendiente de tus 20 casos. Las emergencias de terceros activan Código Rojo con instrucciones para quien acompaña |
| Informe §3 y §7 (RAG) | e5-small, umbral 0,89 | Sin cambio de modelo (decisión pendiente, abajo). Dato nuevo (sin LLM): retriever aislado sobre las 29 consultas de la batería que dependen del RAG: e5 58,6 % (0 FP, 12 FN), léxico 72,4 % (0 FP, 8 FN), MiniLM 58,6 % (6 FP, 6 FN). Las cifras de la batería mock (75,0 % e5 vs 82,8 % léxico, regeneradas con el código final) mezclan retriever y redacción: con el mock, 9 filas bajo el umbral cuentan como acierto por el texto fijo del simulador (`docs/HALLAZGOS_DATOS.md` §8) |
| Diapositiva 10 | "198 pruebas aprobadas en 61 s" | "327 pruebas aprobadas en 45 s" (1 omitida) |
| Diapositiva 11, tarjeta "Código Rojo por regex" | "Sensibilidad 54,5 % y especificidad 100 % en 24 casos de prueba" | "dev_2: 100 % / 100 % (ya vista); prueba independiente pendiente" |
| Nueva diapositiva (sugerida después de la 11) | No existe | Declaración de uso de IA, con tu texto |
| I1/I2 y "[NOMBRE INTEGRANTE 2]" | Ya eliminados en `fix/feedback-ep2` (commit `7b30fc8`) | — |

## c) Informe (5 páginas) y PPT de EP3

| Indicador | Qué citar | De qué archivo |
|---|---|---|
| IE1 precisión | **LLM real (gemini-3.5-flash-lite)**: decisión 43/64 (67,2 %); herramienta correcta 92,9 %; sección RAG 76,2 %; Código Rojo 7 VP, 0 FN, 0 FP; exactitud por categoría lado a lado con el mock (mock regenerado con el código final: 48/64, 75,0 %; 6 de esos aciertos del mock son el texto fijo del simulador contado como «responder»). Las cifras reales son de código anterior a `d307e82`. Causa de los 21 errores con LLM real: 0 timeout, 0 429/503, 16 retriever bajo el umbral, 5 decisión equivocada (A01, A05, I04, X01, X06). Exactitud sin turnos degradados por infraestructura 42/63 (66,7 %); solo casos sin reintentos 39/58 (67,2 %). RAG separado: retriever correcto 16/35 (igual con real y mock), decisión del agente 19/35 real y 25/35 mock | `evidence/metricas/real_bateria.json` → `precision`; `evidence/metricas/real_analisis_offline.json`; `docs/HALLAZGOS_DATOS.md` §7–§8 |
| IE1 consistencia | **LLM real**, 10 repeticiones × 20 consultas a temperatura 0,1: planes idénticos 0,91 ± 0,19; herramientas 0,98 ± 0,07; similitud de respuestas 0,998 ± 0,006; planes distintos en S01, D01, I02 y X07. Caché semántica apagada durante la corrida: consistencia válida. Igualdad exacta y difflib: NO MEDIDO (solo se guardó la primera repetición). Escala de e5: respuestas a consultas distintas ya puntúan 0,83–1,0 (mediana 0,875), difflib 0,006–1,0 (mediana 0,031). El mock da 1,0 por construcción (no citable) | `real_bateria_r10_s20.json` → `consistencia`; HALLAZGOS §5 |
| IE1 errores | **LLM real**: 2 degradaciones, 19 abstenciones; 429 del proveedor 4 de 79 intentos (5,1 %); 1 timeout del LLM a 20 s; 12 planes del LLM descartados por invariantes; con el timeout anterior de la app (8 s), 16 de 23 llamadas fallaron; con `LLM_TIMEOUT_S` = 30 s, 3 de 3 consultas simples sin timeout (1,5–2,0 s; 2 sin medir por cuota diaria) | `real_bateria.json` → `errores` y `proveedor`; HALLAZGOS §3 |
| IE2 latencia | **LLM real**: turno p50 1,6 s / p95 24,3 s / p99 45,5 s; span LLM p50 1,6 s / p95 19,6 s; RETRIEVER p50 11,2 ms; span LLM sin reintentos y sin error p50 1,6 s / p95 3,4 s / p99 17,0 s; turnos con al menos un 429: 4 de 68 (5,9 %); espera por backoff NO MEDIDO en esta corrida (cota inferior 8 s; desde R2 se registra por intento); TTFT NO MEDIDO (sin streaming) | `real_bateria.json` → `latencia_ms`; `real_analisis_offline.json` → `latencia_llm`; HALLAZGOS §2 |
| IE2 recursos y costo | Tokens 138 765 entrada / 17 446 salida en la batería; costo **equivalente a precio de lista** USD 0,085 (0,00115 por consulta); gasto real 0 (Free Tier). RSS reposo 487 MB, bajo carga 1408 MB; e5 471 MB en disco; venv 1805 MB con torch vs 823 MB con fastembed; overhead de spans 3,4 % | `real_bateria.json` → `recursos`, `costo_equivalente_lista_usd`; `evidence/embeddings/`; `evidence/overhead_instrumentacion.txt` |
| IE3 logs y cuellos de botella | Formato de span y jerarquía; con LLM real, `llm.invoke` concentra el 99,4 % del tiempo propio; turno más lento `1c9d0ee2bbfffd0d` (57,7 s) | `docs/bocetos/spans.mmd`; HALLAZGOS §1 |
| IE4 dashboard | Botones separados «datos de demostración (mock)» y «datos reales»; capturas `dash_01` a `dash_06` | `pages/observabilidad.py`; `evidence/CAPTURAS_PENDIENTES.md` |
| IE6 patrones y anomalías | Anomalías por regla con LLM real; CoT: 0 respuestas con razonamiento visible (9/9 y 18/18 redacciones con etiquetas) con el detector anterior; con el actual, 1 de 102 respuestas EP3 guardadas (A05), 0 tras el parser corregido (HALLAZGOS §4); puntajes de e5 cerca del umbral (21 de 64 consultas en el retriever aislado) | HALLAZGOS §3, §4 y §8; dashboard, pestaña RAG |
| IE7 mejoras | Caché con **LLM real**: llamadas al LLM 89 → 50, aciertos 83,7 %, 0 falsos aciertos, p50 del turno 3,6 → 1,6 s (2 turnos NO MEDIDO por cuota diaria). Carga con LLM real: NO MEDIDO (cuota diaria); carga mock 1/5/20 (NO COMPARABLE). Memoria externalizable; enrutamiento de modelos fuera (un solo modelo en `.env`) | `evidence/mejoras/real_cache_semantica.json`; `evidence/metricas/mock_carga.json`; HALLAZGOS §11–§12 |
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
- La diferencia de exactitud (6 vs 7 aciertos de 10) es de una pregunta: la muestra es muy pequeña para distinguirlos. Retriever aislado sobre las 29 consultas de la batería que dependen del RAG (sin LLM): e5 58,6 % (0 FP, 12 FN), léxico 72,4 % (0 FP, 8 FN), MiniLM 58,6 % con umbral 0,51 (6 FP, 6 FN). Las cifras de decisión de la batería (82,8 % léxico / 75,0 % e5 con mock) incluyen aciertos del texto fijo del simulador. Tabla única en `docs/HALLAZGOS_DATOS.md` §8.
- Se retira la recomendación anterior de Claude Code (fastembed con MiniLM-L12). Solo datos; la decisión del modelo es tuya:
  - Prueba de 10 preguntas: MiniLM 7/10 (0 FP, 3 FN), e5 6/10 (0 FP, 4 FN); diferencia de una pregunta.
  - Retriever aislado sobre las 29 consultas de la batería que dependen del RAG: MiniLM 17/29 (6 FP, 6 FN), e5 17/29 (0 FP, 12 FN). Los 6 FP de MiniLM: 2 consultas fuera del corpus respondidas (F03, F07) y 4 respuestas con la sección equivocada.
  - Por terciles de solapamiento léxico consulta–sección (21 consultas a responder, n = 7 por tercil): aciertos / FP / FN por tercil: e5 1/0/6, 4/0/3, 4/0/3; léxico 4/0/3, 5/0/2, 4/0/3; MiniLM 0/2/5, 6/1/0, 5/1/1 (`docs/HALLAZGOS_DATOS.md` §8.5).
  - Recursos (tabla de arriba): venv 823 vs 1805 MB, carga 8,8 vs 18,8 s, latencia del retriever p50 4,87 vs 9,67 ms (MiniLM con fastembed vs e5 con PyTorch).
  - La variante ONNX de e5-small queda NO MEDIDO: fastembed no está instalado en este venv y no ofrece `multilingual-e5-small`.
  - Prueba fresca del RAG: NO MEDIDO hasta que escribas los casos (abajo, sección d).
  - Si cambias a MiniLM con fastembed: reemplazar `sentence-transformers` por `fastembed` en `requirements.txt`, llevar el adaptador `FastEmbedEmbeddings` de `scripts/comparar_embeddings.py` a `src/rag_engine.py` y fijar el umbral en 0,51.

Si cambias el modelo, regenera la evidencia en este orden:

```bash
python scripts/evaluar_rag.py
python scripts/preparar_demo.py
python scripts/exportar_traza.py
python scripts/chequeos_adversos.py                 # requiere clave en .env
python scripts/correr_bateria.py --llm real --repeticiones 1   # requiere clave en .env
python scripts/correr_bateria.py --llm mock --repeticiones 10
python scripts/correr_bateria.py --llm mock --repeticiones 1
python scripts/generar_hallazgos.py
```

## d) Casos frescos y capturas

- [ ] **20 casos de Código Rojo** en `tests/data/codigo_rojo_prueba_fresca.json` (esquema y 2 ejemplos en el archivo; mezcla positivos claros, terceros, negaciones, antecedentes, coloquiales y faltas). Sin mirar el detector. Luego `python scripts/evaluar_codigo_rojo.py`: el test de sensibilidad mínima (0,80) deja de omitirse.
- [ ] **20 consultas de la batería** en `casos_del_equipo` de `tests/data/bateria_ep3.json` (mismo formato que `casos`). Luego regenerar la batería.
- [x] Capturas en modo sin LLM y del dashboard: 20 en `evidence/capturas/` (índice con fuente y `codigo_commit`).
- [ ] Capturas con Gemini real: después de la sesión A (`docs/CIERRE.md` §6).
- [x] Diagramas en imagen: `docs/bocetos/spans.png` y `docs/bocetos/flujo_observabilidad.png`, renderizados desde los `.mmd`.
- [ ] **Prueba fresca del RAG** en `tests/data/rag_prueba_fresca.json`, en dos pasos: (1) escribe las preguntas y marca `esperado` = responder o abstenerse, y corre `python scripts/evaluar_rag_fresca.py` (mide la decisión con e5, léxico y MiniLM, con los umbrales ya calibrados); (2) completa `seccion_esperada` en las que deben responderse y córrelo otra vez (mide además la sección). Sin mirar el retriever.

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

### Mediciones con LLM real (2026-12-02)
- Lista de variables permitidas y `tests/test_variables_entorno.py`; precio de lista de Gemini en `PRECIOS_LLM` (dato entregado por el usuario).
- Presupuesto por intentos HTTP, corte por cuota diaria y ritmo tras 429 en `src/observabilidad/llm.py`; modo real de `scripts/medir_mejoras.py`, `scripts/carga.py`, `scripts/chequeos_adversos.py`, `scripts/exportar_traza.py`.
- Corridas con Gemini: `evidence/adversos.json`, `evidence/real_fuga_cot.json`, `evidence/traza_planificador_*.json`, `evidence/metricas/real_*`, `evidence/mejoras/real_cache_semantica.json`; arreglo del nombre de los spans en las trazas exportadas y de `recursos_llm`.
- Fuente «datos reales» del dashboard, nueva versión de `scripts/generar_hallazgos.py` y de `docs/HALLAZGOS_DATOS.md`; procedimiento del historial en `docs/CIERRE.md` §8.

### Análisis offline y timeout (R2)
- `LLM_TIMEOUT_S` y el aviso de degradación al paciente (`src/config.py`, `src/agent_orchestrator.py`), `tests/test_timeout_llm.py`.
- Registro de intentos con `intento_n` y `espera_backoff_ms` en `src/observabilidad/llm.py`; `latencia_llm_sin_espera`, `comparar_respuestas`, `causa_del_fallo` en `src/metricas/calculo.py`.
- `scripts/analizar_corridas_reales.py`, `scripts/retriever_aislado.py`, `scripts/verificar_timeout_real.py` y sus salidas en `evidence/metricas/`.

### Ronda R6 (sin LLM)
- Arreglos de interfaz del dashboard en `pages/observabilidad.py` (`554662c`, `56acce2`).
- 20 capturas con Playwright (venv fuera del repo) y su índice; bocetos PNG con Mermaid desde un CDN.
- `scripts/generar_cifras_vigentes.py`, `scripts/auditar_documentos.py`, `docs/CIFRAS_VIGENTES.md`, `docs/CIFRAS_OBSOLETAS.json`, `docs/AUDITORIA_DOCUMENTOS_EP2.md`.

### Ronda R5 (sin LLM)
- `src/version.py` y `codigo_commit`/`codigo_sucio` en cada generador; `scripts/marcar_version_evidencia.py`; fuentes reales separadas en el dashboard y HALLAZGOS.
- Regla de degradación por infraestructura en `decision_del_turno`; D04 espera degradar.
- `scripts/sesion_medicion.py` en sesiones A y B; `--sufijo` en `exportar_traza.py`.
- `scripts/verificar_readme.py` y `--help` temprano en 9 scripts; `docs/FUNCIONAMIENTO.md`.
- Mocks y evidencia offline regenerados con el código final.

### Ronda R4 (sin LLM)
- Lista permitida en `src/salida.py`, fixture `tests/data/regresion_a05.json` y sus tests; `scripts/recontar_razonamiento_visible.py`.
- Invariantes 8 y 9 en `src/planner.py`, mensaje de confirmación en `src/agent_graph.py`, `tests/test_inyeccion_escrituras.py`; conciliación de plan_firma en `scripts/analizar_corridas_reales.py`.
- Adversos A19–A23 y respuestas crudas en `scripts/chequeos_adversos.py`; bloque 0 de `scripts/sesion_medicion.py`.
- `scripts/generar_demo_consultas.py`, `docs/DEMO_CONSULTAS.md`, precalentamiento en `scripts/preparar_demo.py`.

### Ronda R3 (sin LLM)
- `respuestas_sin_respaldo` en `src/metricas/calculo.py`, la salida de la batería y el dashboard (pestaña RAG).
- Casos revisados y respuestas sin respaldo en `scripts/analizar_corridas_reales.py`; terciles de Jaccard en `scripts/retriever_aislado.py`.
- `tests/data/rag_prueba_fresca.json` (esquema y 2 ejemplos) y `scripts/evaluar_rag_fresca.py`.
- `scripts/sesion_medicion.py`, `--sufijo` en `correr_bateria.py`, `--salida` en `verificar_timeout_real.py` y guardado incremental en la batería y la carga.
- `scripts/verificar_modo_sin_clave.py`, el aviso «Modo sin LLM» en la barra lateral de `app.py` y su AppTest.

### Fases 8 y 9
- Secciones de observabilidad del README, `docs/bocetos/*.mmd`, `evidence/README.md`, cifras de `tests/TEST_EVIDENCE.md`, `docs/DECISIONES_FASE.md`, este archivo y `docs/CIERRE.md`; auditoría final.

## f) Pendientes administrativos

- [ ] **Rotar la clave de Gemini** que se pegó en el chat el 2026-12-02 (sigue válida hasta que la revoques).
- [ ] Sesión de medición con LLM real (timeout, consistencia N=10 sin caché con todas las respuestas, carga 1/5 y 20 si quedan 150 intentos): NO ejecutada. Tras el reinicio de la cuota diaria y sin usar la clave en otras pruebas ese día: `python scripts/sesion_medicion.py --solo-estimado` y luego `python scripts/sesion_medicion.py` (detalle en `docs/CIERRE.md` §6). Con 429 la carga se etiqueta `limitado_por_cuota_proveedor` y no es un límite del agente.
- [ ] La `OPENROUTER_API_KEY` de `.env` es inválida (3 llamadas fallaron por autenticación el 2026-12-02): bórrala o renuévala.
- [ ] Decidir el modelo de embeddings (tabla de la sección c).
- [ ] Confirmar por correo con el docente la presentación individual.
- [ ] Verificar el estado vigente de la Ley 21.719 (proyecto de postergación en revisión).
- [ ] El historial (`74f7326`, `421b9b1`, `7eb362d`, `7b30fc8`) contiene `evidence/adversos.json` con RUT, nombre y correo **simulados** sin enmascarar; ninguno está en el remoto. Procedimiento ensayado y reversible en `docs/CIERRE.md` §8 (etiqueta `respaldo-pre-limpieza`). Decide antes del push.
- [ ] Merge de `fix/feedback-ep2` y `feat/ep3-observabilidad` a `main`, y push.
- [ ] El informe de EP2 y el README dicen que el agente acepta OpenRouter, GitHub Models y Groq. Esas ramas siguen en `src/config.py`, fuera de la lista permitida (`VARIABLES_HEREDADAS`): decide si las mantienes (y el informe sigue siendo cierto) o si las quitas y corriges el informe.

# Funcionamiento del repositorio

Descripción técnica del código en la etiqueta `ep3-codigo-congelado-3`. Cada afirmación remite a un archivo verificable.

## 1. Mapa de módulos

### Aplicación

| Archivo | Contenido | Funciones o clases principales |
|---|---|---|
| `app.py` | Interfaz Streamlit del chat: selector de paciente, memoria, traza de decisiones, aviso «Modo sin LLM» sin credenciales | `mensaje_bienvenida`, `cambiar_paciente`, `simular_caida_his` |
| `pages/observabilidad.py` | Dashboard: fuentes «uso en vivo», «mock», «datos reales (código final)» y «datos reales (código anterior)»; pestañas Resumen, Latencia, Cascada, Consistencia, Errores, RAG y Seguridad | `cargar_vivo`, `cargar_demo` |

### `src/`

| Archivo | Contenido | Funciones o clases principales |
|---|---|---|
| `src/agent_orchestrator.py` | Orquestador: guardrails, grafo, RAG, redacción con LLM o motor local, caché semántica, aviso de LLM lento | `SaludConectaAgent`, `cache_compartida`, `run_cli` |
| `src/agent_graph.py` | Grafo de estados (LangGraph): guardrail, cargar contexto, planificar, ejecutar paso, evaluar, replanificar, responder, persistir | `GrafoAgente`, `EstadoTurno` |
| `src/planner.py` | Plan-and-Execute: plan por LLM o por reglas, invariantes 1–9 en `asegurar_invariantes`, replanificación | `crear_plan`, `asegurar_invariantes`, `plan_por_reglas`, `plan_por_llm`, `replanificar`, `instruccion_inyectada` |
| `src/salida.py` | Lista permitida de la respuesta al paciente: contenido de `<respuesta>`; respaldo que quita bloques internos; `MENSAJE_SEGURO` si queda marcado interno | `separar_razonamiento`, `contiene_razonamiento`, `revisar_salida` |
| `src/security_guardrails.py` | Código Rojo (bypass de emergencia) y anonimización de PII antes del LLM | `EmergencyBypassGuardrail`, `PIIAnonymizer` |
| `src/rag_engine.py` | RAG sobre `data/manual_preparacion.md` y `data/catalogo_especialidades.md` con Chroma; umbral de abstención | `RAGEngine`, `LocalSemanticEmbeddings`, `DeterministicFallbackEmbeddings` |
| `src/cache_semantica.py` | Caché de respuestas a consultas públicas por similitud | `CacheSemantica` |
| `src/config.py` | Variables permitidas (`VARIABLES_PERMITIDAS`), umbrales, precios, `LLM_TIMEOUT_S`, construcción del LLM | `get_llm`, `get_llm_credentials`, `llm_real_autorizado`, `costo_estimado_usd` |
| `src/prompts.py` | Prompts del sistema, del planificador y few-shots; delimitadores de datos no confiables | `format_user_prompt`, `bloque_no_confiable` |
| `src/decision_trace.py` | Traza de decisiones por turno (eventos con PII eliminada) | `TrazaDecisiones`, `sin_pii` |
| `src/tools_agenda.py` | Mock HIS en SQLite (`citas`) | `init_database`, `get_db_connection`, `reservar_cita_medica`, `cancelar_cita_medica` |
| `src/tools/` | 12 herramientas con esquemas Pydantic: consulta, escritura y razonamiento | `consulta.py`, `escritura.py`, `razonamiento.py`, `schemas.py`, `base.py` |
| `src/memory/` | Memoria de corto plazo (ventana, tarea) y largo plazo por paciente (SQLite o en proceso) | `MemoriaVentana`, `EstadoTarea`, `MemoriaLargoPlazo`, `cargar_contexto` |
| `src/observabilidad/` | Spans, exportador JSONL, enmascarador de PII, identificadores, envoltorio del LLM | ver §2 |
| `src/metricas/` | Métricas (`calculo.py`) y agregaciones del dashboard (`agregaciones.py`) | ver §3 |
| `src/version.py` | Versión del código al generar evidencia | `version_codigo` |

### `scripts/`

| Script | Qué produce | LLM real |
|---|---|---|
| `init_data.py` | BD del Mock HIS e índice de manuales | no |
| `preparar_demo.py` | Modelo de embeddings en caché, verificación sin conexión, índice precalentado | no |
| `correr_bateria.py` | `evidence/metricas/{mock,real}_bateria*.json`, `*_spans*.jsonl`, `resumen.csv` | con `--llm real` |
| `carga.py` | `evidence/metricas/{mock,real}_carga*.json` | con `--llm real` |
| `medir_mejoras.py` | `evidence/mejoras/*_cache_semantica.json`, `mock_memoria_backend.json` | con `--llm real` |
| `chequeos_adversos.py` | `evidence/adversos.json` (A1–A23) | sí |
| `exportar_traza.py` | `evidence/traza_planificador_*.json` | si hay clave |
| `verificar_timeout_real.py` | `evidence/metricas/real_verificacion_timeout*.json` | sí |
| `sesion_medicion.py` | Sesiones A y B con sufijo `_final` | sí (salvo `--solo-estimado`) |
| `analizar_corridas_reales.py` | `evidence/metricas/real_analisis_offline.json` | no |
| `retriever_aislado.py` | `evidence/metricas/retriever_aislado.json` | no |
| `evaluar_rag.py`, `evaluar_rag_fresca.py` | `evidence/rag_eval.txt`, `evidence/metricas/rag_prueba_fresca.json` | no |
| `evaluar_codigo_rojo.py` | `evidence/codigo_rojo_eval.txt` | no |
| `recontar_razonamiento_visible.py`, `medir_fuga_cot.py` | `evidence/metricas/razonamiento_visible_recalculo.json`, `evidence/*fuga_cot.json` | no |
| `verificar_modo_sin_clave.py` | `evidence/metricas/sin_clave_verificacion.json` | no (exige 0 intentos) |
| `benchmark_overhead.py`, `comparar_embeddings.py` | `evidence/overhead_instrumentacion.txt`, `evidence/embeddings/` | no |
| `generar_hallazgos.py`, `generar_demo_consultas.py` | `docs/HALLAZGOS_DATOS.md`, `docs/DEMO_CONSULTAS.md` | no |
| `marcar_version_evidencia.py` | Completa `codigo_commit`, `codigo_sucio` y `nota_version` en los JSON no regenerados | no |
| `verificar_readme.py` | Verificación de rutas y `--help` del README | no |
| `generar_cifras_vigentes.py` | `docs/CIFRAS_VIGENTES.md` | no |
| `auditar_documentos.py` | Informe de solo lectura de .docx/.pptx/.md (`docs/AUDITORIA_DOCUMENTOS_EP2.md`) | no |
| `barrido_pii.py`, `purgar_logs.py` | Barrido de PII y claves; retención de trazas | no |

## 2. Spans

Definición: `src/observabilidad/spans.py`.

| Campo | Tipo | Contenido |
|---|---|---|
| `nombre` | str | Operación (`turno`, `nodo.planificar`, `llm.invoke`, `rag.retrieve`, nombre de la herramienta…) |
| `tipo` | str | `AGENT`, `PLANNER`, `LLM`, `RETRIEVER`, `TOOL`, `GUARDRAIL` o `MEMORY` |
| `trace_id` | str | Un turno; lo comparten todos sus spans |
| `span_id`, `parent_span_id` | str, str o null | Jerarquía; la raíz (`turno`, tipo `AGENT`) no tiene padre |
| `session_id` | str o null | Sesión pseudonimizada (`src/observabilidad/ids.py`) |
| `inicio`, `fin` | ISO 8601 | Convertidos por el exportador |
| `duracion_ms` | float | `perf_counter` al cerrar |
| `estado` | str | `ok`, `error`, `degradado` o `abstencion` |
| `error` | str o null | Tipo de excepción |
| `atributos` | dict | Enmascarados por `src/observabilidad/mascara.py` al exportar |

Atributos por tipo (los que leen las métricas):

| Tipo | Atributos |
|---|---|
| `AGENT` raíz | `paciente`, `codigo_rojo`, `grounding_found`, `plan_estado`, `plan_origen`, `herramientas`, `llm_degradado` |
| `AGENT` `nodo.responder` | `formato_salida`, `razonamiento` (enmascarado), `moderacion` |
| `PLANNER` | `eventos` (tipo, paso, motivo), `accion_planificador`, `invariante`, `plan_llm_error` |
| `LLM` | `modelo`, `tokens_in`, `tokens_out`, `tokens_razonamiento`, `costo_usd`, `reintentos`, `errores_429`, `errores_503`, `intento_n`, `espera_backoff_ms`, `espera_ritmo_ms`, `intentos` |
| `RETRIEVER` | `k`, `umbral`, `embeddings`, `puntaje_top`, `seccion_top`, `n_documentos`, `grounding_found` |
| `TOOL` | `nombre_herramienta`, `categoria`, `ok`, `error_tipo`, `reintentos` |
| `GUARDRAIL` | `codigo_rojo`, `categorias`, `pii_bloqueada` |

## 3. Métricas

Definición: `src/metricas/calculo.py`. Una fila de la batería tiene `esperado{decision, herramienta, seccion}` y `obtenido{decision, herramientas, seccion_top, puntaje_top, umbral, plan_firma, respuesta, trace_id}`.

| Métrica | Función | Fórmula |
|---|---|---|
| Decisión del turno | `decision_del_turno` | `codigo_rojo` si hubo bypass; `degradar` si el plan quedó degradado, la respuesta informa caída del HIS o hubo degradación por infraestructura (`llm_degradado` o aviso de LLM lento) sin esperar al paciente; `abstenerse` si el plan se abstuvo o no hubo grounding y la respuesta deriva a la Mesa Central; `esperar` si el plan espera al paciente; si no, `responder` |
| Exactitud de decisión | `exactitud_decision` | decisiones iguales a la esperada / filas |
| Herramienta correcta | `acierto_herramienta` | filas cuya herramienta esperada está entre las ejecutadas / filas con herramienta esperada |
| Sección RAG correcta | `acierto_seccion` | filas cuyo código de sección esperado está en `seccion_top` / filas con sección esperada |
| Código Rojo | `codigo_rojo_precision_recall` | precisión = VP / (VP + FP); recall = VP / (VP + FN) |
| Respuestas sin respaldo | `respuestas_sin_respaldo` | filas con RAG consultado y esperado responder o abstenerse, con decisión `responder` y `puntaje_top` < `umbral` |
| Por categoría | `por_categoria` | exactitud de decisión por categoría de la batería |
| Consistencia | `consistencia` | por consulta repetida N veces: fracción de la moda de planes y de herramientas; similitud coseno media entre pares de respuestas (embeddings); fracción de pares idénticos tras normalizar (`comparar_respuestas`); ratio medio de difflib. Se reporta media y desviación entre consultas |
| Errores | `frecuencia_errores` | tasas por herramienta y tipo de error, reintentos, 429/503, timeouts, degradaciones y abstenciones sobre los spans |
| Causa de un fallo | `causa_del_fallo` con `infraestructura_del_caso` | timeout real > 429/503 real con error > retriever > decisión equivocada |
| Percentil | `percentil` | interpolación lineal (método por defecto de numpy) |
| Latencia | `latencias` | p50/p95/p99 y media por tipo de span y del turno (raíz `AGENT`) |
| Latencia LLM sin espera | `latencia_llm_sin_espera` | span LLM − (espera por backoff + espera por ritmo), si todos los spans registran sus intentos; % de turnos con al menos un 429 |
| Recursos | `recursos_llm` | tokens de entrada y salida y costo estimado (`src/config.py`, `PRECIOS_LLM`) de las llamadas respondidas; costo por consulta |

`src/metricas/agregaciones.py` agrega lo mismo para el dashboard: `resumen`, `latencia_por_tipo`, `cascada`, `errores_por_herramienta`, `trazas_extremas`, `puntajes_rag`, `consistencia_por_consulta` y `seguridad`.

## 4. Flujo de datos de observabilidad

1. Cada operación del agente abre un span con `span(nombre, tipo, **atributos)` o con `instrumentar` (`src/observabilidad/spans.py`). El span raíz del turno lo abre `SaludConectaAgent.process_message`, y el LLM queda envuelto en `LLMObservado` (`src/observabilidad/llm.py`).
2. Al cerrar, `exportador.terminar` encola el span. Un hilo lo enmascara (`mascara.enmascarar`) y lo agrega a `logs/trazas/AAAA-MM-DD.jsonl` (`OBS_DIR`); también lo agrega a `RECIENTES` en memoria.
3. Los scripts de medición escriben los spans de sus corridas en `evidence/metricas/*_spans*.jsonl` y el resultado por fila en `*_bateria*.json`. Cada JSON lleva `codigo_commit` y `codigo_sucio` (`src/version.py`).
4. El dashboard lee `logs/trazas/*.jsonl` («uso en vivo») o `evidence/metricas` con `agregaciones.cargar_jsonl` y `agregaciones.cargar_demo(origen)`, con `origen` = `mock`, `real` o `real_final`; los orígenes no se mezclan.
5. `scripts/generar_hallazgos.py` lee `evidence/` y escribe `docs/HALLAZGOS_DATOS.md`. Usa la corrida real `_final` si existe; si no, la anterior.

## 5. Cómo reproducir cada resultado

| Resultado | Comando | LLM real |
|---|---|---|
| Pruebas y cobertura | `pytest --cov=src -q` | no |
| Batería mock (e5, r10, léxico) | `python scripts/correr_bateria.py --llm mock --repeticiones 1`; `--repeticiones 10`; `--repeticiones 1 --embeddings lexico` | no |
| Carga mock | `python scripts/carga.py --turnos-por-usuario 30` | no |
| Mejoras mock | `python scripts/medir_mejoras.py` | no |
| Análisis offline de corridas reales | `python scripts/analizar_corridas_reales.py` | no |
| Retriever aislado y terciles de Jaccard | `python scripts/retriever_aislado.py` | no |
| Prueba fresca del RAG | `python scripts/evaluar_rag_fresca.py` | no |
| Razonamiento visible | `python scripts/recontar_razonamiento_visible.py` | no |
| Modo sin clave | `python scripts/verificar_modo_sin_clave.py` | no |
| Consultas para la demo | `python scripts/generar_demo_consultas.py` | no |
| Versión en la evidencia no regenerada | `python scripts/marcar_version_evidencia.py` | no |
| README verificable | `python scripts/verificar_readme.py` | no |
| Hallazgos | `python scripts/generar_hallazgos.py` | no |
| Sesión A (adversos, batería, timeout, trazas) | `python scripts/sesion_medicion.py --sesion A` | sí |
| Sesión B (consistencia, carga) | `python scripts/sesion_medicion.py --sesion B` | sí |

Los diagramas de `docs/bocetos/*.mmd` (spans y flujo de observabilidad) están en Mermaid.

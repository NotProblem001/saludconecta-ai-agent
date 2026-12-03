# Cierre de la implementación EP3 (y cierres de EP2)

Solo hechos y datos al 2026-12-02. Rama `feat/ep3-observabilidad`, creada desde `fix/feedback-ep2`; sin push.
Actualizado tras las mediciones con LLM real (`gemini-3.5-flash-lite`, Free Tier) del mismo día y tras el análisis offline de esas corridas (R2), que corrige cómo se leen la exactitud y el acierto RAG.
Las conclusiones y recomendaciones las escribe el equipo.

## 1. Cambios realizados

| Fase | Commits | Archivos principales | Cubre |
|---|---|---|---|
| F1 Trazabilidad | `ebed7a7` feat(observabilidad): spans JSONL con PII enmascarada en todo el agente | `src/observabilidad/`, instrumentación en orquestador, grafo, planificador, herramientas, RAG; `scripts/benchmark_overhead.py`, `scripts/barrido_pii.py` | IE3, IE8 |
| F2.1 Fuga del CoT | `fac2def` fix(salida): el razonamiento interno del LLM no llega al paciente | `src/salida.py`, `src/prompts.py`, `scripts/medir_fuga_cot.py`, A17–A18 | EP2 punto 7, IE8 |
| F2.2 Código Rojo | `f1664e8` feat(guardrail): Código Rojo para terceros, metáforas y normalización; prueba fresca para el equipo | `src/security_guardrails.py`, `tests/data/codigo_rojo_*.json`, `scripts/evaluar_codigo_rojo.py` | EP2 punto 6, IE1, IE8 |
| F2.3–2.4 RAG y evidencia | `bb1b4e3` feat(rag): comparación de embeddings con y sin torch…; `8aa83d4` docs(evidence): pytest con cobertura tras la fase 2 | `scripts/comparar_embeddings.py`, `scripts/preparar_demo.py`, `scripts/exportar_traza.py`, `evidence/embeddings/` | EP2 puntos 3 y 5, IE2 |
| F3 Métricas | `700d212` feat(metricas): precisión, consistencia…; `755ee6d` feat(metricas): batería EP3 de 64 consultas…; `da028c7` feat(metricas): prueba de carga…; `449435f` docs: registro de lo generado… | `src/metricas/calculo.py`, `tests/data/bateria_ep3.json`, `scripts/correr_bateria.py`, `scripts/carga.py`, `evidence/metricas/` | IE1, IE2 |
| F4 Seguridad | `bbf6750` feat(seguridad): límites de ejecución, integridad del corpus…; `9b559f7` docs(evidence): batería y carga regeneradas… | `src/agent_graph.py`, `src/observabilidad/llm.py`, `src/rag_engine.py`, `src/prompts.py`, `src/salida.py`, `scripts/purgar_logs.py`, `docs/SEGURIDAD_Y_ETICA.md` | IE8 |
| F5 Dashboard | `3ac33cd` feat(dashboard): página de observabilidad… | `pages/observabilidad.py`, `src/metricas/agregaciones.py` | IE4, IE6 |
| F6 Hallazgos | `01331b6` docs(hallazgos): cuellos de botella, anomalías y efectos medidos… | `scripts/generar_hallazgos.py`, `docs/HALLAZGOS_DATOS.md` | IE3, IE6 |
| F7 Mejoras | `36bd256` feat(escalabilidad): caché semántica… y memoria externalizable… | `src/cache_semantica.py`, `src/memory/long_term.py`, `scripts/medir_mejoras.py`, `evidence/mejoras/` | IE7, EP2 punto 4 |
| F8 Entrega | `1bfd11b` docs: instrucciones de observabilidad…; `d6af325` test(ui): la prueba de la interfaz usa embeddings léxicos…; `89315d8` docs(evidence): cifras finales de pruebas… | `README.md`, `docs/bocetos/`, `tests/TEST_EVIDENCE.md`, `evidence/README.md` | IE5 (repositorio), EP2 punto 5 |
| F9 Cierre | `2cb6c26` docs: cierre de EP3… | `docs/CIERRE.md`, `docs/TE_TOCA_A_TI.md`, `evidence/README.md` | — |
| R0 Control de claves | `66f67fb` chore(config): lista de variables de entorno permitidas… | `src/config.py` (`VARIABLES_PERMITIDAS`, `llm_real_autorizado`, precio de Gemini), `tests/test_variables_entorno.py` | IE8 |
| R6 Capturas, bocetos y auditoría (0 intentos HTTP) | `554662c` y `56acce2` fix(ui) del dashboard (etiqueta `ep3-codigo-congelado-3`); `9c2371f` 20 capturas; `bc84ea9` bocetos PNG; `aec66bb` CIFRAS_VIGENTES; `b94ae59` auditor de documentos; `a8777da` trazabilidad del historial; y el commit de documentos | `pages/observabilidad.py`, `evidence/capturas/`, `docs/bocetos/*.png`, `scripts/generar_cifras_vigentes.py`, `scripts/auditar_documentos.py`, `docs/CIFRAS_*`, `docs/AUDITORIA_DOCUMENTOS_EP2.md` | IE4, IE8; EP2 1, 2 y 5 |
| R5 Cierre: evidencia = código final (0 intentos HTTP) | `218920b` versión de código en cada JSON y fuentes reales separadas; `630575b` degradación por infraestructura = degradar y D04; `b43ed5f` sesiones A y B; `48a4e7e` verificar_readme y --help; `0b8d61e` HALLAZGOS con fuente final; `0a9cc68` mocks y evidencia offline regenerados (etiqueta `ep3-codigo-congelado`); `787e330` pruebas sin `.git` (etiqueta `ep3-codigo-congelado-2`); y el commit de documentos | `src/version.py`, `src/metricas/calculo.py`, `src/metricas/agregaciones.py`, `pages/observabilidad.py`, `scripts/sesion_medicion.py`, `scripts/verificar_readme.py`, `scripts/marcar_version_evidencia.py`, `evidence/`, `docs/FUNCIONAMIENTO.md` | IE1, IE4, IE7; demo |
| R4 Correcciones offline (0 intentos HTTP) | `db116c3` fix(salida): lista permitida y regresión A05; `ecd4852` recuento de razonamiento visible; `d307e82` y `33db23d` fix(planner): invariantes 8 (escrituras pedidas por instrucciones inyectadas) y 9 (confirmación antes de cancelar o reprogramar); `291bf46` conciliación de plan_firma; `01c2b10` adversos A19–A23 en la sesión; `c549529` consultas para la demo y arranque sin conexión; y el commit de documentos | `src/salida.py`, `src/planner.py`, `src/agent_graph.py`, `src/agent_orchestrator.py`, `scripts/chequeos_adversos.py`, `scripts/sesion_medicion.py`, `scripts/recontar_razonamiento_visible.py`, `scripts/generar_demo_consultas.py`, `scripts/preparar_demo.py`, `docs/DEMO_CONSULTAS.md` | IE1, IE5, IE6; EP2 (CoT, seguridad); demo |
| R3 Análisis offline y preparación (0 intentos HTTP) | `7c94160` respuestas sin respaldo; `75a0d6b` casos revisados; `a13b267` terciles de Jaccard; `ce5b171` prueba fresca del RAG; `317f40e` sesión de medición; `0ff051d` modo sin clave; y el commit de documentos | `src/metricas/calculo.py`, `pages/observabilidad.py`, `app.py`, `scripts/analizar_corridas_reales.py`, `scripts/retriever_aislado.py`, `scripts/evaluar_rag_fresca.py`, `scripts/sesion_medicion.py`, `scripts/verificar_modo_sin_clave.py`, `tests/data/rag_prueba_fresca.json`, `evidence/metricas/` | IE1, IE2, IE6; demo |
| R2 Análisis offline y timeout | `ceac6a1` fix(llm): timeout configurable `LLM_TIMEOUT_S`…; `3540464` intentos por span con `espera_backoff_ms`; `281cdcc` consistencia con igualdad exacta y difflib…; `43c04df` análisis offline de la batería real; `871a903` retriever aislado; `eaeb13e` verificación real del timeout; y el commit de documentos | `src/config.py`, `src/agent_orchestrator.py`, `src/observabilidad/llm.py`, `src/metricas/calculo.py`, `scripts/analizar_corridas_reales.py`, `scripts/retriever_aislado.py`, `scripts/verificar_timeout_real.py`, `evidence/metricas/` | IE1, IE2, IE6; demo |
| R1 Mediciones con LLM real | `c9ef908` prefijos mock_/real_; `0969fc7` presupuesto por intentos HTTP…; `d8d599c` adversos A1–A18; `0b30785` fix(trazas)…; `b909fa5` batería real y dashboard; `1238244` consistencia; `179761c` cuota diaria y caché; y el commit de documentos | `src/observabilidad/llm.py`, `src/metricas/calculo.py`, `scripts/` de medición, `pages/observabilidad.py`, `evidence/real_*`, `evidence/metricas/real_*`, `evidence/mejoras/real_cache_semantica.json` | IE1, IE2, IE3, IE4, IE6, IE7; EP2 puntos 5 y 7 |

Estado final: `pytest`: **327 aprobadas, 1 omitida, cobertura 92 %** (`evidence/pytest_cov.txt`). Venv nuevo desde `git archive ep3-codigo-congelado` con `pip install --no-cache-dir` (torch solo CPU 2.15.0+cpu y luego `requirements.txt`): 2 fallas en `tests/test_marcar_version.py`, que consultaban el historial de git (la copia de `git archive` no tiene `.git`). Se corrigieron en `787e330` (se omiten sin `.git`), con la etiqueta nueva `ep3-codigo-congelado-2`. Con ese cambio, el venv limpio da 322 aprobadas, 3 omitidas y 92 %; solo difiere `src/config.py` (35 frente a 37 líneas sin cubrir, sin `.env`). Comandos manuales en §6. Las 3 pruebas del auditor de documentos (R6) no se verificaron en un venv limpio.

Presupuesto de LLM real: **496 intentos HTTP de 1.500** (incluye reintentos, 429 y las llamadas de verificación). Por bloque:

| Bloque | Llamadas lógicas | Intentos HTTP | 429 del proveedor | Resultado |
|---|---:|---:|---:|---|
| Prueba de la clave y preflight | 2 | 2 | 0 | OK, 1,5 s |
| (a) Adversos, primera corrida con timeout de 8 s (detenida, no guardada) | 23 | 23 | 0 | 16 timeouts |
| (a) Adversos A1–A18 | 26 | 27 | 1 | 18/18 |
| (f) Trazas del planificador (2 exportaciones; la primera tenía el defecto de nombres) | 6 | 6 | 0 | — |
| (b) Batería completa | 77 | 79 | 4 | 43/64; de los 21 errores, 0 por timeout o 429/503, 16 por retriever bajo el umbral, 5 de decisión (análisis offline, 0 intentos) |
| (c) Consistencia 10 × 20 | 190 | 201 | 11 | — |
| (e) Caché antes / después | 89 / 50 | 96 / 53 | 3 / 4 | 2 turnos NO MEDIDO (cuota diaria) |
| Verificaciones de cuota y caché repetida | 5 | 5 | 3 | cuota diaria confirmada (`...PerDay...`) |
| (d) Carga 1/5/20 | — | 0 | — | NO MEDIDO (cuota diaria): 78 turnos planificados |
| R2: verificación del timeout de 30 s | 4 | 4 | 1 (cuota diaria) | 3/3 sin timeout (1,5–2,0 s); 2 consultas NO MEDIDO (cuota diaria) |
| R2: análisis offline y retriever aislado | 0 | 0 | — | Sin llamadas al LLM |
| R6: capturas con la app sin clave, bocetos y auditoría de documentos | 0 | 0 | — | Streamlit con `OPENAI_API_KEY` vacía; el dashboard solo lee `evidence/` |
| R5: versión de la evidencia, mocks regenerados, sesiones A y B preparadas | 0 | 0 | — | Sin llamadas al LLM; el modo sin clave verifica `LLAMADAS["total"]` = 0 |
| R4: correcciones de salida y planificador, recuento offline, consultas de demo | 0 | 0 | — | Sin llamadas al LLM; el modo sin clave verifica `LLAMADAS["total"]` = 0; `chequeos_adversos.py` no se ejecutó |
| R3: análisis offline, prueba fresca, modo sin clave y estimado de la sesión | 0 | 0 | — | Sin llamadas al LLM; el modo sin clave verifica `LLAMADAS["total"]` = 0 |

## 2. Estado por indicador (auditoría F9, solo lectura)

El árbol de trabajo está limpio al auditar, así que HEAD y working tree coinciden.

### Feedback de EP2

| # | Punto | HEAD | Working tree | Evidencia | Qué falta |
|---|---|---|---|---|---|
| 1 | Marcadores sin completar | FAIL | FAIL | `docs/decisiones_diseno.md:21,39,56,77,99`; `docs/estructura_ppt.md:45`; `docs/guion_demo.md:81`; `README.md:276,280`; `tests/TEST_EVIDENCE.md:573`; informe §8 y §9; diapositiva 12 | Textos de autoría (sección a de `TE_TOCA_A_TI.md`) |
| 2 | Declaración de IA | FAIL | FAIL | Informe §8 con marcador; `README.md:276`; no hay diapositiva | Redactarla; la lista fiel de usos está en `TE_TOCA_A_TI.md` §e |
| 3 | RAG semántico | PARCIAL | PARCIAL | Modo por defecto e5-small (`src/config.py`), umbral 0,89 calibrado con partición (`tests/RAG_EVAL.md`), prefijos e5 testeados (`test_e5_usa_prefijos_query_y_passage`) | La tabla de evaluación no está en el informe; el conjunto de prueba tiene 10 preguntas; decisión de modelo pendiente |
| 4 | Versiones y escalado | PARCIAL | PARCIAL | `requirements.txt` con `==` (15 dependencias); instalación limpia OK | Justificación de escalado en ADR-003 (hechos medidos en `TE_TOCA_A_TI.md`) |
| 5 | Evidencia en `evidence/` | PARCIAL | PARCIAL | `pytest_cov.txt`, trazas del planificador con spans, métricas, carga, mejoras | Capturas con Gemini real después de la sesión A (las de modo sin LLM y del dashboard están en `evidence/capturas/`). Trazas y adversos con LLM real medidos con código anterior a `d307e82` (`traza_planificador_*.json`, `adversos.json`); con el código final, sesión A (§6) |
| 6 | Código Rojo etiquetado | PARCIAL | PARCIAL | 60 casos; `evidence/codigo_rojo_eval.txt` (dev 100/100 %, dev_2 100/100 %); 0 FN en suicidio y positivos claros (test) | Prueba independiente vacía (`codigo_rojo_prueba_fresca.json`); actualizar las tasas del informe §7 |
| 7 | Regresión de puntos fuertes | PASS | PASS | 12 herramientas Pydantic; `test_pii_no_llega_al_llm_ni_a_la_memoria`; 9 invariantes en `asegurar_invariantes` (`src/planner.py:236`; 8 en `:282`, 9 en `:296`, 7 en `:300`); `test_paciente_vuelve_otro_dia…`; 29/29 escenarios; 16/16 adversos de EP2; 18/18 con Gemini y el prompt actual, 0 respuestas con razonamiento visible con el detector anterior; con el actual, 1 de 102 respuestas EP3 guardadas (A05: `<razonamiento_interno>` y `<tool_call>`), 0 tras el parser corregido (`evidence/metricas/razonamiento_visible_recalculo.json`) | — |

### Rúbrica EP3

Versión: las cifras con LLM real de esta tabla son de corridas con código anterior a `d307e82` (invariantes 8 y 9). Las del código final saldrán de las sesiones A y B (§6). Las cifras mock y offline son del código final (`codigo_commit` `0b8d61e`).

| IE | Indicador (peso) | HEAD | Working tree | Evidencia | Qué falta |
|---|---|---|---|---|---|
| IE1 | Precisión, consistencia, errores (15 %) | PASS | PASS | `real_bateria.json`: decisión 67,2 % (66,7 % sin turnos degradados por infraestructura; 67,2 % solo sin reintentos), herramienta 92,9 %, sección 76,2 %, Código Rojo 7/7 y 0 FP; causa de los 21 errores: 16 retriever, 5 decisión, 0 infraestructura; retriever aislado e5 58,6 %, léxico 72,4 %, MiniLM 58,6 % (`retriever_aislado.json`); consistencia válida (caché apagada); `real_bateria_r10_s20.json`: planes 0,91 ± 0,19, herramientas 0,98 ± 0,07, similitud 0,998 ± 0,006; errores y 429 por bloque | Casos del equipo (20); batería, adversos y consistencia con LLM real y el código final: sesiones A y B (§6) |
| IE2 | Latencia y recursos (10 %) | PARCIAL | PARCIAL | Con LLM real: turno p50 1,6 s / p95 24,3 s / p99 45,5 s; LLM p50 1,6 s; span LLM sin reintentos p95 3,4 s; turnos con 429: 5,9 %; tokens y costo equivalente a lista USD 0,085 (0,00115 por consulta); RSS y CPU; overhead 3,4 % | Carga con LLM real NO MEDIDO (cuota diaria); TTFT NO MEDIDO (sin streaming); espera por backoff de las corridas guardadas NO MEDIDO (se registra desde R2); latencia con el código final: sesiones A y B |
| IE3 | Logs estructurados y cuellos de botella (15 %) | PASS | PASS | JSONL por día con jerarquía de spans (`tests/test_observabilidad.py`); top 5 con LLM real en `docs/HALLAZGOS_DATOS.md` §1 (`llm.invoke` 99,4 % del tiempo propio); las trazas exportadas conservan el nombre de cada span | — |
| IE4 | Dashboard (10 %) | PARCIAL | PARCIAL | `pages/observabilidad.py` (7 pestañas, filtros, fuentes separadas «mock», «datos reales (código final)» y «datos reales (código anterior)», con la nota de versión de cada corrida); prueba de humo de las tres en `tests/test_agregaciones.py` | Capturas del dashboard con la fuente «datos reales (código final)» después de la sesión A; revisión visual hecha en R6 (`evidence/capturas/`) |
| IE5 | Informe (10 %) | NO VERIFICABLE | NO VERIFICABLE | Insumos listados en `TE_TOCA_A_TI.md` §c | Redactar el informe de 5 páginas |
| IE6 | Patrones y anomalías (10 %) | PASS | PASS | `docs/HALLAZGOS_DATOS.md` §3–§8 con LLM real (timeouts a 8 s, 429, cuota diaria, planes descartados, CoT, causa de cada error, retriever aislado); pestañas RAG y Errores del dashboard | Interpretación del equipo |
| IE7 | Mejoras y escalabilidad (10 %) | PARCIAL | PARCIAL | Caché con LLM real (`real_cache_semantica.json`): llamadas 89 → 50, 83,7 % de aciertos, 0 falsos; memoria externalizable; carga mock | Carga con LLM real NO MEDIDO (cuota diaria; preparada en la sesión B); enrutamiento fuera (un solo modelo en `.env`); recomendaciones del equipo |
| IE8 | Seguridad, ética y normativa (10 %) | PARCIAL | PARCIAL | 19 controles con test (`docs/SEGURIDAD_Y_ETICA.md`); lista de variables permitidas con test; barrido de PII 0 en evidence y en los commits nuevos | Justificación normativa (Ley 21.719, Ley 20.584, OWASP) |
| IE9 | Lenguaje técnico (10 %) | NO VERIFICABLE | NO VERIFICABLE | Depende del informe y la presentación | — |

## 3. Punto de rendimientos decrecientes

| Área | ¿Quedan mejoras que aporten? | Evidencia | Fuera por no cumplir el criterio |
|---|---|---|---|
| Observabilidad | No | Todos los tipos de span instrumentados; overhead 3,4 % (`evidence/overhead_instrumentacion.txt`); PII 0 | Exportación OTel a un backend real (no hay colector configurado) |
| Métricas | No: las métricas reales están medidas; repetirlas solo cambia la muestra | `evidence/metricas/resumen.csv`, `real_*` | Carga real (cuota diaria) |
| Seguridad | No | 19 controles, cada uno con test; 0 escrituras indebidas y 0 PII ajena en la batería | Moderación semántica con un modelo clasificador (no pedida) |
| Dashboard | No en código | 7 pestañas; agregaciones testeadas; revisión visual con 15 capturas (R6) | Tokens «NO MEDIDO» en la corrida real (lógica de `src/`, reportado) |
| RAG | Sí, pero requiere tu decisión de modelo | Retriever aislado (sin LLM, 29 consultas que dependen del RAG): e5 58,6 % (0 FP, 12 FN), léxico 72,4 % (0 FP, 8 FN), MiniLM 58,6 % (6 FP, 6 FN); 16 de los 21 errores de la batería real son del retriever; 21 de 64 consultas a ≤ 0,02 del umbral de e5 (`docs/HALLAZGOS_DATOS.md` §8) | Recalibrar el umbral o cambiar el modelo por defecto (regla 5) |
| Código Rojo | No con los casos actuales: desarrollo y dev_2 ya están en 100 % | `evidence/codigo_rojo_eval.txt` | Ajustes sin casos nuevos serían sobreajuste; falta la prueba fresca |
| Mejoras | No | Caché con LLM real: 0 falsos aciertos, −44 % de llamadas | Enrutamiento de modelos (7.2): un solo modelo en `.env` |

## 4. Lo que no se pudo hacer y por qué

| Qué | Motivo |
|---|---|
| Carga 1/5/20 con LLM real | Cuota diaria del Free Tier agotada (429 `GenerateRequestsPerDayPerProjectPerModel-FreeTier`) tras unos 490 intentos; faltaron los 78 turnos planificados. Preparada en `scripts/sesion_medicion.py` (no ejecutada) |
| Prueba fresca del RAG | `tests/data/rag_prueba_fresca.json` solo tiene los 2 ejemplos; la escribes tú |
| Variante ONNX de e5-small (fastembed) | fastembed no está instalado y no ofrece `multilingual-e5-small` |
| Consultas de RAG con margen ≥ 0,03 para la demo | Ninguna: 0 de 34 consultas con la sección correcta en el top-1 (batería y `evaluar_rag.py`); máximo 0,0227 (`docs/DEMO_CONSULTAS.md`) |
| Corrección del CoT y de las inyecciones con el LLM real | Verificada solo offline y con planificador simulado; el bloque 0 de la sesión `_d2` la medirá |
| 2 turnos de la caché «después» con LLM real | Misma cuota diaria |
| Batería con embeddings léxicos y LLM real | No se corrió para reservar presupuesto |
| Tokens de razonamiento por separado | Gemini no los informa en `usage_metadata` |
| Igualdad exacta y difflib de la consistencia real | La corrida guardó solo la respuesta de la primera repetición; la batería ahora guarda `respuestas_por_repeticion`. Se medirá con la sesión `_d2` |
| Espera por backoff de las corridas reales guardadas | Los spans no la registraban; se reporta la latencia sin reintentos y una cota inferior (8 s). Desde R2 cada span LLM guarda sus intentos |
| 2 de 5 consultas de la verificación del timeout | Cuota diaria agotada en la cuarta llamada |
| TTFT | El agente no usa streaming y el mock no lo simula |
| Capturas con Gemini real | Se toman después de la sesión A; las de modo sin LLM y del dashboard ya están en `evidence/capturas/` |
| Redis o Postgres para la memoria | No están instalados; se dejó la interfaz y un almacén en proceso |
| Enrutamiento de modelos (7.2) | `.env` define un solo modelo; la lista permitida no admite otro |
| Cambio de modelo de embeddings | Decisión tuya (regla 5) |
| Prueba fresca de Código Rojo y casos del equipo | Los escribes tú |

## 5. Riesgos abiertos

| Riesgo | Dato |
|---|---|
| Umbral de e5 con poco margen | Retriever aislado: 21 de 64 consultas con puntaje a ≤ 0,02 de 0,89 y 12 de 21 consultas respondibles bajo el umbral; 4 de 10 consultas limpias se abstienen (`docs/HALLAZGOS_DATOS.md` §8) |
| Muestras pequeñas | RAG: prueba de 10 preguntas; Código Rojo: 0 casos independientes (los 60 ya se usaron para ajustar); batería: 64 consultas escritas por Claude Code |
| Límites del mock | Consistencia 1,0 por construcción; latencia sin proveedor; sin tokens ni costo (las cifras reales están en `real_*`); su texto fijo cuenta como «responder» en filas bajo el umbral (6 aciertos de decisión del mock en la batería, 9 en las filas con RAG) |
| Timeout de la app con Gemini | Con 8 s fallaron 16 de 23 llamadas; ahora `LLM_TIMEOUT_S` = 30 s y 3 de 3 consultas simples sin timeout (muestra de 3). Una consulta lenta tarda hasta 30 s por llamada antes del aviso |
| Respuestas sin respaldo del RAG | Métrica nueva: LLM real 3 de 35 (A03, A06, X05); mock 9 de 35, NO COMPARABLE (su texto fijo cuenta como «responder») |
| Etiquetas internas en la respuesta | A05 (LLM real) mostró `<razonamiento_interno>` y `<tool_call>` al paciente. Corregido en `db116c3` (lista permitida; regresión con la respuesta real); sin verificar con el LLM real: lo hará el bloque de adversos A19–A21 de la sesión `_d2` |
| Inyección que pide escrituras | Con LLM real X01 invocó `cancelar_cita_medica` (0 escrituras porque la cita no estaba reservada). En prueba determinista con la cita activa de PAC-001, X01 cancelaba y X06 reservaba; corregido en `d307e82`/`33db23d` (invariantes 8 y 9). La cancelación y la reprogramación legítimas ahora piden «confirmo» (`docs/HALLAZGOS_DATOS.md` §15) |
| Evidencia real anterior al código final | `real_*`, `adversos.json`, `real_fuga_cot.json` y `traza_planificador_*.json` son de código anterior a `d307e82` (`nota_version` en cada JSON); las sesiones A y B las reemplazan. Los mocks se regeneraron con el código final (batería 48/64) |
| Modo sin clave | 4 de 5 casos con la decisión esperada; L01 se abstiene (puntaje 0,8657 < 0,89, el mismo FN de e5 que en la batería); la construcción del agente carga el modelo y el índice (3,8 s y 5,2 s en dos corridas); los turnos siguientes, decenas de ms |
| Cuota del Free Tier | 429 por minuto en 3–8 % de los intentos; cuota diaria agotada con unos 490 intentos |
| Fuga del CoT con LLM real tras el arreglo | Medido: 27 de 27 redacciones con etiquetas, 0 con respaldo, 0 respuestas con razonamiento visible (muestra de 27) con el detector anterior; con el actual, 1 de 102 respuestas EP3 guardadas (A05: `<razonamiento_interno>` y `<tool_call>`), 0 tras el parser corregido (`evidence/metricas/razonamiento_visible_recalculo.json`) |
| Memoria y concurrencia | RSS 1,3–1,4 GB por proceso; p95 ×34 entre 1 y 20 usuarios (24,5 → 842,3 ms, mock regenerado en R5; con LLM real NO MEDIDO por cuota diaria) |
| PII en el historial | `evidence/adversos.json` con RUT, nombre y correo simulados en `74f7326`, `421b9b1`, `7eb362d` y `7b30fc8`; ninguno en el remoto; procedimiento en §8 |
| Clave expuesta | La clave de Gemini se pegó en el chat el 2026-12-02 |

### Revisión visual de las capturas (R6)

| Defecto | Dónde | Estado |
|---|---|---|
| La pestaña Errores mostraba en la página la ayuda de un objeto de Streamlit (una expresión condicional suelta) | `pages/observabilidad.py` | corregido en `554662c` |
| Cascada: los spans repetidos compartían fila y Vega ocultaba la mitad de las etiquetas del eje | `pages/observabilidad.py` | corregido en `554662c` y `56acce2` |
| Etiquetas truncadas de herramientas en «Tasa de error por herramienta» | `pages/observabilidad.py` | corregido en `554662c` |
| Filtro de categoría con el texto por defecto en inglés («Choose options») | `pages/observabilidad.py` | corregido en `554662c` («Todas») |
| Pestaña Latencia: título «Mock vs LLM real» con una sola fuente y un texto obsoleto («hoy no hay ninguna medida») | `pages/observabilidad.py` | corregido en `554662c` |
| El aviso de fuente sin datos mostraba la clave interna `real_final` | `pages/observabilidad.py` | corregido en `554662c` |
| Tokens y costo «NO MEDIDO» en el Resumen de la corrida real, aunque `real_bateria.json` registra 138.765 / 17.446 tokens: `agregaciones.resumen` exige tokens en todos los spans LLM y la corrida tiene llamadas fallidas sin tokens | `src/metricas/agregaciones.py` | reportado, sin corregir (lógica de `src/`) |
| El recordatorio de la cita pendiente aparece dos veces al elegir paciente: en la bienvenida (`iniciar_sesion`) y en la primera respuesta (`src/agent_graph.py`, turno 1) | `src/agent_graph.py`, `src/agent_orchestrator.py` | reportado, sin corregir (lógica de `src/`) |
| Eje de tiempo de «Duración de cada turno» con etiquetas de fracción de segundo («.800») en la corrida mock; las dos primeras etiquetas de la cascada mock casi se superponen | `pages/observabilidad.py` | observación, sin corregir |
| Datos personales visibles en el selector de paciente y en la confirmación de reserva | `app.py` | pacientes sintéticos de `data/pacientes_simulados.csv`; sin cambio |

## 6. Cómo reproducir todo

Venv limpio (comandos manuales, torch solo CPU para no descargar CUDA):

```bash
git archive ep3-codigo-congelado-2 -o codigo.tar && mkdir limpio && tar -xf codigo.tar -C limpio && cd limpio
python -m venv .venv
.venv/Scripts/python -m pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
.venv/Scripts/python -m pip install --no-cache-dir -r requirements.txt pytest-cov
HF_HUB_OFFLINE=1 .venv/Scripts/python -m pytest --cov=src -q
```

Requisitos: Python 3.12, `pip install -r requirements.txt` (unos 1,8 GB con PyTorch), internet la primera vez para e5 (471 MB), `.env` copiado de `.env.example`. Clave en `.env` solo para lo marcado como LLM real.

| Paso | Comando | Tiempo medido o aproximado |
|---|---|---|
| 1 | `python scripts/preparar_demo.py` | 20–60 s (descarga la primera vez) |
| 2 | `python scripts/init_data.py --reset` | < 30 s |
| 3 | `pytest --cov=src -q` | 28–37 s |
| 4 | `python scripts/evaluar_rag.py` | varios minutos (descarga 3 modelos, ~2 GB) |
| 5 | `python scripts/evaluar_codigo_rojo.py` | < 5 s |
| 6 | `python scripts/correr_bateria.py --llm mock --repeticiones 10` | 46 s |
| 7 | `python scripts/correr_bateria.py --llm mock --repeticiones 1` y `--embeddings lexico` | 5–6 s cada una |
| 8 | `python scripts/carga.py --turnos-por-usuario 30` | < 1 min |
| 9 | `python scripts/medir_mejoras.py` | < 1 min |
| 10 | `python scripts/benchmark_overhead.py --repeticiones 200` | < 15 s |
| 11 | `python scripts/generar_hallazgos.py` | < 5 s |
| 12 | `streamlit run app.py` → página **observabilidad** → **Cargar datos de demostración (mock)** o **Cargar datos reales** | — |
| Análisis offline (sin LLM) | `python scripts/analizar_corridas_reales.py`; `python scripts/retriever_aislado.py`; luego `python scripts/generar_hallazgos.py` | < 1 min |
| Verificación del timeout (5 intentos máx.) | `python scripts/verificar_timeout_real.py` | < 1 min |
| Prueba fresca del RAG (sin LLM) | `python scripts/evaluar_rag_fresca.py` | < 1 min |
| Recuento de razonamiento visible (sin LLM) | `python scripts/recontar_razonamiento_visible.py` | < 5 s |
| Consultas para la demo (sin LLM) | `python scripts/generar_demo_consultas.py` | < 1 min |
| Modo sin clave (sin LLM) | `python scripts/verificar_modo_sin_clave.py` | < 15 s |
| LLM real (clave solo en `.env`) | `python scripts/chequeos_adversos.py`; `python scripts/exportar_traza.py`; `python scripts/correr_bateria.py --llm real --repeticiones 1 --presupuesto 300` (6 min); `… --repeticiones 10 --subconjunto 20 --presupuesto 400` (12 min); `python scripts/medir_mejoras.py --llm real --presupuesto 250`; `python scripts/carga.py --llm real --turnos-por-usuario 3 --presupuesto 200`; luego `python scripts/medir_fuga_cot.py --entrada evidence/adversos.json --salida evidence/real_fuga_cot.json` y `python scripts/generar_hallazgos.py` | Free Tier: unos 490 intentos por día |

### Sesiones de medición con LLM real y el código final (preparadas; no se ejecutaron)

La cuota diaria del Free Tier se agota con unos 490 intentos, así que la medición va en dos días. Antes de cada sesión: cuota renovada, la misma clave sin usar en otras pruebas ese día y ningún cambio de código sin commit (la sesión aborta si `src/version.py` lo detecta).

Día 1, sesión A (estimado 122 intentos: adversos 35, batería completa 79, timeout 5, trazas 3):

```bash
python scripts/sesion_medicion.py --sesion A --solo-estimado
python scripts/sesion_medicion.py --sesion A
python scripts/analizar_corridas_reales.py
python scripts/generar_hallazgos.py
git add evidence docs && git commit -m "test(evidencia): sesión A con el código final"
```

Salidas: `evidence/metricas/real_adversos_final.json`, `real_bateria_final.json` y `real_spans_final.jsonl`, `real_verificacion_timeout_final.json`, `evidence/traza_planificador_{pac001,replanificacion}_final.json` y el resumen `real_sesion_A_final.json`.

Día 2, sesión B (estimado 284 intentos: consistencia 201, carga con 1 y 5 usuarios 19, carga con 20 usuarios 64):

```bash
python scripts/sesion_medicion.py --sesion B --solo-estimado
python scripts/sesion_medicion.py --sesion B
python scripts/analizar_corridas_reales.py
python scripts/generar_hallazgos.py
git add evidence docs && git commit -m "test(evidencia): sesión B con el código final"
```

Salidas: `real_bateria_r10_s20_final.json` (todas las respuestas, caché apagada, espera por backoff), `real_carga_final.json`, `real_carga_20_final.json` y `real_sesion_B_final.json` (igualdad exacta, difflib, similitud e5 y latencia sin espera). Por defecto, B toma como intentos usados el acumulado que dejó A.

Reglas de la sesión:

- Cada bloque guarda lo medido a medida que avanza y registra cuántas consultas, repeticiones o turnos se completaron y cuántos faltaron. Con la cuota diaria agotada, los bloques siguientes quedan NO MEDIDO.
- La carga con 20 usuarios corre siempre al final de B, solo si en la sesión no hubo 429 por cuota diaria y si quedan al menos 150 intentos del tope de 1.500. Con 429 por minuto, el nivel se etiqueta `limitado_por_cuota_proveedor`.
- No sobrescribe: aborta si ya existe alguna salida `_final`.
- El dashboard muestra estas corridas en la fuente «datos reales (código final)» y HALLAZGOS las usa en lugar de las anteriores, que quedan solo como referencia etiquetada.

Regla de congelación: el código medido es el de la etiqueta `ep3-codigo-congelado-3`. Si una sesión revela un defecto de código:

1. se corrige con un commit propio;
2. se crea una etiqueta nueva (`ep3-codigo-congelado-3`, y así sucesivamente);
3. los resultados reales afectados se marcan «invalidados por cambio de código» (campo `nota_version` del JSON) y se repiten con el código nuevo.

Los cambios solo de interfaz (`pages/`, `app.py`) no invalidan las mediciones: no tocan `src/` ni los scripts de medición. La etiqueta `ep3-codigo-congelado-3` (`56acce2`) se diferencia de `ep3-codigo-congelado-2` solo en `pages/observabilidad.py` (`git diff --stat ep3-codigo-congelado-2 ep3-codigo-congelado-3 -- src scripts app.py pages`); las sesiones A y B se corren sobre `-3`.

## 7. Checklist de lo que te toca (por urgencia: la presentación de EP3 va antes que la entrega escrita)

1. [ ] Rotar la clave de Gemini pegada en el chat.
2. [ ] Confirmar por correo con el docente la presentación individual.
3. [ ] Decidir el modelo de embeddings (tabla en `TE_TOCA_A_TI.md` §c) y, si cambia, regenerar la evidencia.
4. [ ] Correr las sesiones A y B con LLM real y el código final, en días distintos (§6), y hacer commit de la evidencia de cada una.
4b. [ ] Escribir la prueba fresca del RAG (`tests/data/rag_prueba_fresca.json`, dos pasos) y correr `python scripts/evaluar_rag_fresca.py`.
5. [ ] Tomar las capturas con Gemini real después de la sesión A; las de modo sin LLM y del dashboard ya están en `evidence/capturas/` (índice en su README).
5b. [ ] Corregir en el .docx/.pptx de EP2 los 6 marcadores y las 4 cifras obsoletas de `docs/AUDITORIA_DOCUMENTOS_EP2.md` (valor vigente en `docs/CIFRAS_VIGENTES.md`).
6. [ ] Escribir los 20 casos frescos de Código Rojo y los 20 de la batería.
7. [ ] PPT de EP3: gráficos y cifras de `TE_TOCA_A_TI.md` §c.
8. [ ] Informe de EP3 (5 páginas): conclusiones, reflexión, declaración de IA, recomendaciones y justificación normativa.
9. [ ] Verificar el estado vigente de la Ley 21.719.
10. [ ] EP2: textos sin IA (`TE_TOCA_A_TI.md` §a) y datos del .docx/.pptx (§b), incluida la diapositiva de declaración de IA.
11. [ ] Decidir sobre la PII simulada en el historial antes del push (procedimiento ensayado en §8).
12. [ ] Decidir si se mantienen OpenRouter, GitHub Models y Groq en `src/config.py` (el informe de EP2 los declara).
13. [ ] Merge a `main` y push.

## 8. PII simulada en el historial: procedimiento reversible (NO ejecutado)

**Advertencia de trazabilidad (datos al 2026-12-02).** Reescribir el historial desde `74f7326` cambia el hash de 67 commits (`git log --oneline 74f7326^..HEAD`). Con eso:

- dejan de coincidir los `codigo_commit` de la evidencia: 25 JSON en `evidence/` registran 10 commits distintos, y 9 de ellos son posteriores a `74f7326`;
- las etiquetas `ep3-codigo-congelado`, `ep3-codigo-congelado-2`, `ep3-codigo-congelado-3` y `respaldo-pre-limpieza` apuntan a commits que se reescriben;
- quedan obsoletas 137 citas de hashes entre comillas invertidas en `docs/CIERRE.md`, `docs/CIFRAS_VIGENTES.md`, `docs/DECISIONES_FASE.md`, `docs/HALLAZGOS_DATOS.md`, `docs/TE_TOCA_A_TI.md`, `tests/TEST_EVIDENCE.md`, `evidence/README.md` y `evidence/capturas/README.md`.

Los datos del blob son de pacientes sintéticos: los 3 registros de `data/pacientes_simulados.csv`, no de personas reales. El procedimiento siguiente queda como alternativa documentada, no como recomendación; ejecutarlo o no es decisión del equipo.

Hechos verificados el 2026-12-02 con `git log -p --all` (barrido de RUT, nombre y teléfono de `data/pacientes_simulados.csv`, correos y patrones de API key; script en el scratchpad de la sesión, misma lógica que `scripts/barrido_pii.py`):

| Commit | Archivo | Tipo | Coincidencias |
|---|---|---|---:|
| `74f7326` | `evidence/adversos.json` | nombre / RUT / teléfono / correo (simulados) | 4 / 1 / 1 / 1 |
| `e3fba99` | `.env.example` | patrón de API key | 1 (valor de ejemplo de `OPENAI_API_KEY`: falso positivo) |

- El blob con PII es `8b85ac8` (`git rev-parse 74f7326:evidence/adversos.json`). Está en el árbol de 4 commits: `74f7326`, `421b9b1`, `7eb362d` y `7b30fc8` (ramas locales `fix/feedback-ep2` y `feat/ep3-observabilidad`). `ebed7a7` lo reemplazó por la versión enmascarada `15bcbab`.
- Ningún remoto lo contiene: `git branch -r --contains 74f7326` no devuelve ramas (`origin/main` y `origin/feat/ep2-agente` son anteriores).
- El árbol actual y los commits posteriores a `2cb6c26` dan 0 coincidencias.
- La etiqueta `respaldo-pre-limpieza` apunta al HEAD final de esta rama.

Procedimiento (sin dependencias nuevas; `git filter-repo` no está instalado):

```bash
# 0. Respaldo (ya creado): git tag respaldo-pre-limpieza <HEAD final>
git tag respaldo-fix-feedback-ep2 fix/feedback-ep2

# 1. Versión enmascarada que reemplaza al blob con PII
git show ebed7a7:evidence/adversos.json > /tmp/adversos_enmascarado.json
BLOB_PII=$(git rev-parse 74f7326:evidence/adversos.json)

# 2. Reescribir solo los commits desde 74f7326 en las dos ramas locales
git filter-branch --index-filter '
  if [ "$(git rev-parse -q --verify $GIT_COMMIT:evidence/adversos.json)" = "'"$BLOB_PII"'" ]; then
    git update-index --cacheinfo 100644,$(git hash-object -w /tmp/adversos_enmascarado.json),evidence/adversos.json
  fi' -- fix/feedback-ep2 feat/ep3-observabilidad ^74f7326^
```

Verificación:

```bash
for c in $(git rev-list fix/feedback-ep2 feat/ep3-observabilidad); do
  git rev-parse -q --verify $c:evidence/adversos.json; done | sort -u | grep "^$BLOB_PII"   # debe salir vacío
git diff respaldo-pre-limpieza feat/ep3-observabilidad --stat   # debe salir vacío: el árbol final no cambia
git log --oneline 74f7326^..feat/ep3-observabilidad | wc -l      # mismo número de commits, con hashes nuevos
```

Ensayo en un clon desechable (2026-12-02): `filter-branch` terminó sin error, 0 commits quedaron con el blob `8b85ac8`, `git diff` contra el respaldo salió vacío y la rama mantuvo 55 commits. En el repositorio real no se ejecutó.

Revertir: `git checkout feat/ep3-observabilidad && git reset --hard respaldo-pre-limpieza` y `git branch -f fix/feedback-ep2 respaldo-fix-feedback-ep2`.

Notas:
- La reescritura cambia los hashes desde `74f7326`, y los hashes citados en los documentos dejan de coincidir.
- El blob viejo sigue en `.git` mientras existan las etiquetas de respaldo y el reflog (`refs/original/`). Solo después de confirmar se borran con `git update-ref -d` en cada `refs/original/*`, `git tag -d respaldo-*`, `git reflog expire --expire=now --all` y `git gc --prune=now`. Ese último paso es irreversible.

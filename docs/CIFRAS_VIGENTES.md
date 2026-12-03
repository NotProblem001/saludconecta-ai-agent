# Cifras vigentes

Generado por `python scripts/generar_cifras_vigentes.py` desde `evidence/`. Versión: «código anterior» = corrida anterior a las invariantes 8 y 9 (`d307e82`); «final» = código final.

| Clave | Cifra | Valor | Archivo fuente | `codigo_commit` | Tipo | Versión |
|---|---|---|---|---|---|---|
| `pruebas` | Pruebas aprobadas / omitidas | 327 / 1 | `evidence/pytest_cov.txt` | `a8777da` | pruebas | — |
| `cobertura` | Cobertura de src/ | 92 % | `evidence/pytest_cov.txt` | `a8777da` | pruebas | — |
| `umbral_e5` | Umbral RAG e5-small | 0,89 | `src/config.py` | — | configuración | final |
| `umbral_lexico` | Umbral RAG léxico | 0,75 | `src/config.py` | — | configuración | final |
| `real_decision` | Exactitud de decisión (LLM real) | 43/64 (67,2 %) | `evidence/metricas/real_bateria.json` | `0b30785` | real | código anterior |
| `real_herramienta` | Herramienta correcta (LLM real) | 39/42 (92,9 %) | `evidence/metricas/real_bateria.json` | `0b30785` | real | código anterior |
| `real_seccion` | Sección RAG correcta (LLM real) | 16/21 (76,2 %) | `evidence/metricas/real_bateria.json` | `0b30785` | real | código anterior |
| `real_codigo_rojo` | Código Rojo VP / FN / FP (LLM real) | 7 / 0 / 0 | `evidence/metricas/real_bateria.json` | `0b30785` | real | código anterior |
| `real_turno` | Turno p50 / p95 / p99 (LLM real) | 1.633,1 ms / 24.268,4 ms / 45.518,0 ms | `evidence/metricas/real_bateria.json` | `0b30785` | real | código anterior |
| `real_tokens` | Tokens entrada / salida (LLM real) | 138.765 / 17.446 | `evidence/metricas/real_bateria.json` | `0b30785` | real | código anterior |
| `real_consistencia` | Planes / herramientas / similitud idénticos (LLM real, N=10) | 0,91 / 0,98 / 0,998 | `evidence/metricas/real_bateria_r10_s20.json` | `b909fa5` | real | código anterior |
| `real_decision_sin_infra` | Exactitud sin turnos degradados por infraestructura (LLM real) | 42/63 (66,7 %) | `evidence/metricas/real_analisis_offline.json` | `0b8d61e` | offline sobre real | análisis final sobre corrida de código anterior |
| `real_sin_respaldo` | Respuestas sin respaldo (LLM real) | 3 de 35 | `evidence/metricas/real_analisis_offline.json` | `0b8d61e` | offline sobre real | análisis final sobre corrida de código anterior |
| `mock_sin_respaldo` | Respuestas sin respaldo (mock, NO COMPARABLE) | 9 de 35 | `evidence/metricas/real_analisis_offline.json` | `0b8d61e` | offline sobre mock | final |
| `rag_retriever` | RAG: retriever correcto (real y mock) | 16/35 | `evidence/metricas/real_analisis_offline.json` | `0b8d61e` | offline | final |
| `rag_decision_real` | RAG: decisión del agente correcta (LLM real) | 19/35 | `evidence/metricas/real_analisis_offline.json` | `0b8d61e` | offline sobre real | análisis final sobre corrida de código anterior |
| `rag_decision_mock` | RAG: decisión del agente correcta (mock) | 25/35 | `evidence/metricas/real_analisis_offline.json` | `0b8d61e` | offline sobre mock | final |
| `mock_decision` | Exactitud de decisión (mock, e5) | 48/64 (75,0 %) | `evidence/metricas/mock_bateria.json` | `0b8d61e` | mock | final |
| `mock_lexico_decision` | Exactitud de decisión (mock, léxico) | 53/64 (82,8 %) | `evidence/metricas/mock_bateria_lexico.json` | `0b8d61e` | mock | final |
| `mock_herramienta` | Herramienta correcta (mock) | 37/42 (88,1 %) | `evidence/metricas/mock_bateria.json` | `0b8d61e` | mock | final |
| `mock_seccion` | Sección RAG correcta (mock) | 17/21 (81,0 %) | `evidence/metricas/mock_bateria.json` | `0b8d61e` | mock | final |
| `aislado_e5` | Retriever aislado e5: exactitud, FP, FN (umbral 0.89) | 58,6 %, 0, 12 | `evidence/metricas/retriever_aislado.json` | `0b8d61e` | offline | final |
| `aislado_léxico` | Retriever aislado léxico: exactitud, FP, FN (umbral 0.75) | 72,4 %, 0, 8 | `evidence/metricas/retriever_aislado.json` | `0b8d61e` | offline | final |
| `aislado_MiniLM` | Retriever aislado MiniLM: exactitud, FP, FN (umbral 0.51) | 58,6 %, 6, 6 | `evidence/metricas/retriever_aislado.json` | `0b8d61e` | offline | final |
| `razonamiento_visible` | Razonamiento visible en respuestas EP3: detector anterior → actual | 0 → 1 de 102 | `evidence/metricas/razonamiento_visible_recalculo.json` | `0b8d61e` | offline sobre real | análisis final sobre corrida de código anterior |
| `mock_carga` | Carga mock p95 con 1 / 5 / 20 usuarios | 24,5 ms / 151,5 ms / 842,3 ms | `evidence/metricas/mock_carga.json` | `0b8d61e` | mock | final |
| `real_cache` | Caché semántica (LLM real): llamadas antes → después, aciertos | 89 → 50, 83,7 % | `evidence/mejoras/real_cache_semantica.json` | `1238244` | real | código anterior |
| `sin_clave` | Modo sin clave: decisión correcta, intentos HTTP | 4/5, 0 | `evidence/metricas/sin_clave_verificacion.json` | `0b8d61e` | offline | final |

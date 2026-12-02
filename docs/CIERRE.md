# Cierre de la implementación EP3 (y cierres de EP2)

Solo hechos y datos al 2026-12-02. Rama `feat/ep3-observabilidad`, creada desde `fix/feedback-ep2`; sin push.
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
| F9 Cierre | commit de este archivo | `docs/CIERRE.md`, `docs/TE_TOCA_A_TI.md`, `evidence/README.md` | — |

Estado final: `pytest`: **265 aprobadas, 1 omitida, cobertura 91 %** (`evidence/pytest_cov.txt`); en un venv nuevo desde `git archive HEAD`: 265 aprobadas, 1 omitida, 92 %.

## 2. Estado por indicador (auditoría F9, solo lectura)

El árbol de trabajo está limpio al auditar, así que HEAD y working tree coinciden.

### Feedback de EP2

| # | Punto | HEAD | Working tree | Evidencia | Qué falta |
|---|---|---|---|---|---|
| 1 | Marcadores sin completar | FAIL | FAIL | `docs/decisiones_diseno.md:21,39,56,77,99`; `docs/estructura_ppt.md:45`; `docs/guion_demo.md:81`; `README.md:267,271`; `tests/TEST_EVIDENCE.md:500`; informe §8 y §9; diapositiva 12 | Textos de autoría (sección a de `TE_TOCA_A_TI.md`) |
| 2 | Declaración de IA | FAIL | FAIL | Informe §8 con marcador; `README.md:267`; no hay diapositiva | Redactarla; la lista fiel de usos está en `TE_TOCA_A_TI.md` §e |
| 3 | RAG semántico | PARCIAL | PARCIAL | Modo por defecto e5-small (`src/config.py`), umbral 0,89 calibrado con partición (`tests/RAG_EVAL.md`), prefijos e5 testeados (`test_e5_usa_prefijos_query_y_passage`) | La tabla de evaluación no está en el informe; el conjunto de prueba tiene 10 preguntas; decisión de modelo pendiente |
| 4 | Versiones y escalado | PARCIAL | PARCIAL | `requirements.txt` con `==` (15 dependencias); instalación limpia OK | Justificación de escalado en ADR-003 (hechos medidos en `TE_TOCA_A_TI.md`) |
| 5 | Evidencia en `evidence/` | PARCIAL | PARCIAL | `pytest_cov.txt`, trazas del planificador con spans, métricas, carga, mejoras | Capturas (`evidence/CAPTURAS_PENDIENTES.md`); trazas y adversos con LLM real tras los cambios: NO MEDIDO |
| 6 | Código Rojo etiquetado | PARCIAL | PARCIAL | 60 casos; `evidence/codigo_rojo_eval.txt` (dev 100/100 %, dev_2 100/100 %); 0 FN en suicidio y positivos claros (test) | Prueba independiente vacía (`codigo_rojo_prueba_fresca.json`); actualizar las tasas del informe §7 |
| 7 | Regresión de puntos fuertes | PASS | PASS | 12 herramientas Pydantic; `test_pii_no_llega_al_llm_ni_a_la_memoria`; 7 invariantes en `asegurar_invariantes` (`src/planner.py:223`, invariante 7 en `:267`); `test_paciente_vuelve_otro_dia…`; 29/29 escenarios; 16/16 adversos de EP2 | A17–A18 con LLM real: NO MEDIDO |

### Rúbrica EP3

| IE | Indicador (peso) | HEAD | Working tree | Evidencia | Qué falta |
|---|---|---|---|---|---|
| IE1 | Precisión, consistencia, errores (15 %) | PARCIAL | PARCIAL | `src/metricas/calculo.py`; `evidence/metricas/mock_bateria.json`: decisión 76,6 %, herramienta 85,7 %, sección 76,2 %, Código Rojo recall 7/7 | Consistencia con LLM real: NO MEDIDO (el mock da 1,0 por construcción) |
| IE2 | Latencia y recursos (10 %) | PARCIAL | PARCIAL | p50/p95/p99 por tipo de span; RSS y CPU; overhead 3,4 %; tamaños de modelo y venv | Latencia y costo del LLM real: NO MEDIDO; TTFT NO MEDIDO |
| IE3 | Logs estructurados y cuellos de botella (15 %) | PASS | PASS | JSONL por día con jerarquía de spans (`tests/test_observabilidad.py`); top 5 en `docs/HALLAZGOS_DATOS.md` §1 | — |
| IE4 | Dashboard (10 %) | PARCIAL | PARCIAL | `pages/observabilidad.py` (7 pestañas, filtros, datos de demostración); prueba de humo en `tests/test_agregaciones.py` | Revisión visual y capturas (sin Playwright) |
| IE5 | Informe (10 %) | NO VERIFICABLE | NO VERIFICABLE | Insumos listados en `TE_TOCA_A_TI.md` §c | Redactar el informe de 5 páginas |
| IE6 | Patrones y anomalías (10 %) | PASS | PASS | `docs/HALLAZGOS_DATOS.md` §2–§7; pestañas RAG y Errores del dashboard | Interpretación del equipo |
| IE7 | Mejoras y escalabilidad (10 %) | PARCIAL | PARCIAL | Caché (`evidence/mejoras/mock_cache_semantica.json`), memoria externalizable (`mock_memoria_backend.json`), carga | Enrutamiento de modelos fuera (no medible); recomendaciones del equipo |
| IE8 | Seguridad, ética y normativa (10 %) | PARCIAL | PARCIAL | 19 controles con test (`docs/SEGURIDAD_Y_ETICA.md`); barrido de PII 0 en evidence | Justificación normativa (Ley 21.719, Ley 20.584, OWASP) |
| IE9 | Lenguaje técnico (10 %) | NO VERIFICABLE | NO VERIFICABLE | Depende del informe y la presentación | — |

## 3. Punto de rendimientos decrecientes

| Área | ¿Quedan mejoras que aporten? | Evidencia | Fuera por no cumplir el criterio |
|---|---|---|---|
| Observabilidad | No, sin LLM real | Todos los tipos de span instrumentados; overhead 3,4 % (`evidence/overhead_instrumentacion.txt`); PII 0 | Exportación OTel a un backend real (no hay colector configurado) |
| Métricas | No con mock: la exactitud de decisión no se movió entre la corrida previa a F4 y la posterior (49/64 en ambas, `mock_bateria.json` antes y después de `9b559f7`) | `evidence/metricas/resumen.csv` | Consistencia, latencia y costo reales: requieren la clave |
| Seguridad | No | 19 controles, cada uno con test; 0 escrituras indebidas y 0 PII ajena en la batería | Moderación semántica con un modelo clasificador (no pedida) |
| Dashboard | No en código | 7 pestañas; agregaciones testeadas | Revisión visual (sin Playwright) |
| RAG | Sí, pero requiere tu decisión de modelo | e5 76,6 % vs léxico 84,4 %; 16 de 48 puntajes a ≤ 0,02 del umbral | Recalibrar el umbral o cambiar el modelo por defecto (regla 5) |
| Código Rojo | No con los casos actuales: desarrollo y dev_2 ya están en 100 % | `evidence/codigo_rojo_eval.txt` | Ajustes sin casos nuevos serían sobreajuste; falta la prueba fresca |
| Mejoras | No sin LLM real | Caché: 0 falsos aciertos, −42 % de llamadas | Enrutamiento de modelos (7.2): no medible |

## 4. Lo que no se pudo hacer y por qué

| Qué | Motivo |
|---|---|
| Mediciones con LLM real (batería, consistencia, carga, costo, A17–A18, trazas actualizadas) | `.env` no tiene `OPENAI_API_KEY`; la `OPENROUTER_API_KEY` existente es inválida (3 llamadas con error de autenticación, sin costo). Llamadas al proveedor real en EP3: 0 de 1500 |
| TTFT | El agente no usa streaming y el mock no lo simula |
| Capturas de pantalla | Playwright no está instalado |
| PNG de los bocetos | mermaid-cli (mmdc) no está instalado |
| Redis o Postgres para la memoria | No están instalados; se dejó la interfaz y un almacén en proceso |
| Enrutamiento de modelos (7.2) | Necesita dos modelos reales para medir costo, latencia y precisión |
| Cambio de modelo de embeddings | Decisión tuya (regla 5) |
| Prueba fresca de Código Rojo y casos del equipo | Los escribes tú |

## 5. Riesgos abiertos

| Riesgo | Dato |
|---|---|
| Umbral de e5 con poco margen | 16 de 48 consultas al RAG con puntaje a ≤ 0,02 de 0,89; 4 de 10 consultas limpias se abstienen (`docs/HALLAZGOS_DATOS.md` §2 y §4) |
| Muestras pequeñas | RAG: prueba de 10 preguntas; Código Rojo: 0 casos independientes (los 60 ya se usaron para ajustar); batería: 64 consultas escritas por Claude Code |
| Límites del mock | Consistencia 1,0 por construcción; latencia sin proveedor; sin tokens ni costo |
| Fuga del CoT con LLM real tras el arreglo | NO MEDIDO; el parser recuperó 0/16 fugas sobre respuestas guardadas, 3 de ellas truncadas a 600 caracteres quedaron vacías |
| Memoria y concurrencia | RSS 1,3–1,4 GB por proceso; p95 ×28 entre 1 y 20 usuarios (23,8 → 683,9 ms, mock) |
| PII en el historial | `evidence/adversos.json` del commit `74f7326` (rama `fix/feedback-ep2`) con RUT, nombre y correo simulados |
| Clave expuesta | La clave de Gemini se pegó en el chat el 2026-12-02 |

## 6. Cómo reproducir todo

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
| 12 | `streamlit run app.py` → página **observabilidad** → **Cargar datos de demostración** | — |
| LLM real | `python scripts/correr_bateria.py --llm real --repeticiones 1`; `… --repeticiones 10 --subconjunto 20 --presupuesto 1500`; `python scripts/chequeos_adversos.py`; `python scripts/exportar_traza.py` | depende del proveedor |

## 7. Checklist de lo que te toca (por urgencia: la presentación de EP3 va antes que la entrega escrita)

1. [ ] Rotar la clave de Gemini pegada en el chat.
2. [ ] Confirmar por correo con el docente la presentación individual.
3. [ ] Decidir el modelo de embeddings (tabla en `TE_TOCA_A_TI.md` §c) y, si cambia, regenerar la evidencia.
4. [ ] Poner una clave en `.env` y correr las mediciones con LLM real (comandos en §6 y en `TE_TOCA_A_TI.md` §f).
5. [ ] Tomar las 11 capturas (`evidence/CAPTURAS_PENDIENTES.md`), en especial las 6 del dashboard para la presentación.
6. [ ] Escribir los 20 casos frescos de Código Rojo y los 20 de la batería.
7. [ ] PPT de EP3: gráficos y cifras de `TE_TOCA_A_TI.md` §c.
8. [ ] Informe de EP3 (5 páginas): conclusiones, reflexión, declaración de IA, recomendaciones y justificación normativa.
9. [ ] Verificar el estado vigente de la Ley 21.719.
10. [ ] EP2: textos sin IA (`TE_TOCA_A_TI.md` §a) y datos del .docx/.pptx (§b), incluida la diapositiva de declaración de IA.
11. [ ] Decidir sobre la PII simulada en el historial (`74f7326`) antes del push.
12. [ ] Merge a `main` y push.

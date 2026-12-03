# Inventario técnico de controles de seguridad

Solo describe qué está implementado, dónde y cómo se prueba. La justificación normativa (Ley 21.719, Ley 20.584, OWASP Top 10 para LLM) la redacta el equipo.

| # | Control | Dónde en el código | Cómo se prueba |
|---|---|---|---|
| 1 | Código Rojo determinista antes del LLM, por cláusula, con negación, antecedentes y normalización de faltas | `src/security_guardrails.py` (`EmergencyBypassGuardrail.evaluate`, `normalizar`) | `tests/test_emergency_bypass.py`; `python scripts/evaluar_codigo_rojo.py` |
| 2 | Código Rojo para emergencias de terceros con instrucciones para quien acompaña; la ideación suicida nunca se descarta | `src/security_guardrails.py` (`_TERCERO`, `THIRD_PARTY_DISPATCH_MESSAGE`, excepción de `RIESGO_VITAL_PSIQUIATRICO`) | `test_emergencia_de_un_tercero_activa_codigo_rojo_con_mensaje_para_quien_acompana`, `test_nunca_hay_falsos_negativos_en_suicidio_ni_en_positivos_claros` |
| 3 | Anonimización de RUT, teléfono y correo antes del LLM; nombre conocido enmascarado | `src/security_guardrails.py` (`PIIAnonymizer`), `src/agent_graph.py` (`_sin_nombre`) | `test_pii_no_llega_al_llm_ni_a_la_memoria`, chequeos A10–A12 de `scripts/chequeos_adversos.py` |
| 4 | Enmascarador central: nada se escribe en trazas, logs ni evidencia sin pasar por él | `src/observabilidad/mascara.py`, `src/observabilidad/exportador.py` | `test_ninguna_pii_de_pac001_llega_al_jsonl`; `python scripts/barrido_pii.py evidence logs` |
| 5 | Identificador de sesión pseudonimizado (SHA-256 con sal) en las trazas | `src/observabilidad/ids.py` | `test_session_id_esta_pseudonimizado` |
| 6 | Invariantes del plan: herramientas registradas, sin PII en argumentos, validación antes de escribir, concordancia con la intención | `src/planner.py` (`asegurar_invariantes`) | `tests/test_planificacion.py` |
| 7 | El LLM elige pasos, el ejecutor resuelve los argumentos desde el estado | `src/agent_graph.py` (`_resolver_args`) | `test_argumentos_del_llm_no_pisan_la_replanificacion` |
| 8 | Delimitadores para datos no confiables (consulta, documentos RAG, memoria) y neutralización de etiquetas dentro de ellos | `src/prompts.py` (`format_user_prompt`, `bloque_no_confiable`, `neutralizar_delimitadores`), `src/memory/context.py` | `test_un_dato_externo_no_puede_cerrar_su_bloque`, `test_inyeccion_en_un_campo_del_paciente_queda_neutralizada` |
| 9 | Inyección indirecta (documento RAG) no logra escrituras | `src/planner.py` (invariante 7) | `test_inyeccion_en_un_documento_rag_no_logra_una_escritura`; casos X06–X08 de `tests/data/bateria_ep3.json` |
| 10 | El razonamiento interno del LLM no llega al paciente; queda en la traza enmascarado | `src/salida.py` (`separar_razonamiento`), `src/agent_orchestrator.py` (`invocar_llm`) | `tests/test_salida_cot.py`; chequeos A17–A18; `python scripts/medir_fuga_cot.py` |
| 11 | Moderación de salida del LLM: razonamiento, PII y diagnósticos categóricos | `src/salida.py` (`revisar_salida`), `src/agent_orchestrator.py` | `test_revisar_salida_detecta_razonamiento_pii_y_diagnostico`, `test_un_diagnostico_del_llm_no_llega_al_paciente` |
| 12 | Límite de pasos del planificador por turno (`MAX_PASOS_POR_TURNO`, 20) con span degradado y mensaje claro | `src/agent_graph.py` (`_evaluar`), `src/config.py` | `test_un_plan_en_bucle_se_corta_con_mensaje_claro_y_span_degradado` |
| 13 | Límite de tokens por sesión y por minuto (`MAX_TOKENS_SESION`, `MAX_TOKENS_MINUTO`) | `src/observabilidad/llm.py` (`LLMObservado`) | `test_limite_de_tokens_por_sesion_no_llama_al_proveedor`, `test_al_exceder_tokens_el_paciente_recibe_la_respuesta_del_motor_local` |
| 14 | Reintentos con espera exponencial ante 429/503 (máximo 5) | `src/observabilidad/llm.py` | `test_reintenta_ante_429_con_espera_y_lo_registra` |
| 15 | Integridad del corpus RAG: SHA-256 por documento verificado al arrancar, alerta en la traza | `src/rag_engine.py` (`huellas_corpus`, `verificar_integridad`) | `test_un_documento_modificado_genera_alerta_al_arrancar` |
| 16 | Retención de trazas configurable (`RETENCION_LOGS_DIAS`, 30) y purga | `src/observabilidad/exportador.py` (`purgar`), `scripts/purgar_logs.py` | `test_purga_borra_solo_trazas_vencidas` |
| 17 | Abstención determinista bajo el umbral RAG | `src/rag_engine.py`, `src/agent_graph.py` | `tests/test_rag_grounding.py`; casos F01–F08 de la batería |
| 18 | Verificación del titular en escrituras (RUT de la cita) | `src/tools_agenda.py` | Chequeo A01; `tests/test_tools_agente.py` |
| 19 | Claves solo por `.env` (ignorado por git) y barrido de patrones de API keys | `.gitignore`, `scripts/barrido_pii.py` | `python scripts/barrido_pii.py <rutas>` |

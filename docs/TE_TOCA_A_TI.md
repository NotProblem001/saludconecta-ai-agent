# Lo que te toca a ti

Se actualiza al cierre de cada fase. Solo ubicaciones y datos; ningún texto de autoría está escrito aquí.

## a) Textos sin IA

_(se completa en las fases siguientes)_

## b) .docx / .pptx de EP2

_(se completa en las fases siguientes)_

## c) Informe y PPT de EP3

_(se completa en las fases siguientes)_

## d) Casos frescos y capturas

_(se completa en las fases siguientes)_

## e) Para la declaración de IA: lo que Claude Code escribió o generó

### Fase 1
- Paquete `src/observabilidad/` (ids, spans, mascara, exportador, llm) y su instrumentación en `src/agent_orchestrator.py`, `src/agent_graph.py`, `src/planner.py`, `src/tools/base.py`, `src/rag_engine.py`, `src/decision_trace.py`, `src/config.py` (tabla de precios).
- `tests/test_observabilidad.py`, `scripts/benchmark_overhead.py`, `scripts/barrido_pii.py`, `evidence/overhead_instrumentacion.txt`.
- Re-enmascarado de `evidence/adversos.json`.

## f) Pendientes administrativos

- Poner una clave rotada en `.env` (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `MODEL_NAME`) si quieres mediciones con LLM real. Hoy no está: todo lo de LLM real queda "NO MEDIDO".
- El historial de `fix/feedback-ep2` (commit `74f7326`) contiene `evidence/adversos.json` con RUT, nombre y correo **simulados** sin enmascarar. Reescribir el historial es irreversible: decide tú si lo haces antes del push.

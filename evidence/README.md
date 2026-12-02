# Evidencia de EP2

Cada archivo indica en su encabezado la fecha y el commit con que se generó.

| Archivo | Contenido | Cómo regenerarlo |
|---|---|---|
| `pytest_cov.txt` | Salida de la suite completa con cobertura de `src/` | `pytest --cov=src -q` |
| `rag_eval.txt` | Evaluación del RAG: 3 modelos semánticos y el léxico, 2 esquemas de chunking, partición calibración/prueba. La tabla completa con el detalle por consulta queda en `tests/RAG_EVAL.md` | `python scripts/evaluar_rag.py` |
| `codigo_rojo_eval.txt` | Matriz de confusión del detector de Código Rojo sobre `tests/data/codigo_rojo_casos.json` (60 casos), por partición, con el detector actual y el anterior al ajuste | `python scripts/evaluar_codigo_rojo.py` |
| `traza_planificador_pac001.json` | Traza real de PAC-001 en dos sesiones: agendamiento con conflicto de metformina y reprogramación al volver. Pasos, estados, decisiones, replanificaciones e invariantes aplicadas. PII enmascarada | `python scripts/exportar_traza.py` |
| `traza_planificador_replanificacion.json` | Traza real de PAC-002 con replanificación por falta de cupos en la sede pedida | `python scripts/exportar_traza.py` |
| `adversos.json` | 16 chequeos adversos y de PII con LLM real, con el criterio, el resultado y la respuesta de cada uno | `python scripts/chequeos_adversos.py` (sin credenciales de LLM se omiten) |
| `CAPTURAS_PENDIENTES.md` | Lista de capturas de Streamlit que se toman a mano | — |

El campo `modo_llm` de los JSON dice si se usó un LLM real (modelo y endpoint) o el planificador por reglas.
Los scripts de traza y chequeos adversos trabajan sobre una BD temporal y usan los embeddings léxicos para el RAG,
de modo que el resultado no depende de descargar el modelo semántico.

Para usar Gemini por su endpoint compatible con OpenAI, sin escribir la clave en archivos:

```bash
OPENROUTER_API_KEY= OPENAI_API_KEY=<clave> \
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/ MODEL_NAME=gemini-3.5-flash-lite \
python scripts/chequeos_adversos.py
```

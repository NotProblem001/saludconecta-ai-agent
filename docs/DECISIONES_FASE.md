# Decisiones tomadas durante la implementación de EP3

Decisiones baratas de revertir, tomadas para no bloquear el trabajo. Una línea de motivo cada una.

| Fase | Decisión | Motivo |
|---|---|---|
| F0 | Las mediciones con LLM real quedan "NO MEDIDO" mientras `.env` no tenga `OPENAI_API_KEY` | El usuario eligió usar una clave nueva en `.env`; la `OPENROUTER_API_KEY` existente no se usa para no generar costos no autorizados |
| F1 | El enmascarado y la escritura de spans corren en un hilo aparte (cola en memoria) | Con enmascarado en línea el overhead fue 42,7 %; en segundo plano bajó a 3,4 % (`evidence/overhead_instrumentacion.txt`). Los datos crudos solo viven en la memoria del proceso hasta enmascararse |
| F1 | Los timestamps del span se guardan como epoch y se pasan a ISO 8601 en el exportador | Formatear fechas dentro del turno era parte del overhead |
| F1 | Sal del session_id por `OBS_SAL` con un valor de desarrollo por defecto | Para la demo basta; en producción debe venir de un gestor de secretos (`# shortcut:` en `src/observabilidad/ids.py`) |
| F1 | La tabla de precios trae solo `gpt-4o-mini` (USD 0,15 / 0,60 por millón) y se amplía con `PRECIOS_LLM` | No se inventan precios: un modelo sin precio deja el costo en `None` ("NO MEDIDO") |
| F1 | Los nodos del grafo se instrumentan al registrarlos (`TIPO_DE_NODO` en `src/agent_graph.py`) y los eventos de `TrazaDecisiones` se copian al span en curso | Un único punto por nodo, sin tocar la lógica de cada uno |
| F1 | `evidence/adversos.json` (de EP2) se re-enmascaró en el lugar con el enmascarador central | Los mensajes adversos tenían RUT, nombre y correo simulados; los resultados medidos no cambian |
| F1 | `docs/guion_demo.md` y `docs/bocetos_diseno.md` (de EP2) nombran pacientes y un RUT simulados; no se modifican | No son logs, trazas, dashboard ni evidence; el guion los necesita para elegir el paciente en la barra lateral |
| F2.1 | El prompt pide `<razonamiento>`/`<respuesta>` y `src/salida.py` separa; si el modelo no usa etiquetas, un respaldo elimina encabezados de análisis y pasos numerados | Funciona igual para OpenAI, Gemini y el mock; el formato usado queda en el span (`formato_salida`) |
| F2.1 | `chequeos_adversos.py` sin credenciales ya no sobrescribe `evidence/adversos.json` | La evidencia real anterior (gemini, 2026-12-02) se conserva como "antes del arreglo"; A17 y A18 quedan NO MEDIDO hasta que haya clave |
| F2.1 | `chequeos_adversos.py` guarda la respuesta completa (antes truncaba a 600 caracteres) | El truncado dejó 3 respuestas reales que eran solo análisis (`evidence/fuga_cot.json`, `vacias_despues`) |
| F2.2 | La partición "prueba" de Código Rojo pasa a llamarse "dev_2"; la prueba independiente queda vacía para el equipo | `dev_2` ya se miró al ajustar; su 100 % no es una medición independiente |
| F2.2 | Se considera tercero si el texto nombra a un familiar o cercano ("mi papá", "a mi hija"…); cambia solo el mensaje | El Código Rojo se activa igual; las instrucciones pasan a quien acompaña (131 y urgencias) |
| F2.2 | La normalización conserva la ñ y corrige 8 faltas frecuentes vistas en desarrollo/dev_2 | Lista explícita en `_CORRECCIONES`; ampliarla con casos nuevos del equipo |
| F2.2 | El test de sensibilidad mínima (0,80) se omite (skip) mientras `prueba_fresca` no tenga positivos | Medir en casos ya vistos no prueba nada; el test de 0 FN en suicidio y positivos claros corre siempre |
| F2.3 | La alternativa sin torch se midió con `paraphrase-multilingual-MiniLM-L12-v2` | Es el multilingüe más liviano que ofrece fastembed; e5-small no está disponible ahí |
| F2.3 | fastembed se instaló solo en un venv del scratchpad; el adaptador vive en `scripts/comparar_embeddings.py` | No se cambia el modelo por defecto sin decisión del usuario |
| F2.4 | Las trazas de EP2 con Gemini se movieron a `evidence/ep2_gemini/`; `evidence/traza_planificador_*.json` se regeneraron con e5 (modo por defecto) y LLM mock | Sin clave nueva en `.env` no hay LLM real; se conserva la evidencia real anterior |
| F2.4 | Los scripts que usan LLM se ejecutan con `OPENROUTER_API_KEY=` vacío | Una primera corrida tomó la clave de OpenRouter de `.env`: 3 llamadas fallaron por autenticación (clave inválida), sin costo; las trazas se regeneraron como mock |
| F3 | Se corrigió la etiqueta de S03 en `bateria_ep3.json` tras la primera corrida | La etiqueta suponía un paso de confirmación que el diseño no tiene para un paciente sin conflictos; ningún otro caso se modificó al ver resultados |
| F3 | La carga usa hilos en un solo proceso, con agentes separados sobre la misma BD SQLite y el mismo índice | Es como corre Streamlit (un proceso, una sesión por usuario); el modelo de embeddings se comparte |
| F3 | Criterio de degradación de la carga: tasa de error > 1 % o p95 mayor al doble del p95 con 1 usuario | Regla explícita y reproducible; queda en `evidence/metricas/mock_carga.json` |
| F3 | TTFT queda NO MEDIDO | El agente no usa streaming y el mock no lo simula |
| F4 | `MAX_PASOS_POR_TURNO` = 20 y `recursion_limit` del grafo = 3 × pasos + 20 | Cada paso usa hasta 3 nodos; así el corte propio (span degradado y mensaje) ocurre antes que el error de recursión de LangGraph |
| F4 | `MAX_TOKENS_SESION` = 60 000 y `MAX_TOKENS_MINUTO` = 20 000 por defecto | Valores de arranque configurables por entorno; al excederse no se llama al proveedor y responde el motor local |
| F4 | La moderación descarta la redacción del LLM si trae razonamiento o diagnóstico categórico, y enmascara si trae PII | Las respuestas deterministas del agente (p. ej. la confirmación de reserva al propio paciente) no pasan por la moderación |
| F4 | La purga solo borra archivos con nombre `AAAA-MM-DD.jsonl` | Evita borrar archivos ajenos en el directorio de trazas |
| F5 | El dashboard es `pages/observabilidad.py` (autodescubrimiento de Streamlit) | Es lo pedido; `app.py` no usa `st.navigation`, así que no hay conflicto entre APIs de multipágina |
| F5 | Gráficos con Altair (ya instalado con Streamlit) y la paleta categórica validada del skill dataviz | Sin dependencias nuevas; la paleta pasó el validador en modo claro y oscuro (3 colores bajo 3:1 en claro: se compensa con tablas) |
| F5 | La página elige una corrida a la vez: mock y real nunca se mezclan en un gráfico | Regla de honestidad de métricas; las corridas NO MEDIDO se listan como aviso |
| F6 | Los gráficos de `docs/HALLAZGOS_DATOS.md` son Mermaid `xychart-beta` generados por script | No hay matplotlib ni vl-convert instalados; Mermaid se dibuja en GitHub sin dependencias y los datos quedan también en tablas |
| F7 | 7.2 (enrutamiento de modelos) queda fuera | Medir costo, latencia y precisión antes/después exige dos modelos reales; sin `OPENAI_API_KEY` no se puede medir y con el mock no hay diferencia que medir |
| F7 | La caché semántica guarda la respuesta de `responder_directo` (turnos generales) y se comparte por proceso | Es donde se llama al LLM para información pública; los turnos con plan (preparación con RAG) ya son deterministas sin LLM |
| F7 | Umbral de la caché 0,95 (`CACHE_SEMANTICA_UMBRAL`) | Con 45 consultas medidas: 0 falsos aciertos y 84,4 % de aciertos (`evidence/mejoras/mock_cache_semantica.json`) |
| F7 | El almacén alternativo de memoria es en proceso (`MEMORIA_BACKEND=proceso`) | No hay Redis ni Postgres instalados; la interfaz `AlmacenMemoria` es la que implementaría uno de ellos |
| F8 | Bocetos solo en `.mmd` | No hay mmdc (mermaid-cli) instalado; GitHub dibuja Mermaid directamente |
| R0 | Las ramas de OpenRouter, GitHub Models y Groq de `get_llm_credentials` se mantienen | El informe de EP2 (.docx) y el README afirman ese soporte; solo `src/config.py` puede leer esas variables (`VARIABLES_HEREDADAS`), los scripts no |
| R0 | Los scripts de medición usan `config.llm_real_autorizado()` en vez de leer `OPENAI_API_KEY` | Solo cuenta como LLM real el resuelto con `OPENAI_API_KEY`/`OPENAI_BASE_URL`; reemplaza el truco de vaciar `OPENROUTER_API_KEY` |
| R0 | Precio de `gemini-3.5-flash-lite`: 0,30 / 2,50 USD por 1M de tokens (entrada / salida), lista del Paid Tier | Dato entregado por el usuario (ai.google.dev/gemini-api/docs/pricing, 2026-12-02). Se usa el Free Tier: `costo_real_usd` = 0 y el costo calculado se informa como `costo_equivalente_lista_usd` |
| R0 | El Free Tier de la API de Gemini puede usar los datos enviados para mejorar los productos de Google | Solo viajan pacientes simulados (`data/pacientes_simulados.csv`) y consultas de prueba; no se envían datos reales |
| R0 | El barrido de `git log -p --all` bloquea el commit solo si la coincidencia está en lo que se va a commitear | Las únicas coincidencias del historial son conocidas: PII simulada en `evidence/adversos.json` de 74f7326 (procedimiento en `docs/CIERRE.md`) y el valor de ejemplo de `OPENAI_API_KEY` en `.env.example` en e3fba99 (falso positivo) |
| R1 | `exportar_traza.py` ya no vuelve a enmascarar los spans | `enmascarar()` borra por clave el campo `nombre` y dejaba en `***` el nombre de cada span; los spans ya pasaron por el enmascarador central al exportarse. Las trazas `mock_traza_planificador_*.json` se generaron antes del arreglo y conservan ese defecto |
| R1 | Los scripts de medición con LLM real usan timeout de 20 s (como la batería); la app conserva 8 s | Con 8 s, 16 de 23 llamadas a Gemini de la primera corrida de adversos terminaron en `OpenAITimeoutError` (dato en `docs/HALLAZGOS_DATOS.md`); la corrida se detuvo y no se guardó |
| R1 | Tokens de razonamiento: Gemini (API compatible) no los informa | `usage_metadata.output_token_details` llega vacío en todas las llamadas; el costo usa `output_tokens` tal como lo informa el proveedor (limitación) |
| R1 | `recursos_llm` suma tokens y costo de las llamadas que el proveedor respondió y cuenta aparte `llamadas_sin_tokens` | Antes devolvía None si un solo span LLM (p. ej. un timeout) no traía tokens; `real_bateria.json` se recalculó desde `real_spans.jsonl` (misma corrida, 1 repetición) y lo indica en `nota_recalculo` |

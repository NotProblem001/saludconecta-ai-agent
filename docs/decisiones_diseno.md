# Registro de decisiones de diseño (ADR)

Cada registro entrega contexto, decisión, alternativas y consecuencias técnicas. Cada registro cierra con su justificación crítica.

## ADR-001: Framework de agentes

**Contexto.** El agente debe combinar herramientas, memoria y replanificación, con intercepción garantizada antes del LLM y una traza consultable.

**Decisión.** LangGraph `StateGraph` sobre componentes de LangChain.

| Criterio | LangGraph | LangChain con tool calling | Haystack Agents | AutoGen |
|---|---|---|---|---|
| Modelo de ejecución | Grafo de estados explícito | Bucle agente-herramientas | Componente Agent dentro de pipelines | Conversación entre agentes |
| Nodo obligatorio antes del LLM | Se modela como arista de entrada | Requiere middleware o envoltura | Requiere componer el pipeline | Requiere un agente o interceptor adicional |
| Reutilización de lo construido en EP1 | Alta: ya usa LangChain y ChromaDB | Alta | Baja: exige portar el RAG | Baja: exige rediseñar el flujo |
| Dependencia en el proyecto | Ya instalada con LangChain 1.x | Ya instalada | Nueva | Nueva |
| Ajuste al caso | Un agente con flujo controlado | Un agente con flujo decidido por el LLM | Fuerte en RAG y pipelines | Fuerte en colaboración multiagente |

**Consecuencias.** El flujo es verificable y cada rama se prueba sin LLM. A cambio hay más código propio que en un agente prefabricado, y las rutas nuevas deben declararse en el grafo.

**Justificación.** Elegí LangGraph porque la exigencia más dura del caso es que el Código Rojo se evalúe antes de cualquier llamada al LLM, en todos los turnos, y en un grafo eso es una arista de entrada que no depende de que el modelo coopere. Con un bucle de tool calling esa garantía habría quedado en un middleware que cualquier cambio podía saltarse. Haystack y AutoGen resuelven bien otros problemas (pipelines de RAG y colaboración entre agentes), pero obligaban a portar lo construido en EP1 sin ganar control. El costo de escribir más código propio se pagó en la EP3: como cada nodo es explícito, se pudo envolver en spans sin tocar la lógica, y la trazabilidad salió casi gratis (sobrecarga de 3,4 %).

## ADR-002: Estrategia de planificación

**Contexto.** Hay decisiones que no pueden depender de un modelo probabilístico: Código Rojo, abstención, bloqueo de escrituras y degradación.

**Decisión.** Plan-and-Execute. El LLM propone un plan JSON, las invariantes lo validan y un ejecutor determinista lo corre. Si falta el LLM o el plan es inválido, se usa un plan por reglas.

| Alternativa | Ventaja | Limitación en este caso |
|---|---|---|
| ReAct con `bind_tools` | Máxima flexibilidad del modelo | El LLM decide cada escritura y necesita ver sus argumentos, incluido el RUT |
| Plan-and-Execute (elegida) | Punto único de control y plan visible | Menor flexibilidad ante pedidos no previstos |
| Solo reglas | Totalmente determinista | Sin capacidad de planificar fuera de los casos programados |

**Consecuencias.** Se eliminó `bind_tools` de EP1. El agente opera sin LLM y sin perder las garantías de seguridad. Cuando el LLM propone un plan, solo puede elegir entre pasos permitidos.

**Evidencia con LLM real (gpt-4o-mini por OpenRouter).** La primera ejecución falló 3 de 6 escenarios, en fallas que el modelo simulado no mostró: el LLM leyó "la cita 26" como cancelar, convirtió "Necesito un TAC" en una consulta y fijó argumentos que anulaban la replanificación. Por eso se agregó la concordancia con las reglas, el ejecutor ignora los argumentos del LLM y el planificador recibe la conversación reciente. El costo es que el LLM aporta menos autonomía: cuando discrepa con las reglas, ganan las reglas.

**Justificación.** La validación con LLM real confirmó la decisión: los tres defectos que aparecieron con gpt-4o-mini eran justamente decisiones que, con ReAct, el modelo habría ejecutado sin filtro. En la EP3 volvió a pasar: con Gemini, una instrucción inyectada llevó al LLM a pedir `cancelar_cita_medica` (X01), y fue una invariante, no el modelo, la que impidió la escritura (invariantes 8 y 9). Acepto la pérdida de flexibilidad porque en este dominio un pedido no previsto se puede derivar a Mesa Central, mientras que una escritura indebida sobre la agenda de un paciente no se deshace sola. El riesgo que queda es que las reglas se vuelvan el cuello de botella de la evolución del agente: cada intención nueva exige programarla.

## ADR-003: Tipo de memoria

**Contexto.** La pauta pide corto plazo, largo plazo por paciente y recuperación al iniciar sesión. La persistencia puede ser SQLite y/o una colección vectorial.

**Decisión.** Corto plazo con ventana k=5 y `EstadoTarea`. Largo plazo en SQLite, indexado por `paciente_id` simulado.

| Alternativa | Ventaja | Limitación en este caso |
|---|---|---|
| SQLite estructurado (elegida) | Consultas exactas: la cita pendiente se recupera sin ambigüedad | Sin búsqueda semántica sobre texto libre |
| Colección vectorial separada | Recuperación por similitud sobre episodios | Con los embeddings de respaldo sería coincidencia léxica; aporta poco a datos ya estructurados |
| Guardar la transcripción completa | Contexto total | Conserva PII y crece sin control |
| Resumen conversacional por LLM | Comprime la historia | Depende del LLM y agrega costo |

**Consecuencias.** No se guardan transcripciones. Los datos de memoria inyectados al prompt van delimitados como dato. No se implementó el borrado de datos a pedido del paciente.

**Justificación.** La memoria que importa en este caso es exacta (qué cita está pendiente y qué preparación requiere), y SQLite la recupera sin ambigüedad ni dependencia del LLM; una colección vectorial habría agregado búsqueda por similitud sobre datos que ya son estructurados. Para escalar, los datos medidos marcan el límite: hoy un solo archivo SQLite guarda HIS, memoria y traza (`get_db_connection` en `src/tools_agenda.py`), y el estado de la sesión (`EstadoTarea`, `MemoriaVentana`) vive en la memoria del proceso, sin checkpointer de LangGraph. Escribir una preferencia toma p50 1,644 ms en SQLite frente a 0,0004 ms en proceso (lectura 0,308 frente a 0,0004 ms, `evidence/mejoras/mock_memoria_backend.json`), y con el LLM simulado el p95 del turno pasa de 24,5 ms con 1 usuario a 842,3 ms con 20 (`evidence/metricas/mock_carga.json`). La interfaz `AlmacenMemoria` (`src/memory/long_term.py`) deja preparado el paso a un almacén externo (Postgres o Redis) para correr varias réplicas sin estado; mientras eso no se haga, la solución es de un solo proceso. La deuda que reconozco es el borrado a pedido del paciente, que la Ley 21.719 exigirá.

## ADR-004: Umbral RAG (e5-small con 0,89; léxico de respaldo con 0,75)

**Contexto.** En EP1 y en la primera versión de EP2 el RAG usaba `DeterministicFallbackEmbeddings`, una representación léxica basada en hash con umbral 0,75. Esa representación no es semántica: sus puntajes parten de un piso cercano a 0,68 por un vector base compartido. El feedback de EP2 pidió un RAG semántico y una evaluación con datos etiquetados.

**Decisión.** Embeddings locales `intfloat/multilingual-e5-small` (con prefijos `query:` y `passage:`), fragmentos de 400 caracteres con el título de su sección y umbral 0,89 calibrado. Bajo el umbral, la abstención es determinista: el LLM no redacta y el agente deriva a Mesa Central. Si el modelo semántico no carga, el agente usa los embeddings léxicos con su umbral de 0,75 y lo avisa en la interfaz.

**Evaluación.** 26 preguntas etiquetadas (16 que deben responderse y 10 que deben abstenerse), partición estratificada: calibración 16, prueba 10 (`tests/RAG_EVAL.md`).

| Embeddings | Chunking | Umbral calibrado | Exactitud calibración | Prueba: responde bien | Abstiene bien | FP | FN | Exactitud prueba |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Léxico de respaldo | 400 + título | 0,75 | 50 % | 2/6 | 4/4 | 0 | 4 | 60 % |
| paraphrase-multilingual-MiniLM-L12-v2 | 400 + título | 0,51 | 81 % | 3/6 | 4/4 | 0 | 3 | 70 % |
| intfloat/multilingual-e5-small (elegido) | 400 + título | 0,89 | 88 % | 2/6 | 4/4 | 0 | 4 | 60 % |

En la batería de la EP3, el retriever aislado (sin LLM) sobre las 29 consultas que dependen del RAG da: e5 58,6 % (0 FP, 12 FN), léxico 72,4 % (0 FP, 8 FN) y MiniLM 58,6 % (6 FP, 6 FN); 21 de 64 consultas quedan a 0,02 o menos del umbral de e5 (`docs/HALLAZGOS_DATOS.md` §8).

**Consecuencias.** Cambiar de embeddings exige reindexar (`python scripts/init_data.py --reset`) y recalibrar el umbral. Las muestras son pequeñas: la prueba tiene 10 preguntas y la diferencia entre modelos es de una pregunta.

**Justificación.** Mantengo e5-small con 0,89 porque es el único semántico que no responde nunca fuera del corpus: en salud prefiero que el agente se abstenga y derive a un humano antes que responder una preparación equivocada. El costo es alto y está medido: e5 se abstiene de más (12 falsos negativos en el retriever aislado), y en la batería real 16 de los 21 errores de decisión vienen de ahí. No adopto el léxico aunque acierte más en la batería, porque su puntaje no mide significado y la batería comparte vocabulario con el corpus; tampoco MiniLM, que iguala a e5 pero con 6 falsos positivos. La decisión del modelo queda abierta hasta medir la prueba fresca (`tests/data/rag_prueba_fresca.json`); recalibrar con esa partición es la primera recomendación del informe de EP3.

## ADR-005: Guardrails

**Contexto.** En EP1, el texto crudo llegaba al LLM aunque RNF-01 indicaba lo contrario. Además, el Código Rojo no detectaba formas coloquiales.

**Decisión.**

1. El Código Rojo es el primer nodo de todos los turnos, también con un plan activo.
2. El LLM, la memoria y la traza reciben solo texto anonimizado. Los datos personales quedan en `EstadoTarea` y el ejecutor los resuelve. El anonimizador no reconoce nombres, así que se enmascara el nombre conocido por la tarea. Un nombre mencionado sin RUT ni solicitud de datos previa (ej: "soy Pedro") no se detecta.
3. Se agregaron patrones coloquiales de riesgo vital, sin quitar ninguno.
4. Toda escritura exige validación previa y, si hay conflicto, confirmación explícita.
5. El agente advierte y remite al médico tratante. No suspende ni ajusta tratamientos.

| Alternativa | Limitación |
|---|---|
| Clasificar el riesgo con LLM | Agrega latencia y dependencia externa en el caso más crítico |
| Anonimizar solo el mensaje actual | El historial reintroduce el PII en el siguiente turno |
| Dar el RUT al LLM para usar tool calling | Contradice la protección de datos declarada |

**Consecuencias.** La detección por expresiones regulares favorece no perder emergencias y acepta falsos positivos: "dolor de pecho leve hace un año, quiero control" activa el Código Rojo. Sigue habiendo frases que no detecta. Con LLM real, en turnos generales sin plan la abstención depende del prompt: ante "¿atienden los sábados?" respondió de forma vaga en lugar de abstenerse. Las respuestas de preparación repiten indicaciones del manual sobre fármacos ("no debes inyectarte insulina matinal") y remiten al médico solo cuando el manual lo hace. Las reglas clínicas transcriben `data/manual_preparacion.md` y **requieren revisión del equipo antes de cualquier uso fuera del contexto académico**.

**Justificación.** Clasificar el riesgo con el LLM habría sido más flexible, pero pondría la decisión más crítica del sistema detrás de una llamada que, con Gemini, tuvo un p99 de 45,5 s y 429 en el 5,1 % de los intentos; un detector por expresiones regulares responde en décimas de milisegundo y siempre igual. La regla que seguí fue que un falso positivo cuesta una derivación innecesaria y un falso negativo puede costar una vida, por eso se aceptan los falsos positivos. Las mejoras de la EP3 (cláusulas, negación, antecedentes de semanas o más, normalización de faltas, terceros con mensaje propio y suicidio nunca descartado) llevaron la partición `dev_2` de 54,5 % a 100 % de sensibilidad, pero esa partición ya se usó para ajustar: no es evidencia independiente. Hasta escribir los 20 casos de la prueba fresca (`tests/data/codigo_rojo_prueba_fresca.json`), lo honesto es decir que el detector no tiene una tasa de error medida fuera de los casos que lo entrenaron.

## ADR-006: Datos de demostración

**Decisión.** Fechas del CSV desplazadas 70 días, 5 cupos de examen nuevos y 3 pacientes simulados.

**Consecuencias.** Los pacientes son ficticios. Las bases locales creadas antes de este cambio conservan las fechas antiguas hasta ejecutar `python scripts/init_data.py --reset`, comando que borra reservas y memoria.

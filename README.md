# 🏥 SaludConecta: agente inteligente de orientación, triaje y agendamiento

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1.x-green.svg)](https://docs.langchain.com/docs/langgraph/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-orange.svg)](https://docs.trychroma.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-red.svg)](https://docs.streamlit.io)

## Identificación

| | |
|---|---|
| **Institución** | Duoc UC, Escuela de Informática y Telecomunicaciones |
| **Asignatura** | ISY0101, Ingeniería de Soluciones con Inteligencia Artificial |
| **Evaluación** | Evaluación Parcial N°2 (EP2) |
| **Autor y presentador** | Matias Alejandro Araos Urra |

## Qué hace

Convierte el asistente de la EP1 en un agente que resuelve un flujo organizacional de punta a punta: entiende la solicitud, planifica, consulta el HIS simulado, valida reglas clínicas, escribe la reserva y recuerda al paciente en la siguiente sesión. Si las condiciones cambian, replanifica.

La red simulada **SaludConecta** tiene 5 sedes en la Región Metropolitana. Los datos de pacientes (`data/pacientes_simulados.csv`) son sintéticos. El agente apunta a tres problemas: saturación de canales de atención, exámenes suspendidos por mala preparación y riesgo vital inadvertido en canales digitales.

> Proyecto académico con datos ficticios. No constituye orientación médica real.

## Requisitos previos

- Python 3.10 o superior (verificado con 3.12.10).
- Git.
- Credencial de LLM **opcional**. Sin ella, el agente funciona con planificador por reglas y motor autónomo.
- Cerca de 1,5 GB libres: `sentence-transformers` y PyTorch ocupan unos 1 GB en el venv, y el modelo de embeddings `intfloat/multilingual-e5-small` unos 470 MB en la caché de Hugging Face.
- Internet en la primera ejecución, para descargar el modelo de embeddings. Después funciona sin red.

## Instalación

**Windows (PowerShell)**

```powershell
git clone https://github.com/NotProblem001/saludconecta-ai-agent.git
cd saludconecta-ai-agent
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

**Linux o macOS**

```bash
git clone https://github.com/NotProblem001/saludconecta-ai-agent.git
cd saludconecta-ai-agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

En Linux sin GPU, instale primero PyTorch para CPU para evitar descargar las librerías CUDA:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

Luego construya la base de datos y el índice RAG. La primera vez descarga el modelo de embeddings:

```bash
python scripts/init_data.py --reset
```

### Variables de entorno

| Variable | Valor por defecto | Efecto |
|---|---|---|
| `LOCAL_EMBEDDING_MODEL` | `intfloat/multilingual-e5-small` | Modelo semántico local del RAG. Vacía (`LOCAL_EMBEDDING_MODEL=`) desactiva el modelo local: se usan embeddings de OpenAI si hay `OPENAI_API_KEY`, o los léxicos de respaldo |
| `RAG_SIMILARITY_THRESHOLD` | Sin definir: 0.89 con el modelo semántico, 0.75 con los léxicos | Fuerza un umbral único para cualquier familia de embeddings |
| `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `GITHUB_TOKEN`, `GROQ_API_KEY` | Vacías | Credencial del LLM. El sistema las evalúa en ese orden; con todas vacías opera por reglas. Los scripts de medición solo aceptan `OPENAI_API_KEY` (`config.llm_real_autorizado`); la lista de variables permitidas está en `src/config.py` (`VARIABLES_PERMITIDAS`) |
| `OPENAI_BASE_URL`, `MODEL_NAME` | `https://api.openai.com/v1`, `gpt-4o-mini` | Endpoint y modelo compatibles con la API de OpenAI (por ejemplo, Gemini en `https://generativelanguage.googleapis.com/v1beta/openai/`) |
| `LLM_TIMEOUT_S` | `30` | Segundos máximos por llamada al LLM. Si se exceden, el paciente ve un aviso de demora, responde el motor local y la traza del turno queda `degradado` |
| `OBS_DIR` | `logs/trazas` | Carpeta de las trazas JSONL diarias |
| `OBS_ACTIVO` | `1` | `0` apaga la instrumentación (spans) |
| `OBS_SAL` | valor de desarrollo | Sal del hash que pseudonimiza el `session_id`; defina una propia fuera del entorno académico |
| `OBS_OTEL` | sin definir | `1` reenvía los spans a OpenTelemetry si está instalado |
| `PRECIOS_LLM` | `gpt-4o-mini` | JSON `{"modelo": [entrada, salida]}` en USD por millón de tokens; un modelo sin precio deja el costo en NO MEDIDO |
| `MAX_PASOS_POR_TURNO` | `20` | Corte de planes que no convergen |
| `MAX_TOKENS_SESION`, `MAX_TOKENS_MINUTO` | `60000`, `20000` | Límites de consumo del LLM por sesión |
| `RETENCION_LOGS_DIAS` | `30` | Antigüedad máxima de las trazas al purgar |
| `CACHE_SEMANTICA`, `CACHE_SEMANTICA_UMBRAL` | `0`, `0.95` | Caché de respuestas públicas (sin paciente ni PII) |
| `MEMORIA_BACKEND` | `sqlite` | `proceso` usa el almacén alternativo de memoria |

Si el modelo semántico no se puede cargar (dependencia sin instalar o sin red en la primera descarga), el RAG pasa al modo léxico de respaldo, lo registra en el log y lo avisa en la barra lateral de Streamlit.

## Comandos

| Tarea | Comando |
|---|---|
| Crear lo que falte en BD e índice | `python scripts/init_data.py` |
| Reiniciar datos (**borra reservas, memoria y traza**) | `python scripts/init_data.py --reset` |
| Levantar la interfaz web | `streamlit run app.py` |
| Usar la CLI | `python -m src.agent_orchestrator` |
| Usar la CLI con memoria de paciente | `python -m src.agent_orchestrator --paciente PAC-001` |
| Correr las pruebas | `pytest -v` |
| Correr las pruebas con cobertura | `pytest -v --cov=src` |
| Demo de escenarios, sin LLM ni BD local | `python scripts/run_demo_scenarios.py` |
| Demo con el LLM configurado | `python scripts/run_demo_scenarios.py --llm real` |
| Evaluar el RAG (modelos, umbral y chunking) | `python scripts/evaluar_rag.py` |
| Evaluar el detector de Código Rojo | `python scripts/evaluar_codigo_rojo.py` |
| Exportar la traza del planificador a `evidence/` | `python scripts/exportar_traza.py` |
| Chequeos adversos con LLM real | `python scripts/chequeos_adversos.py` |

**Orden recomendado para evaluar:** `python scripts/init_data.py --reset`, `pytest -v`, `python scripts/run_demo_scenarios.py` y `streamlit run app.py` (abre `http://localhost:8501`).

### Observabilidad (EP3)

| Tarea | Comando |
|---|---|
| Dejar el modelo de embeddings en caché y verificar que carga sin internet | `python scripts/preparar_demo.py` |
| Abrir el dashboard | `streamlit run app.py` y, en la barra lateral, la página **observabilidad**; sin trazas propias, use **Cargar datos de demostración** |
| Batería con LLM simulado (64 consultas, 10 repeticiones) | `python scripts/correr_bateria.py --llm mock --repeticiones 10` |
| Batería con el LLM de `OPENAI_API_KEY` | `python scripts/correr_bateria.py --llm real --repeticiones 1` y `--repeticiones 10 --subconjunto 20 --presupuesto 1500` |
| Carga con 1, 5 y 20 usuarios | `python scripts/carga.py --turnos-por-usuario 30` |
| Medir las mejoras (caché y memoria) | `python scripts/medir_mejoras.py` |
| Costo de la instrumentación | `python scripts/benchmark_overhead.py --repeticiones 200` |
| Comparar embeddings con y sin PyTorch | `python scripts/comparar_embeddings.py --backend st --modelo intfloat/multilingual-e5-small` |
| Regenerar `docs/HALLAZGOS_DATOS.md` | `python scripts/generar_hallazgos.py` |
| Purgar trazas vencidas | `python scripts/purgar_logs.py [--simular]` |
| Buscar PII o claves en archivos | `python scripts/barrido_pii.py evidence logs` |

### Modo demo seguro

Para presentar sin depender de la API (caída, lenta o con la cuota diaria agotada):

1. **App sin LLM.** En `.env`, comente la línea `OPENAI_API_KEY=` (y cualquier otra credencial de LLM que tenga definida) y reinicie `streamlit run app.py`. El agente planifica por reglas y redacta con el motor local; Código Rojo, RAG, agenda y memoria funcionan igual y no se hace ninguna llamada externa. Para volver al LLM, descomente la línea y reinicie.
2. **Dashboard con datos reales guardados.** En la página **observabilidad**, pulse **Cargar datos reales**: muestra las corridas con Gemini de `evidence/metricas/real_*` sin llamar a la API. **Cargar datos de demostración (mock)** muestra las corridas con el LLM simulado; las dos fuentes no se mezclan.
3. **Antes de la presentación:** `python scripts/preparar_demo.py` deja el modelo de embeddings en caché, verifica que carga sin internet y precalienta el índice del RAG.
4. **Arranque sin conexión a Hugging Face:** `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 streamlit run app.py` (PowerShell: `$env:HF_HUB_OFFLINE=1; $env:TRANSFORMERS_OFFLINE=1; streamlit run app.py`). Haga una consulta de prueba antes de presentar: el primer turno carga el modelo.
5. **Consultas para la demo:** `docs/DEMO_CONSULTAS.md` (puntaje con e5 y margen sobre el umbral; se regenera con `python scripts/generar_demo_consultas.py`).

### Regenerar `evidence/`

En este orden (los scripts con LLM se omiten o quedan "NO MEDIDO" sin clave; ninguno toca la BD local):

```bash
python scripts/evaluar_rag.py
python scripts/evaluar_codigo_rojo.py --salida evidence/codigo_rojo_eval.txt
python scripts/exportar_traza.py
python scripts/chequeos_adversos.py
python scripts/medir_fuga_cot.py
python scripts/correr_bateria.py --llm mock --repeticiones 10
python scripts/correr_bateria.py --llm mock --repeticiones 1
python scripts/correr_bateria.py --llm mock --repeticiones 1 --embeddings lexico
python scripts/carga.py --turnos-por-usuario 30
python scripts/medir_mejoras.py
python scripts/benchmark_overhead.py --repeticiones 200 --salida evidence/overhead_instrumentacion.txt
python scripts/generar_hallazgos.py
pytest --cov=src -q > evidence/pytest_cov.txt
```

Pacientes simulados: `PAC-001` (metformina), `PAC-002` (sin fármacos) y `PAC-003` (alergia al yodo).

## Herramientas

Cada herramienta tiene esquema Pydantic de entrada y salida, docstring, manejo de errores y logging.

| Categoría | Herramientas |
|---|---|
| **Consulta** | `buscar_protocolo_rag`, `consultar_catalogo_especialidad`, `consultar_disponibilidad_horas`, `consultar_historial_paciente` |
| **Escritura** | `reservar_cita_medica`, `cancelar_cita_medica`, `reprogramar_cita`, `registrar_atencion`, `generar_comprobante` |
| **Razonamiento** | `clasificar_solicitud`, `validar_reglas`, `seleccionar_siguiente_accion` |

## Memoria

- **Corto plazo:** ventana de 5 turnos con texto anonimizado y estado de la tarea (plan, paso actual y datos recolectados).
- **Largo plazo:** por paciente, en SQLite: preferencias de sede y horario, atenciones previas e indicaciones entregadas. No guarda transcripciones.
- **Recuperación:** al iniciar sesión, el agente carga y resume el contexto, avisa de las citas pendientes con su preparación y lo inyecta al prompt como dato delimitado.

## Planificación

Plan-and-Execute sobre un `StateGraph` de LangGraph. El LLM propone un plan JSON, las invariantes de seguridad lo validan y un ejecutor determinista lo corre. Sin LLM, se usa un plan por reglas.

| Condición | Comportamiento |
|---|---|
| Sin cupos en la sede preferida | Replanifica: otro horario, otra sede o Mesa Central |
| Síntoma de riesgo vital con un plan activo | Aborta el plan y activa el Código Rojo antes del LLM |
| RAG bajo el umbral (0.89 semántico, 0.75 léxico) | Se abstiene y deriva a un humano |
| Conflicto de preparación | Agrega una advertencia y bloquea la escritura hasta confirmar |
| Falla de herramienta | Reintenta y degrada con mensaje controlado |

La traza de decisiones se ve en el panel de Streamlit y en la CLI, y queda en el log y en la tabla `traza_decisiones`.

## Estructura del repositorio

```text
saludconecta-ai-agent/
├── app.py                     # Interfaz Streamlit
├── requirements.txt
├── .env.example
├── IMPLEMENTATION_SPEC.md     # Especificación técnica de EP1
├── data/                      # Manuales, catálogo, cupos y pacientes simulados
├── docs/
│   ├── arquitectura_ep2.md    # Diagramas de arquitectura, secuencia, grafo y memoria
│   ├── decisiones_diseno.md   # Registro de decisiones (ADR)
│   ├── flujos_ejemplo.md      # Conversaciones con su traza
│   ├── bocetos_diseno.md      # Flujos y wireframes de la interfaz
│   ├── guion_demo.md          # Guion de la demo en vivo
│   ├── estructura_ppt.md      # Propuesta de diapositivas
│   └── referencias.md         # Referencias APA 7
├── evidence/                  # Salidas de pytest, evaluaciones, trazas y chequeos adversos
├── scripts/
│   ├── init_data.py           # Inicializa SQLite y ChromaDB
│   ├── run_demo_scenarios.py  # Escenarios de punta a punta
│   ├── evaluar_rag.py         # Evaluación del RAG con partición calibración/prueba
│   ├── evaluar_codigo_rojo.py # Matriz de confusión del Código Rojo
│   ├── exportar_traza.py      # Traza del planificador en JSON
│   ├── chequeos_adversos.py   # 18 chequeos adversos con LLM real
│   ├── correr_bateria.py      # Batería EP3 y métricas
│   ├── carga.py               # Usuarios concurrentes
│   └── ...                    # preparar_demo, medir_mejoras, generar_hallazgos, purgar_logs, barrido_pii
├── pages/observabilidad.py    # Dashboard de observabilidad (Streamlit)
├── src/
│   ├── agent_orchestrator.py  # Fachada de sesión, motor autónomo y CLI
│   ├── agent_graph.py         # Grafo de estados
│   ├── planner.py             # Planes, invariantes y replanificación
│   ├── decision_trace.py      # Traza de decisiones
│   ├── security_guardrails.py # Código Rojo y anonimización
│   ├── rag_engine.py          # RAG con umbral
│   ├── tools_agenda.py        # Mock HIS en SQLite
│   ├── prompts.py, config.py
│   ├── salida.py              # Separación del razonamiento y moderación de salida
│   ├── cache_semantica.py     # Caché de respuestas públicas (bandera)
│   ├── observabilidad/        # ids, spans, enmascarador, exportador JSONL, envoltorio del LLM
│   ├── metricas/              # Cálculo de métricas y agregaciones del dashboard
│   ├── memory/                # short_term, long_term, context
│   └── tools/                 # consulta, escritura, razonamiento, schemas, base
└── tests/                     # Suite PyTest y TEST_EVIDENCE.md
```

## Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| `Activate.ps1 cannot be loaded` | Política de ejecución de PowerShell | `Set-ExecutionPolicy -Scope Process RemoteSigned` |
| `ModuleNotFoundError: langgraph` | Dependencias sin instalar o venv inactivo | Active el venv y ejecute `pip install -r requirements.txt` |
| Los cupos muestran fechas antiguas o no aparecen los de TAC | BD creada antes de EP2 | `python scripts/init_data.py --reset` |
| Un cupo aparece ocupado | Reservas de pruebas anteriores | `python scripts/init_data.py --reset` |
| La traza muestra `PLAN_LLM_DESCARTADO` con `AuthenticationError` | Credencial inválida o expirada | Renueve la key. Mientras tanto, el agente opera por reglas |
| Las respuestas tardan varios segundos | Red lenta hacia el LLM | Deje la credencial vacía para operar sin LLM |
| La barra lateral avisa "RAG en modo léxico de respaldo" | `sentence-transformers` sin instalar o sin red en la primera descarga del modelo | `pip install -r requirements.txt` con conexión y reinicie la app |
| El RAG se abstiene en todo tras cambiar de embeddings | Índice construido con otros embeddings | `python scripts/init_data.py --reset` y recalibre el umbral con `python scripts/evaluar_rag.py` |
| Caracteres extraños en la consola de Windows | Codificación de la terminal | `$env:PYTHONIOENCODING="utf-8"` |

## Limitaciones conocidas

- Si el modelo semántico local no carga, el RAG usa embeddings léxicos de respaldo. Las métricas por modelo están en [`tests/RAG_EVAL.md`](tests/RAG_EVAL.md); el conjunto de prueba tiene 10 preguntas.
- La detección de Código Rojo usa expresiones regulares. Sensibilidad y especificidad medidas en [`evidence/codigo_rojo_eval.txt`](evidence/codigo_rojo_eval.txt); no detecta todas las formas de expresar una emergencia.
- Las reglas clínicas y los pacientes son material académico sin revisión profesional.
- La disponibilidad no filtra por previsión del paciente.
- En turnos generales sin plan, la abstención depende del prompt y no de una regla determinista.
- Con LLM real, los turnos con planificación tardan cerca de 2 a 7 segundos, sobre la meta de 2 s de KPI-01.
- El anonimizador no reconoce nombres: solo se enmascara el nombre conocido por la tarea.

## Documentación

- [Arquitectura](docs/arquitectura_ep2.md)
- [Decisiones de diseño](docs/decisiones_diseno.md)
- [Flujos de ejemplo](docs/flujos_ejemplo.md)
- [Bocetos de diseño](docs/bocetos_diseno.md)
- [Guion de la demo](docs/guion_demo.md)
- [Estructura de la presentación](docs/estructura_ppt.md)
- [Referencias](docs/referencias.md)
- [Evidencia de pruebas](tests/TEST_EVIDENCE.md)
- [Evidencia de ejecución](evidence/README.md)
- [Hallazgos medidos (EP3)](docs/HALLAZGOS_DATOS.md)
- [Inventario de controles de seguridad](docs/SEGURIDAD_Y_ETICA.md)
- [Bocetos de observabilidad](docs/bocetos/)

## Declaración de uso de IA

Claude Code (Anthropic) se usó como asistente de programación: escribió la mayor parte del código del agente, las pruebas, la instrumentación de observabilidad, las métricas, el dashboard, los scripts de evaluación y la evidencia de `evidence/`; el detalle por fase está en `docs/TE_TOCA_A_TI.md` §e. Claude (Anthropic) redactó los borradores de los informes, la presentación y los textos de conclusiones, reflexión y justificación, que el autor revisó y ajustó. El autor definió el caso y los requisitos, eligió entre las alternativas de cada ADR, revisó cada cambio y cada cifra contra su archivo de evidencia y validó el agente con LLM real. Ninguna decisión de Código Rojo, abstención o escritura usa IA generativa, y todos los pacientes son sintéticos.

## Conclusiones y reflexiones

- **EP2.** El agente termina la gestión (consulta, valida, reserva, reprograma y recuerda) y cumple 6 de 6 escenarios con y sin LLM real. Se eligió Plan-and-Execute con invariantes para que el LLM proponga y el código decida: se pierde flexibilidad, pero un error de agendamiento se corrige y una emergencia no detectada no.
- **EP3.** La observabilidad mostró que el LLM explica la latencia (99,4 % del tiempo propio) pero no la mayoría de los errores: 16 de 21 vienen del retriever, con un umbral de e5 con poco margen. Recalibrar el RAG con una prueba fresca es la primera mejora (`entrega_ep3/Informe_Tecnico_EP3_SaludConecta.docx`, §5).
- **Reflexión (Matias Araos).** Un test verde sobre un mock prueba el código, no el sistema; y una cifra sin su versión y su archivo de origen no sirve en un informe.

# Estructura propuesta para la presentación

**Formato:** 20 minutos: 10 de exposición y 10 de preguntas.
**Presentador:** Matias Alejandro Araos Urra, a cargo de toda la exposición, la demo y las preguntas.

| # | Diapositiva | Min | Contenido | Fuente en el repo |
|---|---|---:|---|---|
| 1 | Problema organizacional | 1:00 | Saturación, exámenes suspendidos y riesgo inadvertido. De chatbot a agente | `README.md` |
| 2 | Arquitectura | 1:00 | Diagrama por capas y tres categorías de herramientas | `docs/arquitectura_ep2.md` §1 |
| 3 | Justificación de la orquestación | 1:15 | Comparación con Haystack y AutoGen. Evidencia: ejecutor único e invariantes | ADR-001 y ADR-002 |
| 4 | Memoria | 1:00 | Corto y largo plazo, qué se guarda y qué no | `docs/arquitectura_ep2.md` §4, ADR-003 |
| 5 | Planificación adaptativa | 1:00 | Grafo de estados y disparadores de replanificación | `docs/arquitectura_ep2.md` §3 |
| 6 | Demo en vivo | 3:30 | Actos 1 a 3 | `docs/guion_demo.md` |
| 7 | Métricas y KPIs | 0:45 | Evidencia medida frente a metas | `tests/TEST_EVIDENCE.md`, `evidence/` |
| 8 | Cierre | 0:30 | Conclusiones y aprendizajes | Redacción propia |

Tiempo de exposición: 1:00 + 1:00 + 1:15 + 1:00 + 1:00 + 3:30 + 0:45 + 0:30 = 10:00. Ajuste al ensayar.

## Diapositiva 7: datos para mostrar

| Indicador | Valor | Tipo |
|---|---|---|
| Pruebas automatizadas | Ver `tests/TEST_EVIDENCE.md` | Medido |
| Cobertura de `src/` | Ver `tests/TEST_EVIDENCE.md` | Medido |
| Escenarios adaptativos | 6 de 6 con y sin LLM real | Medido, en entorno controlado |
| Latencia de turnos con planificación y LLM real | Cerca de 2 a 7 s, sobre la meta de 2 s de KPI-01 | Medido |
| Latencia del bypass Código Rojo | Se muestra en el mensaje durante la demo | Medido en vivo |
| Exámenes suspendidos, de 22 % a menos de 13 % | Línea base y meta de EP1 | **Simulado, sin medición real** |
| Derivación correcta, de 68 % a más de 90 % | Línea base y meta de EP1 | **Simulado, sin medición real** |

No presente los KPIs de EP1 como resultados. El sistema no se probó con pacientes reales, y los escenarios demuestran comportamiento, no impacto.

## Preguntas probables

Prepare estas respuestas con sus propias palabras:

1. ¿Por qué el LLM no ejecuta las herramientas directamente?
2. ¿Qué pasa si el LLM propone un plan peligroso?
3. ¿Por qué SQLite y no memoria vectorial?
4. ¿Qué tan confiable es el umbral 0.89 del modelo semántico (y el 0.75 del modo léxico de respaldo)?
5. ¿Qué emergencias podría no detectar el guardrail? (`evidence/codigo_rojo_eval.txt`)
6. ¿Qué datos personales se guardan y dónde?
7. ¿Cómo usaron IA en el desarrollo?

## Cierre: conclusiones y reflexión (diapositivas 12 a 14 del .pptx)

- **Declaración de IA (diapositiva 12):** qué hizo Claude Code, qué hizo Claude y qué hice yo; Código Rojo, abstención y escrituras sin IA generativa.
- **Reflexión individual (diapositiva 13):** del mock al LLM real: 3 de 6 escenarios en la primera corrida, 7 de 16 respuestas con razonamiento visible en la corrida de EP2, 4 FN del RAG en 10 preguntas.
- **Conclusiones (diapositiva 14):** el agente termina la gestión con las decisiones críticas fuera del LLM; el LLM real reveló lo que el mock ocultaba; el siguiente paso es medir con observabilidad (EP3).
- **Justificación crítica en una frase:** se cambió flexibilidad por control porque un error de agendamiento se corrige y una emergencia no detectada no.

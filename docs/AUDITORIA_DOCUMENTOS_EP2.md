# Auditoría de documentos

Generado por `python scripts/auditar_documentos.py` (solo lectura: extrae texto con zipfile y xml, no modifica los archivos). Cifras obsoletas según `docs/CIFRAS_OBSOLETAS.json`; valor vigente de `docs/CIFRAS_VIGENTES.md`.

## Resumen

| Archivo | Párrafos | Imágenes | Marcadores pendientes | Cifras obsoletas |
|---|---:|---:|---:|---:|
| `Informe_Tecnico_EP2_SaludConecta.docx` | 145 | 3 | 2 | 3 |
| `Presentacion_EP2_SaludConecta.pptx` | 228 | 23 | 4 | 1 |

## Informe_Tecnico_EP2_SaludConecta.docx

### (a) Marcadores pendientes

| Ubicación | Marcador | Extracto (80 caracteres) |
|---|---|---|
| sección «8. Declaración de uso de inteligencia artificial» | `[Completar` | [Completar y validar por el equipo] |
| sección «9. Conclusiones y reflexiones individuales» | `[Sección a redactar` | [Sección a redactar por el equipo sin apoyo de IA, según la pauta de la EP2] |

### (b) Cifras obsoletas

| Ubicación | Valor | Extracto | Motivo | Valor vigente |
|---|---|---|---|---|
| sección «6. Evidencia de pruebas y validación» | 198 pruebas | pytest -v --cov=src aprueba 198 pruebas en 61 s con 90 % de cobertura de src/ (p | Total de pruebas de EP2 (192/198); hoy 324 aprobadas y 1 omitida | 324 / 1 |
| sección «6. Evidencia de pruebas y validación» | 90 % | rueba 198 pruebas en 61 s con 90 % de cobertura de src/ (planificador 99 %, graf | Cobertura de EP2 (90 %); hoy 92 % | 92 % |
| sección «7. Limitaciones conocidas» | 0,75 | éxicos de respaldo con umbral 0,75 y lo avisa en la interfaz. El conjunto de pru | Umbral 0,75 era el de EP2 (embeddings léxicos); el de e5-small es 0,89 (el léxico sigue en 0,75) | 0,89 |

### (c) Secciones que pide la pauta EP3 (presencia)

Presente = el título o el patrón aparece en el texto (o hay imágenes, para capturas); no indica si el contenido está completo: un marcador pendiente en esa sección aparece en (a).

| Sección | Presente |
|---|---|
| declaración de uso de IA | sí |
| reflexión individual | sí |
| referencias APA | sí |
| capturas o figuras | sí |

## Presentacion_EP2_SaludConecta.pptx

### (a) Marcadores pendientes

| Ubicación | Marcador | Extracto (80 caracteres) |
|---|---|---|
| diapositiva 12 | `[Redactar` | [Redactar por el equipo, sin apoyo de IA, según la pauta de la EP2] |
| diapositiva 12 | `[Conclusión` | [Conclusión 1: qué resolvió el agente para SaludConecta] |
| diapositiva 12 | `[Conclusión` | [Conclusión 2: qué aprendieron de la validación con LLM real] |
| diapositiva 12 | `[Conclusión` | [Conclusión 3: siguiente paso técnico] |

### (b) Cifras obsoletas

| Ubicación | Valor | Extracto | Motivo | Valor vigente |
|---|---|---|---|---|
| diapositiva 11 | 0,75 | , pasa al modo léxico (umbral 0,75) con aviso. | Umbral 0,75 era el de EP2 (embeddings léxicos); el de e5-small es 0,89 (el léxico sigue en 0,75) | 0,89 |

### (c) Secciones que pide la pauta EP3 (presencia)

Presente = el título o el patrón aparece en el texto (o hay imágenes, para capturas); no indica si el contenido está completo: un marcador pendiente en esa sección aparece en (a).

| Sección | Presente |
|---|---|
| declaración de uso de IA | sí |
| reflexión individual | no |
| referencias APA | no |
| capturas o figuras | sí |


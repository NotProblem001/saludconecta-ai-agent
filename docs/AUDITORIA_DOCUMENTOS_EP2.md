# Auditoría de documentos

Generado por `python scripts/auditar_documentos.py` (solo lectura: extrae texto con zipfile y xml, no modifica los archivos). Cifras obsoletas según `docs/CIFRAS_OBSOLETAS.json`; valor vigente de `docs/CIFRAS_VIGENTES.md`.

## Resumen

| Archivo | Párrafos | Imágenes | Marcadores pendientes | Cifras obsoletas |
|---|---:|---:|---:|---:|
| `Informe_Tecnico_EP2_SaludConecta.docx` | 145 | 3 | 0 | 1 |
| `Presentacion_EP2_SaludConecta.pptx` | 286 | 23 | 0 | 2 |

## Informe_Tecnico_EP2_SaludConecta.docx

### (a) Marcadores pendientes

Ninguno.

### (b) Cifras obsoletas

| Ubicación | Valor | Extracto | Motivo | Valor vigente |
|---|---|---|---|---|
| sección «7. Limitaciones conocidas» | 0,75 | s de respaldo, cuyo umbral es 0,75, y lo avisa en la interfaz. El conjunto de pr | Umbral 0,75 era el de EP2 (embeddings léxicos); el de e5-small es 0,89 (el léxico sigue en 0,75) | 0,89 |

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

Ninguno.

### (b) Cifras obsoletas

| Ubicación | Valor | Extracto | Motivo | Valor vigente |
|---|---|---|---|---|
| diapositiva 11 | 0,75 | , pasa al modo léxico (umbral 0,75) con aviso. | Umbral 0,75 era el de EP2 (embeddings léxicos); el de e5-small es 0,89 (el léxico sigue en 0,75) | 0,89 |
| diapositiva 13 | 7 / 16 | 7 / 16 | «7/16» de EP2: respuestas con razonamiento antes del parser (corrida anterior al arreglo del CoT) | 0 → 1 de 102 |

### (c) Secciones que pide la pauta EP3 (presencia)

Presente = el título o el patrón aparece en el texto (o hay imágenes, para capturas); no indica si el contenido está completo: un marcador pendiente en esa sección aparece en (a).

| Sección | Presente |
|---|---|
| declaración de uso de IA | sí |
| reflexión individual | sí |
| referencias APA | sí |
| capturas o figuras | sí |


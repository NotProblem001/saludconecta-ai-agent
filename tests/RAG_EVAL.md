# Evaluación del RAG: recuperación y abstención

Generado por `python scripts/evaluar_rag.py`. Conjunto: 16 preguntas cubiertas por el corpus y 10 fuera del corpus (debe abstenerse).
Responde bien = el fragmento top-1 supera el umbral y es la sección esperada. Se abstiene bien = ningún fragmento supera el umbral.

| Embeddings | Umbral | hit@1 | hit@3 | Responde bien | Se abstiene bien | Exactitud |
|---|---:|---:|---:|---:|---:|---:|
| Léxico de respaldo (hash) | 0.75 (actual) | 10/16 | 11/16 | 6/16 | 8/10 | 54% |
| Léxico de respaldo (hash) | 0.74 (calibrado) | 10/16 | 11/16 | 8/16 | 7/10 | 58% |
| Semántico local (paraphrase-multilingual-MiniLM-L12-v2) | 0.75 (actual) | 10/16 | 15/16 | 0/16 | 10/10 | 38% |
| Semántico local (paraphrase-multilingual-MiniLM-L12-v2) | 0.52 (calibrado) | 10/16 | 15/16 | 8/16 | 9/10 | 65% |

El umbral calibrado se elige sobre este mismo conjunto: es una cota optimista, no una medición sobre datos nuevos.

## Detalle: Léxico de respaldo (hash), umbral 0.74

| Consulta | Esperado | Top-1 | Similitud | Correcto |
|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.750 | **no** |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.736 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.817 | sí |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.765 | sí |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | 5. Examen: Tomografía Axial Computarizada (TA | 0.751 | sí |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | 6. Examen: Resonancia Magnética de Cerebro y  | 0.741 | sí |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | 7. Examen: Ecografía Abdominal y Renal (IMG-3 | 0.752 | sí |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.771 | sí |
| qué puedo comer los días antes de la colonoscopía | COL-402 | 9. Examen: Colonoscopía Total (COL-402) | 0.759 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | 10. Examen: Mamografía Bilateral y Ecografía  | 0.745 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | 11. Coberturas Previsionales, Modalidades de  | 0.701 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | 14. Reumatología (ESP-REUM-01) | 0.695 | **no** |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | 6. Examen: Resonancia Magnética de Cerebro y  | 0.744 | **no** |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | 5. Pediatría General (ESP-PED-01) | 0.703 | **no** |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | 5. Examen: Tomografía Axial Computarizada (TA | 0.697 | **no** |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | 12. Urología (ESP-UROL-01) | 0.702 | **no** |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | 42. Medicina Paliativa y Dolor (ESP-MED-PALIA | 0.696 | sí |
| preparación para un holter de presión de 24 horas | abstenerse |  | 0.717 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | 8. Ginecología y Obstetricia (ESP-GINEC-01) | 0.685 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | 12. Regla de Oro Institucional: Abstención Fá | 0.706 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | 11. Broncopulmonar / Neumología Adulto (ESP-B | 0.691 | sí |
| indicaciones previas para un PET-CT | abstenerse | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.700 | sí |
| ¿dónde puedo estacionar en la clínica? | abstenerse | 45. Genética Clínica (ESP-GENET-01) | 0.771 | **no** |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | 28. Oncología Médica (ESP-ONCO-01) | 0.753 | **no** |
| receta de pastel de choclo | abstenerse | 5. Examen: Tomografía Axial Computarizada (TA | 0.693 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse |  | 0.743 | **no** |

## Detalle: Semántico local (paraphrase-multilingual-MiniLM-L12-v2), umbral 0.52

| Consulta | Esperado | Top-1 | Similitud | Correcto |
|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.572 | sí |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | 27. Hematología Adulto (ESP-HEMAT-01) | 0.470 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | 12. Urología (ESP-UROL-01) | 0.638 | **no** |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.698 | sí |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | 6. Dermatología (ESP-DERM-01) | 0.462 | **no** |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | 41. Cirugía Máxilo-Facial (ESP-CIRUG-MAXIL) | 0.455 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | 5. Examen: Tomografía Axial Computarizada (TA | 0.725 | **no** |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.236 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | 9. Examen: Colonoscopía Total (COL-402) | 0.650 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | 10. Examen: Mamografía Bilateral y Ecografía  | 0.612 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | 11. Coberturas Previsionales, Modalidades de  | 0.443 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | 1. Cardiología Adulto (ESP-CARD-01) | 0.696 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | 18. Traumatología - Hombro y Codo (ESP-TRAUM- | 0.646 | **no** |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | 5. Pediatría General (ESP-PED-01) | 0.683 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | 6. Dermatología (ESP-DERM-01) | 0.642 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.522 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | 41. Cirugía Máxilo-Facial (ESP-CIRUG-MAXIL) | 0.386 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.477 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | 5. Examen: Tomografía Axial Computarizada (TA | 0.170 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | 4. Medicina General (ESP-MED-GEN) | 0.436 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | 6. Examen: Resonancia Magnética de Cerebro y  | 0.507 | sí |
| indicaciones previas para un PET-CT | abstenerse | 44. Medicina Nuclear (ESP-MED-NUCL) | 0.586 | **no** |
| ¿dónde puedo estacionar en la clínica? | abstenerse | 11. Coberturas Previsionales, Modalidades de  | 0.411 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | 1. Cardiología Adulto (ESP-CARD-01) | 0.452 | sí |
| receta de pastel de choclo | abstenerse | 9. Examen: Colonoscopía Total (COL-402) | 0.205 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | 2. Examen: Hemograma Completo, VHS y Proteína | 0.437 | sí |

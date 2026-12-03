# Evaluación del RAG: recuperación y abstención

Generado por `python scripts/evaluar_rag.py`. Conjunto: 26 preguntas (16 cubiertas por el corpus, 10 fuera del corpus).
Partición estratificada con semilla 2026: calibración 16 (10 responder, 6 abstenerse), prueba 10 (6 responder, 4 abstenerse).
El umbral se elige solo con calibración (más aciertos; ante empate, el más alto). Las métricas de prueba usan ese umbral.

Definiciones: responde bien = top-1 supera el umbral y es la sección esperada; abstiene bien = ningún fragmento supera el umbral;
FP fuera del corpus = responde una pregunta que debía abstenerse; FP sección errónea = responde con otra sección;
FN = se abstiene ante una pregunta cubierta por el corpus.
Configuración por defecto en src/config.py: intfloat/multilingual-e5-small, chunking 400 + título, umbral 0.89.

## Resultados en el conjunto de prueba

| Embeddings | Chunking | Umbral (calibrado) | Exactitud calibración | Responde bien | Abstiene bien | FP fuera del corpus | FP sección errónea | FN | Exactitud prueba |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Léxico de respaldo (hash) | original 1200 | 0.75 | 50% | 2/6 | 4/4 | 0 | 0 | 4 | 60% |
| Léxico de respaldo (hash) | 400 + título | 0.75 | 50% | 2/6 | 4/4 | 0 | 0 | 4 | 60% |
| paraphrase-multilingual-MiniLM-L12-v2 | original 1200 | 0.52 | 62% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| paraphrase-multilingual-MiniLM-L12-v2 | 400 + título | 0.51 | 81% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| paraphrase-multilingual-mpnet-base-v2 | original 1200 | 0.64 | 75% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| paraphrase-multilingual-mpnet-base-v2 | 400 + título | 0.65 | 75% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| intfloat/multilingual-e5-small | original 1200 | 0.88 | 88% | 3/6 | 4/4 | 0 | 0 | 3 | 70% |
| intfloat/multilingual-e5-small | 400 + título | 0.89 | 88% | 2/6 | 4/4 | 0 | 0 | 4 | 60% |

## Partición

| Consulta | Esperado | Partición |
|---|---|---|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración |
| indicaciones previas para un PET-CT | abstenerse | calibración |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba |
| receta de pastel de choclo | abstenerse | prueba |
| preparación para un holter de presión de 24 horas | abstenerse | prueba |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba |

## Detalle: paraphrase-multilingual-MiniLM-L12-v2, chunking original 1200, umbral 0.52

| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |
|---|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.572 | sí |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba | 27. Hematología Adulto (ESP-HEMAT-01) | 0.470 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración | 12. Urología (ESP-UROL-01) | 0.638 | **no** |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.698 | sí |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración | 6. Dermatología (ESP-DERM-01) | 0.462 | **no** |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba | 41. Cirugía Máxilo-Facial (ESP-CIRUG-MAXIL) | 0.455 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.725 | **no** |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.236 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.650 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración | 10. Examen: Mamografía Bilateral y Ecografía  | 0.612 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.443 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.696 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración | 18. Traumatología - Hombro y Codo (ESP-TRAUM- | 0.646 | **no** |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba | 5. Pediatría General (ESP-PED-01) | 0.683 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración | 6. Dermatología (ESP-DERM-01) | 0.642 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.522 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba | 41. Cirugía Máxilo-Facial (ESP-CIRUG-MAXIL) | 0.386 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | prueba | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.477 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.170 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba | 4. Medicina General (ESP-MED-GEN) | 0.436 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración | 6. Examen: Resonancia Magnética de Cerebro y  | 0.507 | sí |
| indicaciones previas para un PET-CT | abstenerse | calibración | 44. Medicina Nuclear (ESP-MED-NUCL) | 0.586 | **no** |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.411 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.452 | sí |
| receta de pastel de choclo | abstenerse | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.205 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración | 2. Examen: Hemograma Completo, VHS y Proteína | 0.437 | sí |

## Detalle: paraphrase-multilingual-MiniLM-L12-v2, chunking 400 + título, umbral 0.51

| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |
|---|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.631 | sí |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba | 27. Hematología Adulto (ESP-HEMAT-01) | 0.470 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.680 | sí |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.743 | sí |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.516 | sí |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.461 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración | 7. Examen: Ecografía Abdominal y Renal (IMG-3 | 0.654 | sí |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.259 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.643 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración | 10. Examen: Mamografía Bilateral y Ecografía  | 0.646 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.466 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.706 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración | 18. Traumatología - Hombro y Codo (ESP-TRAUM- | 0.646 | **no** |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba | 5. Pediatría General (ESP-PED-01) | 0.645 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración | 6. Dermatología (ESP-DERM-01) | 0.642 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.522 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba | 41. Cirugía Máxilo-Facial (ESP-CIRUG-MAXIL) | 0.386 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | prueba | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.510 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.235 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.474 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración | 6. Examen: Resonancia Magnética de Cerebro y  | 0.508 | sí |
| indicaciones previas para un PET-CT | abstenerse | calibración | 44. Medicina Nuclear (ESP-MED-NUCL) | 0.586 | **no** |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.440 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.455 | sí |
| receta de pastel de choclo | abstenerse | prueba | 5. Examen: Tomografía Axial Computarizada (TA | 0.271 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración | 2. Examen: Hemograma Completo, VHS y Proteína | 0.437 | sí |

## Detalle: paraphrase-multilingual-mpnet-base-v2, chunking original 1200, umbral 0.64

| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |
|---|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.655 | sí |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba | 27. Hematología Adulto (ESP-HEMAT-01) | 0.533 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.760 | sí |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.676 | sí |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración | 43. Mastología / Cirugía de Mama (ESP-MASTO-0 | 0.492 | **no** |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.575 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.794 | **no** |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.467 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.743 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración | 10. Examen: Mamografía Bilateral y Ecografía  | 0.691 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.554 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.644 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración | 20. Traumatología - Cadera y Pelvis (ESP-TRAU | 0.691 | **no** |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba | 5. Pediatría General (ESP-PED-01) | 0.670 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración | 6. Dermatología (ESP-DERM-01) | 0.668 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.720 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.555 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | prueba | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.454 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración | 12. Regla de Oro Institucional: Abstención Fá | 0.235 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.482 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración | 3. Neurología Adulto (ESP-NEURO-01) | 0.546 | sí |
| indicaciones previas para un PET-CT | abstenerse | calibración | 6. Examen: Resonancia Magnética de Cerebro y  | 0.548 | sí |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración | 35. Terapia Ocupacional (ESP-TERAP-OCUP) | 0.392 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.539 | sí |
| receta de pastel de choclo | abstenerse | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.279 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración | 2. Examen: Hemograma Completo, VHS y Proteína | 0.513 | sí |

## Detalle: paraphrase-multilingual-mpnet-base-v2, chunking 400 + título, umbral 0.65

| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |
|---|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.696 | sí |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba | 27. Hematología Adulto (ESP-HEMAT-01) | 0.533 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.807 | sí |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.660 | sí |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.537 | **no** |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.566 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.720 | **no** |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.467 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.748 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración | 10. Examen: Mamografía Bilateral y Ecografía  | 0.672 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.631 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.657 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración | 20. Traumatología - Cadera y Pelvis (ESP-TRAU | 0.691 | **no** |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba | 5. Pediatría General (ESP-PED-01) | 0.659 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración | 6. Dermatología (ESP-DERM-01) | 0.668 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.720 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.608 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | prueba | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.477 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración | 12. Regla de Oro Institucional: Abstención Fá | 0.283 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.558 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.566 | sí |
| indicaciones previas para un PET-CT | abstenerse | calibración | 6. Examen: Resonancia Magnética de Cerebro y  | 0.547 | sí |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración | 35. Terapia Ocupacional (ESP-TERAP-OCUP) | 0.392 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.570 | sí |
| receta de pastel de choclo | abstenerse | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.282 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración | 2. Examen: Hemograma Completo, VHS y Proteína | 0.513 | sí |

## Detalle: intfloat/multilingual-e5-small, chunking original 1200, umbral 0.88

| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |
|---|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.877 | **no** |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba | 2. Examen: Hemograma Completo, VHS y Proteína | 0.877 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.918 | sí |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.870 | **no** |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.898 | sí |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.848 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración | 7. Examen: Ecografía Abdominal y Renal (IMG-3 | 0.900 | sí |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.865 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.911 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración | 10. Examen: Mamografía Bilateral y Ecografía  | 0.889 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.882 | sí |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.893 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración | 2. Traumatología y Ortopedia - Columna (ESP-T | 0.910 | sí |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba | 5. Pediatría General (ESP-PED-01) | 0.899 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración | 6. Dermatología (ESP-DERM-01) | 0.893 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.897 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba | 10. Examen: Mamografía Bilateral y Ecografía  | 0.852 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | prueba | 2. Examen: Hemograma Completo, VHS y Proteína | 0.853 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración | 12. Regla de Oro Institucional: Abstención Fá | 0.781 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba | 4. Medicina General (ESP-MED-GEN) | 0.858 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración | 6. Examen: Resonancia Magnética de Cerebro y  | 0.866 | sí |
| indicaciones previas para un PET-CT | abstenerse | calibración | 6. Examen: Resonancia Magnética de Cerebro y  | 0.875 | sí |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración | 12. Regla de Oro Institucional: Abstención Fá | 0.840 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.846 | sí |
| receta de pastel de choclo | abstenerse | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.824 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración | 2. Traumatología y Ortopedia - Columna (ESP-T | 0.827 | sí |

## Detalle: intfloat/multilingual-e5-small, chunking 400 + título, umbral 0.89

| Consulta | Esperado | Partición | Top-1 | Similitud | Correcto |
|---|---|---|---|---:|:---:|
| ¿cuántas horas tengo que estar sin comer para el examen de colesterol? | LAB-001 | calibración | 1. Examen: Perfil Lipídico y Glicemia en Sang | 0.878 | **no** |
| me van a sacar sangre para un hemograma, ¿debo ir en ayunas? | LAB-002 | prueba | 2. Examen: Hemograma Completo, VHS y Proteína | 0.877 | **no** |
| cómo recojo la muestra de orina para el urocultivo | LAB-003 | calibración | 3. Examen: Orina Completa y Urocultivo (LAB-0 | 0.909 | sí |
| voy a hacerme la curva de glucosa, ¿cuánto rato me demoro? | LAB-004 | prueba | 4. Examen: Prueba de Tolerancia a la Glucosa  | 0.869 | **no** |
| tomo metformina y me van a hacer un scanner del abdomen con medio de contraste | IMG-102 | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.909 | sí |
| tengo marcapasos, ¿me puedo hacer una resonancia? | IMG-205 | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.869 | **no** |
| para la ecografía de riñones, ¿tengo que tomar agua antes? | IMG-301 | calibración | 7. Examen: Ecografía Abdominal y Renal (IMG-3 | 0.913 | sí |
| ¿necesito ir con alguien a la endoscopía? | EDA-401 | calibración | 8. Examen: Endoscopía Digestiva Alta - EDA (E | 0.864 | **no** |
| qué puedo comer los días antes de la colonoscopía | COL-402 | prueba | 9. Examen: Colonoscopía Total (COL-402) | 0.908 | sí |
| ¿puedo usar desodorante el día de la mamografía? | IMG-501 | calibración | 10. Examen: Mamografía Bilateral y Ecografía  | 0.894 | sí |
| ¿puedo pagar con bono Fonasa o con mi isapre? | Coberturas | prueba | 11. Coberturas Previsionales, Modalidades de  | 0.876 | **no** |
| ¿qué necesito llevar a la primera consulta con el cardiólogo? | ESP-CARD-01 | calibración | 1. Cardiología Adulto (ESP-CARD-01) | 0.892 | sí |
| me duele la espalda baja hace meses, ¿qué examen piden para el traumatólogo de columna? | ESP-TRAUM-COL | calibración | 2. Traumatología y Ortopedia - Columna (ESP-T | 0.911 | sí |
| qué tengo que llevar para el control del niño sano con el pediatra | ESP-PED-01 | prueba | 5. Pediatría General (ESP-PED-01) | 0.902 | sí |
| ¿me puedo echar crema con corticoides antes de ir al dermatólogo? | ESP-DERM-01 | calibración | 6. Dermatología (ESP-DERM-01) | 0.893 | sí |
| tengo acidez y reflujo hace años, ¿qué me piden para el gastroenterólogo? | ESP-GASTRO-01 | calibración | 7. Gastroenterología Adulto (ESP-GASTRO-01) | 0.897 | sí |
| ¿cómo me preparo para una densitometría ósea? | abstenerse | prueba | 7. Examen: Ecografía Abdominal y Renal (IMG-3 | 0.847 | sí |
| preparación para un holter de presión de 24 horas | abstenerse | prueba | 2. Examen: Hemograma Completo, VHS y Proteína | 0.853 | sí |
| ¿atienden los sábados en la sede de Providencia? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.782 | sí |
| ¿cuánto cuesta una consulta particular sin previsión? | abstenerse | prueba | 9. Oftalmología (ESP-OFTAL-01) | 0.846 | sí |
| ¿cómo me preparo para un electroencefalograma? | abstenerse | calibración | 3. Neurología Adulto (ESP-NEURO-01) | 0.866 | sí |
| indicaciones previas para un PET-CT | abstenerse | calibración | 5. Examen: Tomografía Axial Computarizada (TA | 0.877 | sí |
| ¿dónde puedo estacionar en la clínica? | abstenerse | calibración | 36. Psicología Clínica Adulto (ESP-PSIC-01) | 0.838 | sí |
| ¿cómo tramito una licencia médica electrónica? | abstenerse | calibración | 11. Coberturas Previsionales, Modalidades de  | 0.856 | sí |
| receta de pastel de choclo | abstenerse | prueba | 6. Examen: Resonancia Magnética de Cerebro y  | 0.825 | sí |
| ¿qué preparación requiere un test de esfuerzo en cinta? | abstenerse | calibración | 2. Traumatología y Ortopedia - Columna (ESP-T | 0.837 | sí |

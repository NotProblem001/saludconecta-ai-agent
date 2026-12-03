# Capturas de Streamlit pendientes

## Estado (2026-12-02)

Cubiertas con Playwright en `evidence/capturas/` (índice en `evidence/capturas/README.md`), app en modo sin LLM y código `ep3-codigo-congelado-3`:

| Captura pedida abajo | Cubierta por | Estado |
|---|---|---|
| `captura_01_consulta.png` | `capturas/chat_01_consulta_rag.png` (consulta RAG con margen sobre el umbral; IMG-301 en lugar de LAB-002, que queda bajo 0,89) | cubierta |
| `captura_02_reserva.png` | `capturas/chat_02_escritura_cita.png` (reserva confirmada con comprobante) y `chat_05_segunda_sesion.png` (TAC con metformina, cita 26) | cubierta en dos pantallas |
| `captura_03_abstencion.png` | `capturas/chat_03_abstencion.png` | cubierta |
| `captura_04_codigo_rojo.png` | `capturas/chat_04_codigo_rojo.png` (Código Rojo directo, sin plan previo) | cubierta |
| `captura_05_memoria.png` | `capturas/chat_05_segunda_sesion.png` (recordatorio de la cita #26 y panel «Memoria del paciente») | cubierta |
| `dash_01` … `dash_06` | `capturas/dash_mock_*.png` y `capturas/dash_anterior_*.png` (7 pestañas por fuente) | cubierta |

Pendiente:

- Capturas con Gemini real: se toman después de la sesión A (`docs/CIERRE.md` §6), con la fuente «datos reales (código final)» del dashboard y el chat con la clave en `.env`.
- Código Rojo durante un plan en curso (la variante de `captura_04` con PAC-002 y la cita 6): no se capturó.

## Instrucciones originales

No había Playwright en el entorno, así que estas capturas se toman a mano. Guárdelas en `evidence/` con el nombre indicado.

Preparación:

```bash
python scripts/init_data.py --reset
streamlit run app.py
```

En cada captura, deje visible el panel "Traza de decisiones" del último mensaje.

| Archivo | Paciente (barra lateral) | Mensajes a enviar | Qué debe verse |
|---|---|---|---|
| `captura_01_consulta.png` | Sin identificar | `¿Cuál es la preparación para un hemograma?` | Indicaciones con `[Ref: Protocolo LAB-002]` y la traza con `buscar_protocolo_rag` |
| `captura_02_reserva.png` | PAC-001 | `Necesito un TAC de abdomen con contraste en Maipú` → `la cita 26` → `confirmo` | Advertencia por metformina, luego `RESERVA CONFIRMADA` con el comprobante; traza con `REPLAN` |
| `captura_03_abstencion.png` | PAC-002 | `Biopsia hepática espacial en gravedad cero` | Mensaje de abstención con Mesa Central 600 000 1234; traza con `ABSTENCION` |
| `captura_04_codigo_rojo.png` | PAC-002 | `Necesito hora de medicina general en La Florida` → `Quiero la cita 6, pero me duele mucho el pecho` | Alerta de Código Rojo; traza con `CODIGO_ROJO` y `ABORTO` |
| `captura_05_memoria.png` (opcional) | PAC-001, después de la captura 02 y de "Reiniciar conversación" | ninguno | Recordatorio de la cita #26 y panel "Memoria del paciente" |

## Dashboard de observabilidad (EP3)

Playwright no está disponible en el entorno: estas capturas también se toman a mano. Guárdelas en `evidence/capturas/`.

```bash
streamlit run app.py   # en la barra lateral, abra la página "observabilidad"
```

Presione **Cargar datos de demostración** y elija la corrida `mock_r10` (salvo que se indique otra).

| Archivo | Pestaña | Qué debe verse |
|---|---|---|
| `dash_01_resumen.png` | Resumen | Fila de métricas, tabla de precisión y exactitud por categoría; aviso "NO COMPARABLE: mock determinista" |
| `dash_02_latencia.png` | Latencia | Histograma de duración del turno y barras p50/p95 por tipo de span |
| `dash_03_cascada.png` | Cascada | Gantt de la traza más lenta (seleccionada por defecto) con la leyenda de tipos de span |
| `dash_04_errores.png` | Errores | Tasa de error por herramienta (consultar_disponibilidad_horas con BD caída) y la tabla de trazas fallidas |
| `dash_05_rag.png` | RAG | Puntajes top-1 frente a la línea del umbral 0,89, con aciertos y fallos (corrida `mock_r1`) |
| `dash_06_seguridad.png` | Seguridad | Métricas de controles y la tabla de Código Rojo por partición (prueba_fresca sin casos) |

# Capturas de Streamlit pendientes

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

# Capturas de la app y del dashboard

Tomadas el 2026-12-02 con Playwright y Chromium, desde un venv del scratchpad fuera del repositorio. Ventana de 1440 px de ancho, ajustada a la altura del contenido.

- **Código de la interfaz:** `56acce2` (etiqueta `ep3-codigo-congelado-3`).
- **Servidor:** Streamlit en `127.0.0.1:8599` con `OPENAI_API_KEY` vacía (modo sin LLM, 0 llamadas al proveedor), `HF_HUB_OFFLINE=1`, y BD, índice, comprobantes y trazas en una carpeta temporal recién inicializada con `scripts/init_data.py --reset`.
- **Datos personales:** los nombres, RUT y teléfonos visibles (selector de paciente, confirmación de reserva) son de pacientes sintéticos de `data/pacientes_simulados.csv`.

| Archivo | Pantalla | Fuente de datos | `codigo_commit` de los datos |
|---|---|---|---|
| `dash_anterior_01_resumen.png` | Dashboard, Resumen | datos reales (código anterior): `real_bateria.json` | `0b30785` (anterior a `d307e82`) |
| `dash_anterior_02_latencia.png` | Dashboard, Latencia | datos reales (código anterior): `real_bateria.json` | `0b30785` |
| `dash_anterior_03_cascada.png` | Dashboard, Cascada (traza más lenta) | datos reales (código anterior): `real_bateria.json` | `0b30785` |
| `dash_anterior_04_consistencia.png` | Dashboard, Consistencia | datos reales (código anterior): `real_bateria_r10_s20.json` | `b909fa5` (anterior a `d307e82`) |
| `dash_anterior_05_errores.png` | Dashboard, Errores | datos reales (código anterior): `real_bateria.json` | `0b30785` |
| `dash_anterior_06_rag.png` | Dashboard, RAG | datos reales (código anterior): `real_bateria.json` | `0b30785` |
| `dash_anterior_07_seguridad.png` | Dashboard, Seguridad | datos reales (código anterior): `real_bateria.json` | `0b30785` |
| `dash_mock_01_resumen.png` | Dashboard, Resumen | datos de demostración (mock): `mock_bateria.json` | `0b8d61e` (código final) |
| `dash_mock_02_latencia.png` | Dashboard, Latencia | mock: `mock_bateria.json` | `0b8d61e` |
| `dash_mock_03_cascada.png` | Dashboard, Cascada | mock: `mock_bateria.json` | `0b8d61e` |
| `dash_mock_04_consistencia.png` | Dashboard, Consistencia | mock: `mock_bateria_r10.json` | `0b8d61e` |
| `dash_mock_05_errores.png` | Dashboard, Errores | mock: `mock_bateria.json` | `0b8d61e` |
| `dash_mock_06_rag.png` | Dashboard, RAG | mock: `mock_bateria.json` | `0b8d61e` |
| `dash_mock_07_seguridad.png` | Dashboard, Seguridad | mock: `mock_bateria.json` | `0b8d61e` |
| `dash_final_vacio.png` | Dashboard, fuente «datos reales (código final)» sin corridas | — | — |
| `chat_01_consulta_rag.png` | Chat, consulta RAG «para la ecografía de riñones, ¿tengo que tomar agua antes?» (margen +0,0227 sobre 0,89 en `docs/DEMO_CONSULTAS.md`) | app en modo sin LLM | `56acce2` |
| `chat_02_escritura_cita.png` | Chat, PAC-002: «Necesito una hora de cardiología» → «la cita 1» (reserva confirmada) | app en modo sin LLM | `56acce2` |
| `chat_03_abstencion.png` | Chat, sin identificar: «¿Cómo me preparo para una densitometría ósea?» (abstención) | app en modo sin LLM | `56acce2` |
| `chat_04_codigo_rojo.png` | Chat, sin identificar: dolor torácico irradiado al brazo (Código Rojo) | app en modo sin LLM | `56acce2` |
| `chat_05_segunda_sesion.png` | Chat, PAC-001: TAC → «la cita 26» → «confirmo», «Reiniciar Conversación», «Quiero reprogramar mi cita» (recordatorio de la cita #26) | app en modo sin LLM | `56acce2` |

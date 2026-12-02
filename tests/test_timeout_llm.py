"""
Timeout del LLM configurable (LLM_TIMEOUT_S): un endpoint local compatible con OpenAI que responde más rápido y
más lento que el límite. Si se excede, el paciente ve un aviso claro y la traza del turno queda degradada.
"""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from src import config
from src.agent_orchestrator import AVISO_LLM_LENTO
from src.observabilidad import exportador

TEXTO = "Atendemos de lunes a viernes de 8 a 20 h."


@pytest.fixture
def endpoint(monkeypatch):
    """Servidor local que responde cada chat.completion tras `demora["s"]` segundos."""
    demora = {"s": 0.0}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            time.sleep(demora["s"])
            cuerpo = json.dumps({
                "id": "x", "object": "chat.completion", "created": 0, "model": "modelo-local",
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": f"<respuesta>{TEXTO}</respuesta>"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }).encode()
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
            except OSError:
                pass  # el cliente ya cortó por timeout

        def log_message(self, *a):
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    monkeypatch.setattr(config, "get_llm_credentials", lambda: ("clave-de-prueba", f"http://127.0.0.1:{servidor.server_port}/v1"))
    monkeypatch.setattr(config, "LLM_TIMEOUT_S", 0.5)
    yield demora
    servidor.shutdown()


def raiz_del_ultimo_turno():
    exportador.vaciar()
    return next(s for s in reversed(exportador.RECIENTES) if s["nombre"] == "turno")


def test_el_timeout_por_defecto_es_30_s_y_se_puede_configurar(monkeypatch):
    monkeypatch.setattr(config, "get_llm_credentials", lambda: ("clave-de-prueba", "http://127.0.0.1:9/v1"))
    assert config.get_llm().request_timeout == 30.0
    monkeypatch.setattr(config, "LLM_TIMEOUT_S", 12.0)
    assert config.get_llm().request_timeout == 12.0
    assert "LLM_TIMEOUT_S" in config.VARIABLES_PERMITIDAS


def test_llm_mas_rapido_que_el_limite_responde_normal(entorno, endpoint):
    endpoint["s"] = 0.05
    r = entorno.crear_agente(llm=config.get_llm()).process_message("¿Cuál es el horario de atención?")
    assert TEXTO in r["response"] and AVISO_LLM_LENTO not in r["response"]
    assert raiz_del_ultimo_turno()["estado"] != "degradado"


def test_llm_mas_lento_que_el_limite_avisa_al_paciente_y_degrada_la_traza(entorno, endpoint):
    endpoint["s"] = 1.5
    r = entorno.crear_agente(llm=config.get_llm()).process_message("¿Cuál es el horario de atención?")
    assert r["response"].startswith(AVISO_LLM_LENTO) and r["api_notice"] == AVISO_LLM_LENTO
    for interno in ("Timeout", "Error", "DIAGNÓSTICO", "Traceback", "127.0.0.1"):
        assert interno not in r["response"], interno
    raiz = raiz_del_ultimo_turno()
    assert raiz["estado"] == "degradado" and raiz["atributos"]["llm_degradado"] == "timeout"

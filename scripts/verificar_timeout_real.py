"""
Verifica con el LLM real que con el timeout de la app (LLM_TIMEOUT_S, 30 s por defecto) las consultas simples no
terminan en timeout. Máximo 5 intentos HTTP, sin reintentos; si el proveedor informa la cuota diaria agotada se
detiene y el resto queda NO MEDIDO. No imprime mensajes de error del proveedor.

El JSON se reescribe después de cada consulta: si la corrida se corta, conserva lo medido.

Uso:
    python scripts/verificar_timeout_real.py [--salida RUTA]   → por defecto evidence/metricas/real_verificacion_timeout.json
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from langchain_core.messages import HumanMessage, SystemMessage

from src.version import version_codigo
from src import config
from src.observabilidad.llm import _codigo_cuota, _cuota_diaria, metadatos_llm_real
from src.prompts import SYSTEM_PROMPT_SALUDCONECTA, format_user_prompt

CONSULTAS = [
    "¿Cuál es el horario de atención?",
    "¿Qué preparación necesito para el perfil lipídico?",
    "¿Atienden los sábados?",
    "¿Puedo pagar con bono Fonasa?",
    "¿Dónde tienen cobertura?",
]


def escribir(salida: Path, llm, commit: str, filas: list) -> dict:
    intentos = sum(1 for f in filas if "latencia_ms" in f)
    medidas = [f for f in filas if f["estado"] in ("ok", "timeout")]
    resultado = {
        **metadatos_llm_real(llm), "fecha": datetime.now().isoformat(timespec="seconds"), "commit": commit, **version_codigo(),
        "timeout_s": llm.request_timeout, "intentos_http": intentos, "filas": filas,
        "consultas_planificadas": len(CONSULTAS), "consultas_completadas": len(medidas),
        "consultas_faltantes": len(CONSULTAS) - len(medidas),
        "timeouts": sum(f["estado"] == "timeout" for f in filas),
        "resultado": ("NO MEDIDO (cuota diaria)" if not medidas else
                      f"{sum(f['estado'] == 'ok' for f in medidas)}/{len(medidas)} sin timeout"),
    }
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
    return resultado


def main() -> None:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=RAIZ).stdout.strip()
    parser = argparse.ArgumentParser()
    parser.add_argument("--salida", default=str(RAIZ / "evidence" / "metricas" / "real_verificacion_timeout.json"))
    salida = Path(parser.parse_args().salida)
    if not config.llm_real_autorizado():
        print("NO MEDIDO: sin OPENAI_API_KEY en .env")
        return
    llm = config.get_llm(temperature=0.1, max_tokens=600)  # timeout = LLM_TIMEOUT_S, como la app
    filas, diaria = [], False
    for consulta in CONSULTAS:
        if diaria:
            filas.append({"consulta": consulta, "estado": "NO MEDIDO (cuota diaria)"})
            continue
        inicio = time.perf_counter()
        try:
            llm.invoke([SystemMessage(content=SYSTEM_PROMPT_SALUDCONECTA), HumanMessage(content=format_user_prompt(consulta))])
            estado = "ok"
        except Exception as e:
            diaria = _codigo_cuota(e) == 429 and _cuota_diaria(e)
            estado = "cuota_diaria" if diaria else ("timeout" if "Timeout" in type(e).__name__ else
                                                    f"error_{_codigo_cuota(e) or type(e).__name__}")
        filas.append({"consulta": consulta, "estado": estado, "latencia_ms": round((time.perf_counter() - inicio) * 1000, 1)})
        print(estado, filas[-1]["latencia_ms"])
        escribir(salida, llm, commit, filas)
    resultado = escribir(salida, llm, commit, filas)  # incluye las filas NO MEDIDO posteriores a la cuota diaria
    print(resultado["resultado"], "intentos:", resultado["intentos_http"])


if __name__ == "__main__":
    main()

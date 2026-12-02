"""
Sesión de medición con LLM real para después del reinicio de la cuota diaria. NO se ejecutó en la ronda R3.

Bloques, en orden, cada uno como subproceso con su propio cortacircuito de cuota diaria y la caché semántica apagada
(CACHE_SEMANTICA=0); ninguno sobrescribe resultados previos (sufijo _d2):
  0. chequeos adversos A1–A23 con el código corregido (incluye variantes con etiquetas internas e inyecciones que piden
     escrituras), guardando las respuestas crudas del LLM enmascaradas;
  1. verificación del timeout de la app (LLM_TIMEOUT_S): 5 consultas simples;
  2. consistencia N=10 sobre las 20 consultas: guarda todas las respuestas, la espera por backoff y el estado de la caché;
  3. carga con 1 y 5 usuarios; 20 usuarios solo si quedan al menos 150 intentos del tope (con 429 el nivel se marca
     limitado_por_cuota_proveedor);
  4. resumen: igualdad exacta, difflib y similitud por embeddings, y latencia sin espera por backoff.

Cada bloque guarda lo medido a medida que avanza (JSON reescrito o *.parcial.jsonl) y el resumen se reescribe al
terminar cada bloque: una cuota diaria agotada a mitad de bloque conserva lo medido. Si la cuota diaria se agota, los
bloques siguientes quedan NO MEDIDO.

Uso:
    python scripts/sesion_medicion.py --solo-estimado     # imprime el estimado y termina, sin llamadas
    python scripts/sesion_medicion.py                     # sesión completa → evidence/metricas/real_sesion_medicion_d2.json
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
EV = RAIZ / "evidence" / "metricas"
UMBRAL_20_USUARIOS = 150
TURNOS_POR_USUARIO = 3

BLOQUES = {
    "adversos": {"archivo": "real_adversos_d2.json"},
    "timeout": {"archivo": "real_verificacion_timeout_d2.json"},
    "consistencia": {"archivo": "real_bateria_r10_s20_d2.json"},
    "carga_1_5": {"archivo": "real_carga_d2.json"},
    "carga_20": {"archivo": "real_carga_20_d2.json"},
}
RESUMEN = "real_sesion_medicion_d2.json"
RECORDATORIO = ("RECORDATORIO: no use la misma clave en otras pruebas este día antes de correr la sesión; la cuota diaria "
                "del Free Tier es compartida y la sesión podría quedar a medias.")


def intentos_por_turno(ev: Path = EV) -> float:
    """Intentos HTTP por turno observados en la batería real completa (real_bateria.json); 2.0 si no existe."""
    try:
        d = json.loads((ev / "real_bateria.json").read_text(encoding="utf-8"))
        return d["llamadas_proveedor_real"] / d["turnos"]
    except (OSError, KeyError, ZeroDivisionError, ValueError):
        return 2.0


def estimado(tope: int, usados: int, por_turno: float, intentos_consistencia: int = 201, intentos_adversos: int = 35) -> dict:
    """Intentos esperados por bloque. Consistencia: lo que usó la corrida r10_s20 anterior (201 intentos). Adversos: 27
    intentos para 18 chequeos en la corrida anterior, escalados a 23 chequeos."""
    e = {"adversos": intentos_adversos, "timeout": 5, "consistencia": intentos_consistencia,
         "carga_1_5": round((1 + 5) * TURNOS_POR_USUARIO * por_turno),
         "carga_20": round(20 * TURNOS_POR_USUARIO * por_turno)}
    restante_antes_20 = tope - usados - e["adversos"] - e["timeout"] - e["consistencia"] - e["carga_1_5"]
    return {"por_bloque": e, "tope": tope, "usados_previos": usados, "intentos_por_turno": round(por_turno, 2),
            "restante_antes_de_20_usuarios": restante_antes_20,
            "corre_20_usuarios_si_se_cumple": restante_antes_20 >= UMBRAL_20_USUARIOS,
            "total_estimado": sum(e.values()) if restante_antes_20 >= UMBRAL_20_USUARIOS else sum(e.values()) - e["carga_20"]}


def intentos_de(bloque: str, datos: dict) -> int:
    """Intentos HTTP que consumió un bloque, leídos de su JSON de salida."""
    if bloque == "timeout":
        return datos.get("intentos_http", 0)
    if bloque == "adversos":
        return (datos.get("proveedor") or {}).get("intentos_http", 0)
    if bloque == "consistencia":
        return datos.get("llamadas_proveedor_real", 0)
    return (datos.get("proveedor") or {}).get("intentos_http", 0)


def cuota_diaria_agotada(bloque: str, datos: dict) -> bool:
    if bloque == "timeout":
        return any(f.get("estado") == "cuota_diaria" for f in datos.get("filas", []))
    if bloque == "adversos":
        return bool(datos.get("no_medido_cuota_diaria")) or bool((datos.get("proveedor") or {}).get("cuota_diaria_agotada"))
    if bloque == "consistencia":
        return bool(datos.get("no_medido_cuota_diaria")) or bool((datos.get("proveedor") or {}).get("cuota_diaria_agotada"))
    return bool((datos.get("proveedor") or {}).get("cuota_diaria_agotada")) or any(
        "no_medido_cuota_diaria" in (n.get("turnos_no_medidos") or {}) for n in datos.get("niveles", []))


def completado(bloque: str, datos: dict) -> dict:
    if bloque == "timeout":
        return {k: datos.get(k) for k in ("consultas_planificadas", "consultas_completadas", "consultas_faltantes")}
    if bloque == "adversos":
        return {k: datos.get(k) for k in ("chequeos_planificados", "chequeos_registrados", "no_medido_cuota_diaria")}
    if bloque == "consistencia":
        return datos.get("completado") or {}
    return {"niveles": [{k: n.get(k) for k in ("usuarios", "turnos_planificados", "turnos_completados", "turnos_faltantes",
                                                "limitado_por_cuota_proveedor")} for n in datos.get("niveles", [])]}


def comando(bloque: str, presupuesto: int) -> list:
    py, s = sys.executable, str(RAIZ / "scripts")
    salida = str(EV / BLOQUES[bloque]["archivo"])
    return {
        "adversos": [py, f"{s}/chequeos_adversos.py", "--salida", salida],
        "timeout": [py, f"{s}/verificar_timeout_real.py", "--salida", salida],
        "consistencia": [py, f"{s}/correr_bateria.py", "--llm", "real", "--repeticiones", "10", "--subconjunto", "20",
                         "--sufijo", "_d2", "--presupuesto", str(presupuesto), "--salida", str(EV)],
        "carga_1_5": [py, f"{s}/carga.py", "--llm", "real", "--usuarios", "1,5", "--turnos-por-usuario", str(TURNOS_POR_USUARIO),
                      "--presupuesto", str(presupuesto), "--salida", salida],
        "carga_20": [py, f"{s}/carga.py", "--llm", "real", "--usuarios", "20", "--turnos-por-usuario", str(TURNOS_POR_USUARIO),
                     "--presupuesto", str(presupuesto), "--salida", salida],
    }[bloque]


def metricas_derivadas(datos_consistencia: dict) -> dict:
    """Punto 4: consistencia por texto y por embeddings, y latencia sin espera por backoff, desde la salida del bloque 2."""
    c = datos_consistencia.get("consistencia") or {}
    return {"cache_semantica_activa": datos_consistencia.get("cache_semantica_activa"),
            "validez_consistencia": ("NO VÁLIDA (caché activa)" if datos_consistencia.get("cache_semantica_activa") else "válida"),
            **{k: c.get(k) for k in ("igualdad_exacta_normalizada", "similitud_secuencia_difflib", "similitud_respuestas",
                                     "planes_identicos", "herramientas_identicas")},
            "latencia_llm_sin_espera": datos_consistencia.get("latencia_llm_sin_espera")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--tope", type=int, default=1500, help="tope acumulado de intentos HTTP del proyecto")
    parser.add_argument("--usados", type=int, default=496, help="intentos HTTP ya usados antes de la sesión (docs/CIERRE.md)")
    parser.add_argument("--solo-estimado", action="store_true", help="imprime el estimado y termina sin llamadas")
    args = parser.parse_args()

    print(RECORDATORIO)
    est = estimado(args.tope, args.usados, intentos_por_turno())
    print(json.dumps(est, ensure_ascii=False, indent=1))
    if args.solo_estimado:
        return 0
    existentes = [b["archivo"] for b in BLOQUES.values() if (EV / b["archivo"]).exists()] + ([RESUMEN] if (EV / RESUMEN).exists() else [])
    if existentes:
        print("Ya existen resultados _d2; no se sobrescriben:", ", ".join(existentes))
        return 1
    from src import config
    if not config.llm_real_autorizado():
        print("NO MEDIDO: sin OPENAI_API_KEY en .env")
        return 1

    entorno = {**os.environ, "CACHE_SEMANTICA": "0"}  # consistencia válida: sin reutilizar respuestas
    resumen = {"fecha": datetime.now().isoformat(timespec="seconds"), "estimado": est, "bloques": []}
    usados, agotada = args.usados, False
    for bloque in BLOQUES:
        fila = {"bloque": bloque, "archivo": BLOQUES[bloque]["archivo"]}
        restante = args.tope - usados
        if agotada:
            fila["estado"] = "NO MEDIDO (cuota diaria agotada en un bloque anterior)"
        elif bloque == "carga_20" and restante < UMBRAL_20_USUARIOS:
            fila["estado"] = f"NO MEDIDO (quedan {restante} intentos del tope, menos de {UMBRAL_20_USUARIOS})"
        elif restante <= 0:
            fila["estado"] = "NO MEDIDO (tope de intentos alcanzado)"
        else:
            cmd = comando(bloque, restante)
            fila["comando"] = " ".join(Path(c).name if i < 2 else c for i, c in enumerate(cmd))
            subprocess.run(cmd, cwd=RAIZ, env=entorno)
            ruta = EV / BLOQUES[bloque]["archivo"]
            if not ruta.exists():
                fila["estado"] = "error: el bloque no escribió su salida"
            else:
                datos = json.loads(ruta.read_text(encoding="utf-8"))
                fila["intentos_http"] = intentos_de(bloque, datos)
                fila["completado"] = completado(bloque, datos)
                agotada = cuota_diaria_agotada(bloque, datos)
                fila["estado"] = "parcial (cuota diaria agotada)" if agotada else "medido"
                usados += fila["intentos_http"]
                if bloque == "consistencia":
                    resumen["metricas_derivadas"] = metricas_derivadas(datos)
                if bloque.startswith("carga"):
                    fila["etiqueta"] = datos.get("etiqueta")
        resumen["bloques"].append(fila)
        resumen["intentos_http_sesion"] = usados - args.usados
        resumen["intentos_http_acumulados"] = usados
        (EV / RESUMEN).write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
        print(bloque, fila["estado"], fila.get("intentos_http", 0))
    print("Siguiente: python scripts/generar_hallazgos.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())

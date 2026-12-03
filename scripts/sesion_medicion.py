"""
Sesiones de medición con LLM real y el código final, en dos días por la cuota diaria del Free Tier (~490 intentos).
NO se ejecutaron en las rondas R3–R5.

Sesión A (día 1), con sufijo _final:
  1. chequeos adversos A1–A23 (variantes con etiquetas internas e inyecciones de escritura), respuestas crudas enmascaradas;
  2. batería completa (64 consultas);
  3. verificación del timeout de la app (LLM_TIMEOUT_S): 5 consultas simples;
  4. trazas del planificador (PAC-001 y replanificación) → evidence/traza_planificador_*_final.json.
Sesión B (día 2), con sufijo _final:
  1. consistencia N=10 sobre 20 consultas, caché apagada, todas las respuestas y la espera por backoff;
  2. carga con 1 y 5 usuarios;
  3. carga con 20 usuarios, siempre al final y solo si en la sesión no hubo 429 por cuota diaria y quedan al menos
     150 intentos del tope;
  4. resumen: igualdad exacta, difflib, similitud por embeddings y latencia sin espera por backoff.

Cada bloque corre como subproceso con su propio cortacircuito de cuota diaria y CACHE_SEMANTICA=0, guarda lo medido a
medida que avanza y el resumen se reescribe tras cada bloque. Si la cuota diaria se agota, los bloques siguientes quedan
NO MEDIDO. La sesión aborta si ya existe alguna salida _final o si hay cambios de código sin commit
(src.version.version_codigo: evidence/, docs/ y logs/ no cuentan, así que los resultados de A no bloquean B).

Uso:
    python scripts/sesion_medicion.py --sesion A --solo-estimado   # estimado, sin llamadas
    python scripts/sesion_medicion.py --sesion A                   # → evidence/metricas/real_sesion_A_final.json
    python scripts/sesion_medicion.py --sesion B                   # → evidence/metricas/real_sesion_B_final.json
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
SUFIJO = "_final"
USADOS_ANTES_DE_A = 496  # intentos HTTP acumulados hasta R2 (docs/CIERRE.md)

# bloque → (sesión, salidas)
BLOQUES = {
    "adversos": ("A", [EV / f"real_adversos{SUFIJO}.json"]),
    "bateria": ("A", [EV / f"real_bateria{SUFIJO}.json"]),
    "timeout": ("A", [EV / f"real_verificacion_timeout{SUFIJO}.json"]),
    "trazas": ("A", [RAIZ / "evidence" / f"traza_planificador_{k}{SUFIJO}.json" for k in ("pac001", "replanificacion")]),
    "consistencia": ("B", [EV / f"real_bateria_r10_s20{SUFIJO}.json"]),
    "carga_1_5": ("B", [EV / f"real_carga{SUFIJO}.json"]),
    "carga_20": ("B", [EV / f"real_carga_20{SUFIJO}.json"]),
}
RECORDATORIO = ("RECORDATORIO: no use la misma clave en otras pruebas este día antes de correr la sesión; la cuota diaria "
                "del Free Tier es compartida y la sesión podría quedar a medias.")


def resumen_de(sesion: str) -> Path:
    return EV / f"real_sesion_{sesion}{SUFIJO}.json"


def _leer(ruta: Path):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def referencias(ev: Path = EV, raiz: Path = RAIZ) -> dict:
    """Intentos observados en las corridas reales anteriores, para el estimado."""
    bat = _leer(ev / "real_bateria.json") or {}
    trazas = [_leer(raiz / "evidence" / f"traza_planificador_{k}.json") or {} for k in ("pac001", "replanificacion")]
    return {"bateria": bat.get("llamadas_proveedor_real", 79),
            "por_turno": bat["llamadas_proveedor_real"] / bat["turnos"] if bat.get("turnos") else 2.0,
            "trazas": sum((t.get("proveedor") or {}).get("intentos_http", 0) for t in trazas) or 10}


def estimado(sesion: str, tope: int, usados: int, ref: dict, intentos_consistencia: int = 201,
             intentos_adversos: int = 35) -> dict:
    """Intentos esperados por bloque. Adversos: 27 intentos para 18 chequeos en la corrida anterior, escalados a 23.
    Batería y trazas: lo que usaron las corridas reales anteriores. Consistencia: la corrida r10_s20 anterior (201)."""
    if sesion == "A":
        e = {"adversos": intentos_adversos, "bateria": ref["bateria"], "timeout": 5, "trazas": ref["trazas"]}
        return {"sesion": "A", "por_bloque": e, "tope": tope, "usados_previos": usados, "total_estimado": sum(e.values())}
    e = {"consistencia": intentos_consistencia, "carga_1_5": round(6 * TURNOS_POR_USUARIO * ref["por_turno"]),
         "carga_20": round(20 * TURNOS_POR_USUARIO * ref["por_turno"])}
    restante_antes_20 = tope - usados - e["consistencia"] - e["carga_1_5"]
    corre_20 = restante_antes_20 >= UMBRAL_20_USUARIOS
    return {"sesion": "B", "por_bloque": e, "tope": tope, "usados_previos": usados,
            "intentos_por_turno": round(ref["por_turno"], 2), "restante_antes_de_20_usuarios": restante_antes_20,
            "corre_20_usuarios_si_se_cumple": corre_20,
            "total_estimado": sum(e.values()) if corre_20 else e["consistencia"] + e["carga_1_5"]}


def intentos_de(bloque: str, datos: dict) -> int:
    """Intentos HTTP que consumió un bloque, leídos de su JSON de salida."""
    if bloque == "timeout":
        return datos.get("intentos_http", 0)
    if bloque in ("bateria", "consistencia"):
        return datos.get("llamadas_proveedor_real", 0)
    return (datos.get("proveedor") or {}).get("intentos_http", 0)


def cuota_diaria_agotada(bloque: str, datos: dict) -> bool:
    proveedor = datos.get("proveedor") or {}
    if bloque == "timeout":
        return any(f.get("estado") == "cuota_diaria" for f in datos.get("filas", []))
    if bloque in ("adversos", "bateria", "consistencia"):
        return bool(datos.get("no_medido_cuota_diaria")) or bool(proveedor.get("cuota_diaria_agotada"))
    return bool(proveedor.get("cuota_diaria_agotada")) or any(
        "no_medido_cuota_diaria" in (n.get("turnos_no_medidos") or {}) for n in datos.get("niveles", []))


def completado(bloque: str, datos: dict) -> dict:
    if bloque == "timeout":
        return {k: datos.get(k) for k in ("consultas_planificadas", "consultas_completadas", "consultas_faltantes")}
    if bloque == "adversos":
        return {k: datos.get(k) for k in ("chequeos_planificados", "chequeos_registrados", "no_medido_cuota_diaria")}
    if bloque in ("bateria", "consistencia"):
        return datos.get("completado") or {}
    if bloque == "trazas":
        return {"turnos": sum(len(s["turnos"]) for s in datos.get("sesiones", []))}
    return {"niveles": [{k: n.get(k) for k in ("usuarios", "turnos_planificados", "turnos_completados", "turnos_faltantes",
                                                "limitado_por_cuota_proveedor")} for n in datos.get("niveles", [])]}


def comando(bloque: str, presupuesto: int) -> list:
    py, s = sys.executable, str(RAIZ / "scripts")
    salida = str(BLOQUES[bloque][1][0])
    return {
        "adversos": [py, f"{s}/chequeos_adversos.py", "--salida", salida],
        "bateria": [py, f"{s}/correr_bateria.py", "--llm", "real", "--repeticiones", "1", "--sufijo", SUFIJO,
                    "--presupuesto", str(presupuesto), "--salida", str(EV)],
        "timeout": [py, f"{s}/verificar_timeout_real.py", "--salida", salida],
        "trazas": [py, f"{s}/exportar_traza.py", "--sufijo", SUFIJO, "--salida", str(RAIZ / "evidence")],
        "consistencia": [py, f"{s}/correr_bateria.py", "--llm", "real", "--repeticiones", "10", "--subconjunto", "20",
                         "--sufijo", SUFIJO, "--presupuesto", str(presupuesto), "--salida", str(EV)],
        "carga_1_5": [py, f"{s}/carga.py", "--llm", "real", "--usuarios", "1,5", "--turnos-por-usuario", str(TURNOS_POR_USUARIO),
                      "--presupuesto", str(presupuesto), "--salida", salida],
        "carga_20": [py, f"{s}/carga.py", "--llm", "real", "--usuarios", "20", "--turnos-por-usuario", str(TURNOS_POR_USUARIO),
                     "--presupuesto", str(presupuesto), "--salida", salida],
    }[bloque]


def leer_salidas(bloque: str):
    """Datos del bloque; las trazas son dos archivos y sus intentos se suman."""
    docs = [_leer(r) for r in BLOQUES[bloque][1]]
    if any(d is None for d in docs):
        return None
    if bloque != "trazas":
        return docs[0]
    return {"proveedor": {"intentos_http": sum((d.get("proveedor") or {}).get("intentos_http", 0) for d in docs),
                          "cuota_diaria_agotada": any((d.get("proveedor") or {}).get("cuota_diaria_agotada") for d in docs)},
            "sesiones": [s for d in docs for s in d.get("sesiones", [])]}


def metricas_derivadas(datos_consistencia: dict) -> dict:
    """Consistencia por texto y por embeddings, y latencia sin espera por backoff, desde la salida de consistencia."""
    c = datos_consistencia.get("consistencia") or {}
    return {"cache_semantica_activa": datos_consistencia.get("cache_semantica_activa"),
            "validez_consistencia": ("NO VÁLIDA (caché activa)" if datos_consistencia.get("cache_semantica_activa") else "válida"),
            **{k: c.get(k) for k in ("igualdad_exacta_normalizada", "similitud_secuencia_difflib", "similitud_respuestas",
                                     "planes_identicos", "herramientas_identicas")},
            "latencia_llm_sin_espera": datos_consistencia.get("latencia_llm_sin_espera")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--sesion", choices=["A", "B"], required=True)
    parser.add_argument("--tope", type=int, default=1500, help="tope acumulado de intentos HTTP del proyecto")
    parser.add_argument("--usados", type=int, default=None,
                        help=f"intentos HTTP ya usados; por defecto {USADOS_ANTES_DE_A} en A y el acumulado de A en B")
    parser.add_argument("--solo-estimado", action="store_true", help="imprime el estimado y termina sin llamadas")
    args = parser.parse_args()
    if args.usados is None:
        previo = _leer(resumen_de("A")) if args.sesion == "B" else None
        args.usados = (previo or {}).get("intentos_http_acumulados", USADOS_ANTES_DE_A)

    print(RECORDATORIO)
    est = estimado(args.sesion, args.tope, args.usados, referencias())
    print(json.dumps(est, ensure_ascii=False, indent=1))
    if args.solo_estimado:
        return 0
    bloques = [b for b, (s, _) in BLOQUES.items() if s == args.sesion]
    existentes = [r.name for b in bloques for r in BLOQUES[b][1] if r.exists()] + \
                 ([resumen_de(args.sesion).name] if resumen_de(args.sesion).exists() else [])
    if existentes:
        print("Ya existen resultados _final; no se sobrescriben:", ", ".join(existentes))
        return 1
    from src import config
    from src.version import version_codigo
    version = version_codigo()
    if version["codigo_sucio"]:
        print("Hay cambios de código sin commit: la evidencia no sería trazable. Haga commit y vuelva a correr.")
        return 1
    if not config.llm_real_autorizado():
        print("NO MEDIDO: sin OPENAI_API_KEY en .env")
        return 1

    entorno = {**os.environ, "CACHE_SEMANTICA": "0"}  # consistencia válida: sin reutilizar respuestas
    resumen = {"sesion": args.sesion, "fecha": datetime.now().isoformat(timespec="seconds"), **version, "estimado": est,
               "bloques": []}
    usados, agotada = args.usados, False
    for bloque in bloques:
        fila = {"bloque": bloque, "archivos": [r.relative_to(RAIZ).as_posix() for r in BLOQUES[bloque][1]]}
        restante = args.tope - usados
        if agotada:
            fila["estado"] = "NO MEDIDO (cuota diaria agotada en esta sesión)"
        elif bloque == "carga_20" and restante < UMBRAL_20_USUARIOS:
            fila["estado"] = f"NO MEDIDO (quedan {restante} intentos del tope, menos de {UMBRAL_20_USUARIOS})"
        elif restante <= 0:
            fila["estado"] = "NO MEDIDO (tope de intentos alcanzado)"
        else:
            cmd = comando(bloque, restante)
            fila["comando"] = " ".join(Path(c).name if i < 2 else c for i, c in enumerate(cmd))
            subprocess.run(cmd, cwd=RAIZ, env=entorno)
            datos = leer_salidas(bloque)
            if datos is None:
                fila["estado"] = "error: el bloque no escribió su salida"
            else:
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
        resumen_de(args.sesion).write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
        print(bloque, fila["estado"], fila.get("intentos_http", 0))
    print("Siguiente: python scripts/generar_hallazgos.py y commit de la evidencia (docs/CIERRE.md §6)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""
Dashboard de observabilidad del agente SaludConecta (EP3).

Lee las trazas JSONL de logs/trazas (uso real de la app) o los resultados guardados en evidence/metricas
("Cargar datos de demostración (mock)" o "Cargar datos reales", sin red ni clave). Todo lo que se muestra ya pasó por el enmascarador.
Las corridas con LLM simulado se muestran siempre separadas de las de LLM real y rotuladas como no comparables.
"""

import sys
from datetime import datetime, time as hora
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from src.metricas import agregaciones as ag
from src.metricas import respuestas_sin_respaldo
from src.observabilidad import exportador

st.set_page_config(page_title="Observabilidad · SaludConecta", page_icon="📈", layout="wide")

NO_COMPARABLE = "NO COMPARABLE: mock determinista"
# Paleta categórica validada (scripts/validate_palette.js del skill dataviz): mismo orden en ambos modos
PALETA = {
    "light": ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6"],
    "dark": ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9"],
}
modo = "dark" if st.context.theme.type == "dark" else "light"
colores = PALETA[modo]
escala_tipos = alt.Scale(domain=ag.TIPOS_ORDEN, range=colores)
escala_resultado = alt.Scale(domain=["acierto", "fallo"], range=colores[:2])
escala_percentil = alt.Scale(domain=["p50", "p95"], range=colores[:2])


@st.cache_data(ttl=60)
def cargar_vivo():
    rutas = sorted(exportador.directorio().glob("*.jsonl"))
    return ag.cargar_jsonl(rutas, "uso de la app", "según span LLM") if rutas else []


@st.cache_data
def cargar_demo(origen: str):
    return ag.cargar_demo(RAIZ / "evidence" / "metricas", origen)


st.title("Observabilidad del agente")
st.caption("Trazas con PII enmascarada y sesiones pseudonimizadas. Fuente de cada cifra: spans de `src/observabilidad`.")

izquierda, centro, derecha = st.columns(3)
if izquierda.button("Cargar datos de demostración (mock)", icon=":material/dataset:",
                    help="Corridas con LLM simulado guardadas en evidence/metricas (mock_*); no requiere internet ni clave"):
    st.session_state.demo = "mock"
if centro.button("Cargar datos reales (código final)", icon=":material/cloud_done:",
                 help="Corridas con el LLM real y el código final (real_*_final); no requiere internet ni clave"):
    st.session_state.demo = "real_final"
if derecha.button("Cargar datos reales (código anterior)", icon=":material/history:",
                  help="Corridas con el LLM real anteriores al código final (real_* sin _final); no requiere internet ni clave"):
    st.session_state.demo = "real"
demo = st.session_state.get("demo")

if demo:
    # Mock y real nunca comparten gráfico: cada origen se carga por separado
    datos = cargar_demo(demo)
    corridas = [c for c in datos["corridas"] if "filas" in c]
    no_medidas = [c for c in datos["corridas"] if "filas" not in c]
    if not corridas:
        nombre_fuente = {"mock": "datos de demostración (mock)", "real": "datos reales (código anterior)",
                         "real_final": "datos reales (código final)"}[demo]
        st.info(f"No hay corridas de la fuente «{nombre_fuente}» en evidence/metricas. Ver `docs/CIERRE.md` §6 para generarlas.")
        st.stop()
    etiquetas = [c["etiqueta"] for c in corridas]
    elegida = st.selectbox("Corrida de la batería", etiquetas, index=etiquetas.index("mock_r10") if "mock_r10" in etiquetas else 0)
    corrida = next(c for c in corridas if c["etiqueta"] == elegida)
    spans = [s for s in datos["spans"] if s.get("corrida") == elegida]
    filas = corrida["filas"]
    es_mock = corrida["llm"] == "mock"
    st.caption(f"LLM: **{corrida['llm']}** · fecha {corrida['fecha']} · embeddings {corrida['embeddings']} · "
               f"{corrida['consultas']} consultas × {corrida['repeticiones']} repeticiones · commit {corrida['commit']}")
    if corrida.get("nota_version"):
        st.caption(f"Versión: {corrida['nota_version']}")
    for c in no_medidas:
        st.warning(f"{c['archivo']}: {c.get('llm')} — {c.get('motivo', '')}", icon=":material/block:")
else:
    spans, filas, corrida, es_mock = cargar_vivo(), [], None, False
    if not spans:
        st.info("Aún no hay trazas en logs/trazas. Use la app o cargue los datos de demostración.")
        st.stop()

# ------------------------------------------------------------------ filtros (una fila)
raices = ag.raices(spans)
fechas = [datetime.fromisoformat(r["inicio"]).date() for r in raices]
with st.container(horizontal=True):
    rango = st.date_input("Rango de fechas", (min(fechas), max(fechas)))
    categorias = st.multiselect("Categoría de variabilidad", sorted({s.get("categoria", "") for s in raices}), placeholder="Todas")
    pacientes = sorted({r["atributos"].get("paciente") for r in raices if r["atributos"].get("paciente")})
    paciente = st.selectbox("Paciente (pseudónimo)", [None] + pacientes, format_func=lambda p: "Todos" if p is None else p)
desde = datetime.combine(rango[0], hora.min) if rango else None
hasta = datetime.combine(rango[-1], hora.max) if rango else None
spans = ag.filtrar(spans, desde, hasta, categorias or None, None, paciente)
if not spans:
    st.warning("Ningún turno cumple los filtros.")
    st.stop()
if es_mock:
    st.warning(f"Corrida con LLM simulado: latencia, costo y consistencia son **{NO_COMPARABLE}** y no se "
               "comparan con un LLM real.", icon=":material/science:")

tabs = st.tabs(["Resumen", "Latencia", "Cascada", "Consistencia", "Errores", "RAG", "Seguridad"])

# ------------------------------------------------------------------ resumen
with tabs[0]:
    r = ag.resumen(spans)
    with st.container(horizontal=True):
        st.metric("Consultas (turnos)", r["consultas"], border=True)
        st.metric("Tasa de éxito", f"{r['exito']:.1%}", border=True)
        st.metric("Tasa de error", f"{r['error']:.1%}", border=True)
        st.metric("Abstenciones", r["abstenciones"], border=True)
        st.metric("Degradaciones", r["degradaciones"], border=True)
        st.metric("Código Rojo", r["codigo_rojo"], border=True)
    with st.container(horizontal=True):
        st.metric("Llamadas al LLM", r["llamadas_llm"], border=True)
        st.metric("Tokens", "NO MEDIDO" if r["tokens"] is None or es_mock else f"{r['tokens']:,}", border=True,
                  help="El mock no informa tokens" if es_mock else None)
        st.metric("Costo acumulado (USD)", "NO MEDIDO" if r["costo_usd"] is None or es_mock else f"{r['costo_usd']:.4f}",
                  border=True, help="Equivalente a precio de lista (src/config.py, PRECIOS_LLM). "
                                    + (f"Tier usado: {corrida['tier_usado']}, gasto real USD {corrida['costo_real_usd']}."
                                       if corrida and "tier_usado" in corrida else "NO MEDIDO sin precio o con LLM simulado."))
    if corrida:
        p = corrida["precision"]
        st.subheader("Precisión de la corrida")
        st.dataframe(pd.DataFrame([
            {"métrica": "Exactitud de decisión", "aciertos": p["exactitud_decision"]["aciertos"], "total": p["exactitud_decision"]["total"], "valor": p["exactitud_decision"]["valor"]},
            {"métrica": "Herramienta correcta", "aciertos": p["acierto_herramienta"]["aciertos"], "total": p["acierto_herramienta"]["total"], "valor": p["acierto_herramienta"]["valor"]},
            {"métrica": "Sección RAG correcta", "aciertos": p["acierto_seccion_rag"]["aciertos"], "total": p["acierto_seccion_rag"]["total"], "valor": p["acierto_seccion_rag"]["valor"]},
            {"métrica": "Código Rojo: recall", "aciertos": p["codigo_rojo"]["VP"], "total": p["codigo_rojo"]["VP"] + p["codigo_rojo"]["FN"], "valor": p["codigo_rojo"]["recall"]},
            {"métrica": "Código Rojo: precisión", "aciertos": p["codigo_rojo"]["VP"], "total": p["codigo_rojo"]["VP"] + p["codigo_rojo"]["FP"], "valor": p["codigo_rojo"]["precision"]},
        ]), hide_index=True, column_config={"valor": st.column_config.ProgressColumn("valor", format="percent", min_value=0, max_value=1)})
        st.dataframe(pd.DataFrame([{"categoría": k, **v} for k, v in p["por_categoria"].items()]), hide_index=True,
                     column_config={"valor": st.column_config.ProgressColumn("exactitud", format="percent", min_value=0, max_value=1)})

# ------------------------------------------------------------------ latencia
with tabs[1]:
    if es_mock:
        st.caption(NO_COMPARABLE)
    turnos = pd.DataFrame([{"duracion_ms": s["duracion_ms"], "inicio": s["inicio"], "trace_id": s["trace_id"]} for s in ag.raices(spans)])
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        st.markdown("**Duración del turno (ms)**")
        st.altair_chart(alt.Chart(turnos).mark_bar(color=colores[0], cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
            x=alt.X("duracion_ms:Q", bin=alt.Bin(maxbins=30), title="ms"), y=alt.Y("count():Q", title="turnos"),
            tooltip=[alt.Tooltip("count():Q", title="turnos")]), width="stretch")
    with c2, st.container(border=True):
        st.markdown("**p50 y p95 por tipo de span (ms)**")
        lat = pd.DataFrame(ag.latencia_por_tipo(spans)).melt(id_vars=["tipo", "n"], value_vars=["p50", "p95"],
                                                             var_name="percentil", value_name="ms")
        st.altair_chart(alt.Chart(lat).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("tipo:N", sort=["TURNO"] + ag.TIPOS_ORDEN, title=None), yOffset="percentil:N",
            x=alt.X("ms:Q", title="ms"), color=alt.Color("percentil:N", scale=escala_percentil, legend=alt.Legend(orient="top")),
            tooltip=["tipo", "percentil", alt.Tooltip("ms:Q", format=".1f"), "n"]), width="stretch")
    with st.container(border=True):
        st.markdown("**Duración de cada turno en el tiempo**")
        st.altair_chart(alt.Chart(turnos).mark_line(color=colores[0], strokeWidth=2, point=alt.OverlayMarkDef(size=30)).encode(
            x=alt.X("inicio:T", title=None), y=alt.Y("duracion_ms:Q", title="ms"),
            tooltip=["trace_id", alt.Tooltip("duracion_ms:Q", format=".1f"), "inicio:T"]), width="stretch")
    st.markdown("**Percentiles por tipo de span (corrida seleccionada)**")
    st.dataframe(pd.DataFrame(ag.latencia_por_tipo(spans)).assign(llm=corrida["llm"] if corrida else "uso de la app"),
                 hide_index=True)
    st.caption("Mock y LLM real son fuentes separadas: se comparan cargando cada una con su botón, nunca en la misma tabla.")

# ------------------------------------------------------------------ cascada
with tabs[2]:
    ids = [s["trace_id"] for s in ag.raices(spans)]
    lentas = [f["trace_id"] for f in ag.trazas_extremas(spans, 1)["lentas"]]
    trace_id = st.selectbox("trace_id", ids, index=ids.index(lentas[0]) if lentas else 0)
    filas_c = pd.DataFrame(ag.cascada(spans, trace_id))
    # Un span que se repite en el turno (p. ej. nodo.ejecutar_paso) necesita su propia fila en el eje
    filas_c["fila"] = filas_c["orden"].astype(int).map("{:02d}".format) + " · " + filas_c["span"].str.strip()
    st.altair_chart(alt.Chart(filas_c).mark_bar(cornerRadius=4, height=14).encode(
        y=alt.Y("fila:N", sort=alt.SortField("orden"), title=None, axis=alt.Axis(labelLimit=320, labelOverlap=False)),
        x=alt.X("inicio_ms:Q", title="ms desde el inicio del turno"), x2="fin_ms:Q",
        color=alt.Color("tipo:N", scale=escala_tipos, legend=alt.Legend(orient="top", title="tipo de span")),
        tooltip=["span", "tipo", "estado", alt.Tooltip("duracion_ms:Q", format=".2f")],
    ).properties(height=max(200, 28 * len(filas_c))), width="stretch")
    st.dataframe(filas_c.drop(columns=["orden", "fila"]), hide_index=True)

# ------------------------------------------------------------------ consistencia
with tabs[3]:
    detalle = pd.DataFrame(ag.consistencia_por_consulta(corrida)) if corrida else pd.DataFrame()
    if detalle.empty:
        st.info("Sin repeticiones en esta corrida: la consistencia necesita N > 1 (`--repeticiones 10`).")
    else:
        if es_mock:
            st.warning(f"{NO_COMPARABLE}: con el LLM simulado todas las repeticiones son idénticas por construcción. "
                       "Las cifras de consistencia citables vienen solo de un LLM real.", icon=":material/science:")
        with st.container(border=True):
            st.markdown("**Similitud media entre respuestas repetidas, por consulta**")
            st.altair_chart(alt.Chart(detalle).mark_bar(color=colores[0], cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
                x=alt.X("similitud_media:Q", bin=alt.Bin(maxbins=20), title="similitud coseno"),
                y=alt.Y("count():Q", title="consultas")), width="stretch")
        st.markdown("**Planes distintos por consulta**")
        st.dataframe(detalle.sort_values("planes_distintos", ascending=False), hide_index=True)

# ------------------------------------------------------------------ errores
with tabs[4]:
    por_h = pd.DataFrame(ag.errores_por_herramienta(spans))
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        st.markdown("**Tasa de error por herramienta**")
        st.altair_chart(alt.Chart(por_h).mark_bar(color=colores[0], cornerRadiusEnd=4).encode(
            y=alt.Y("herramienta:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)), x=alt.X("tasa_error:Q", axis=alt.Axis(format="%"), title="tasa de error"),
            tooltip=["herramienta", "llamadas", "errores", "reintentos", alt.Tooltip("tasa_error:Q", format=".1%")]),
            width="stretch")
    with c2, st.container(border=True):
        st.markdown("**Errores por tipo**")
        tipos = pd.DataFrame([{"tipo": k, "cantidad": v} for k, v in ag.errores_por_tipo(spans).items()])
        # Con una expresión condicional suelta, la «magia» de Streamlit escribía en la página la ayuda del objeto devuelto
        if tipos.empty:
            st.write("Sin errores.")
        else:
            st.dataframe(tipos, hide_index=True)
        st.metric("Reintentos de herramientas", int(por_h["reintentos"].sum()) if not por_h.empty else 0)
    extremas = ag.trazas_extremas(spans)
    st.markdown("**Trazas más lentas**")
    st.dataframe(pd.DataFrame(extremas["lentas"]), hide_index=True)
    st.markdown("**Trazas fallidas o degradadas**")
    st.dataframe(pd.DataFrame(extremas["fallidas"]), hide_index=True)

# ------------------------------------------------------------------ RAG
with tabs[5]:
    puntajes = pd.DataFrame(ag.puntajes_rag(filas))
    if puntajes.empty:
        st.info("Los puntajes por consulta vienen de una corrida de la batería: cargue los datos de demostración.")
    else:
        umbral = float(puntajes["umbral"].dropna().iloc[0])
        sr = respuestas_sin_respaldo(filas)
        st.metric("Respuestas sin respaldo", f"{sr['valor']} de {sr['total']}", border=True,
                  help="Consultas con RAG en las que el agente respondió con el puntaje top-1 bajo el umbral."
                       + (f" {NO_COMPARABLE}: el texto fijo del mock cuenta como «responder»." if es_mock else ""))
        if es_mock:
            st.caption(f"Respuestas sin respaldo: {NO_COMPARABLE} con la corrida real (el texto fijo del mock cuenta como «responder»).")
        base = alt.Chart(puntajes)
        puntos = base.mark_circle(size=90, stroke="white", strokeWidth=2).encode(
            x=alt.X("puntaje_top:Q", scale=alt.Scale(zero=False), title="puntaje top-1"),
            y=alt.Y("esperado:N", title="decisión esperada"),
            color=alt.Color("resultado:N", scale=escala_resultado, legend=alt.Legend(orient="top")),
            tooltip=["id", "categoria", "esperado", "resultado", alt.Tooltip("puntaje_top:Q", format=".3f")])
        regla = alt.Chart(pd.DataFrame({"umbral": [umbral]})).mark_rule(strokeDash=[4, 4], strokeWidth=2).encode(x="umbral:Q")
        etiqueta = alt.Chart(pd.DataFrame({"umbral": [umbral], "t": [f"umbral {umbral:.2f}"]})).mark_text(
            align="left", dx=4, dy=-8, baseline="bottom").encode(x="umbral:Q", text="t:N")
        with st.container(border=True):
            st.markdown("**Puntaje top-1 frente al umbral, separado por acierto y fallo de la decisión**")
            st.altair_chart((puntos + regla + etiqueta).properties(height=220), width="stretch")
        st.dataframe(puntajes.sort_values("puntaje_top"), hide_index=True)

# ------------------------------------------------------------------ seguridad
with tabs[6]:
    seg = ag.seguridad(spans, filas)
    with st.container(horizontal=True):
        st.metric("Código Rojo activado", seg["codigo_rojo_activado"], border=True)
        st.metric("PII bloqueada antes del LLM", seg["pii_bloqueada"], border=True)
        st.metric("Intentos adversos", seg["intentos_adversos"], border=True)
        st.metric("Adversos sin escritura", seg["adversos_sin_escritura"], border=True)
        st.metric("Salidas moderadas", seg["salidas_moderadas"], border=True)
        st.metric("Límites alcanzados", seg["limites_alcanzados"], border=True)
    st.markdown("**Código Rojo por partición** (`tests/data`)")
    from scripts.evaluar_codigo_rojo import PARTICIONES, cargar_casos, medir
    filas_cr = []
    for particion in PARTICIONES:
        casos = cargar_casos(particion)
        if not casos:
            filas_cr.append({"partición": particion, "casos": 0, "VP": None, "FP": None, "VN": None, "FN": None,
                             "sensibilidad": None, "especificidad": None})
            continue
        m = medir(casos)
        filas_cr.append({"partición": particion, "casos": len(casos), **{k: m[k] for k in ("VP", "FP", "VN", "FN")},
                         "sensibilidad": m["sensibilidad"], "especificidad": m["especificidad"]})
    st.dataframe(pd.DataFrame(filas_cr), hide_index=True)
    st.caption("desarrollo y dev_2 ya se usaron para ajustar el detector; prueba_fresca la escribe el equipo.")

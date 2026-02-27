import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(
    page_title="HA DB — ¿Por qué tan grande?",
    page_icon="🏠",
    layout="wide",
)

# ─── helpers ─────────────────────────────────────────────────────────────────

def load(name: str) -> pd.DataFrame:
    path = DATA_DIR / f"{name}.json"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_json(path, orient="records")


def data_ready() -> bool:
    return (DATA_DIR / "overview_totals.json").exists()


def last_updated() -> str:
    path = DATA_DIR / "metadata.json"
    if not path.exists():
        return "nunca"
    meta = json.loads(path.read_text())
    return meta.get("updated_at_local", "desconocido")


# ─── sidebar ─────────────────────────────────────────────────────────────────

st.sidebar.title("🏠 HA DB Explorer")
st.sidebar.caption(f"Datos actualizados: **{last_updated()}**")
st.sidebar.markdown("---")

if st.sidebar.button("🔄 Actualizar datos", help="Lanza fetch_data.py y extrae datos frescos del Pi"):
    st.sidebar.info("Extrayendo datos del Pi... esto puede tardar varios minutos.")
    script = Path(__file__).parent / "fetch_data.py"
    uv = Path(__file__).parent / ".venv" / "bin" / "python"
    python = str(uv) if uv.exists() else sys.executable
    result = subprocess.run(
        [python, str(script)],
        capture_output=True, text=True, timeout=1200
    )
    if result.returncode == 0:
        st.sidebar.success("Datos actualizados correctamente.")
        st.rerun()
    else:
        st.sidebar.error(f"Error:\n{result.stderr[-500:]}")

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Fuente:** `/config/home-assistant_v2.db` en `192.168.10.53`  \n"
    "Acceso vía `ssh ha`"
)

# ─── sin datos ───────────────────────────────────────────────────────────────

st.title("🏠 Home Assistant DB Explorer")

if not data_ready():
    st.warning("No hay datos cacheados todavía.")
    st.info(
        "Ejecuta el script de extracción para poblar la caché:\n\n"
        "```bash\nuv run python fetch_data.py\n```\n\n"
        "Tardará varios minutos (la DB tiene ~20 GB). Solo hay que hacerlo una vez."
    )
    st.stop()

# ─── tabs ────────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Visión General",
    "📡 Device Trackers",
    "⚡ Sensores de Energía",
    "🏆 Ranking General",
    "📈 Evolución Temporal",
])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — VISIÓN GENERAL
# ═════════════════════════════════════════════════════════════════════════════
with tab1:
    df_totals = load("overview_totals")
    df_domain = load("overview_by_domain")
    df_month  = load("overview_by_month")

    row = df_totals.iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Estados totales",  f"{int(row['total_states']):,}")
    c2.metric("Entidades únicas", f"{int(row['total_entities']):,}")
    c3.metric("Primer registro",  row["first_record"])
    c4.metric("Último registro",  row["last_record"])

    st.markdown("---")
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Estados por dominio")
        fig = px.bar(
            df_domain,
            x="domain", y="total_states",
            text="pct",
            labels={"domain": "Dominio", "total_states": "Nº estados", "pct": "%"},
            color="total_states",
            color_continuous_scale="Blues",
        )
        fig.update_traces(texttemplate="%{text}%", textposition="outside")
        fig.update_layout(showlegend=False, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df_domain, hide_index=True, use_container_width=True)

    with col_b:
        st.subheader("Crecimiento mensual")
        fig2 = px.area(
            df_month,
            x="month", y="total_states",
            labels={"month": "Mes", "total_states": "Nº estados"},
        )
        fig2.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig2, use_container_width=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — DEVICE TRACKERS
# ═════════════════════════════════════════════════════════════════════════════
with tab2:
    df_dt = load("device_trackers")

    if df_dt.empty:
        st.info("Sin datos de device_trackers.")
    else:
        st.subheader(f"{len(df_dt)} device_trackers")

        c1, c2, c3 = st.columns(3)
        c1.metric("Total estados", f"{df_dt['total_states'].sum():,}")
        c2.metric("% sobre DB total", f"{df_dt['pct_total'].sum():.1f}%")
        min_interval = df_dt['avg_seconds_between'].dropna()
        c3.metric("Intervalo más corto", f"{min_interval.min():.0f}s" if not min_interval.empty else "—")

        st.markdown("---")
        col_a, col_b = st.columns([2, 3])

        with col_a:
            st.subheader("Top 15 por volumen")
            df_dt_plot = df_dt.head(15).copy()
            df_dt_plot["label"] = df_dt_plot["entity_id"].str.replace("device_tracker.", "", regex=False)
            fig = px.bar(
                df_dt_plot,
                x="total_states", y="label",
                orientation="h", text="pct_total",
                labels={"label": "", "total_states": "Estados", "pct_total": "%"},
                color="total_states", color_continuous_scale="Reds",
            )
            fig.update_traces(texttemplate="%{text}%", textposition="outside")
            fig.update_layout(yaxis={"autorange": "reversed"}, coloraxis_showscale=False, height=450)
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            st.subheader("Tabla completa")
            st.dataframe(
                df_dt.style.background_gradient(subset=["total_states"], cmap="Reds"),
                hide_index=True, use_container_width=True,
            )

# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — SENSORES DE ENERGÍA
# ═════════════════════════════════════════════════════════════════════════════
with tab3:
    df_en = load("energy_sensors")

    if df_en.empty:
        st.info("Sin datos de sensores de energía.")
    else:
        st.subheader(f"{len(df_en)} sensores de energía/potencia")

        c1, c2, c3 = st.columns(3)
        c1.metric("Total estados", f"{df_en['total_states'].sum():,}")
        c2.metric("% sobre DB total", f"{df_en['pct_total'].sum():.1f}%")
        min_interval = df_en['avg_seconds_between'].dropna()
        c3.metric("Intervalo más corto", f"{min_interval.min():.0f}s" if not min_interval.empty else "—")

        st.markdown("---")
        col_a, col_b = st.columns([2, 3])

        with col_a:
            st.subheader("Top 15 por volumen")
            df_en_plot = df_en.head(15).copy()
            df_en_plot["label"] = df_en_plot["entity_id"].str.replace("sensor.", "", regex=False)
            fig = px.bar(
                df_en_plot,
                x="total_states", y="label",
                orientation="h", text="pct_total",
                labels={"label": "", "total_states": "Estados", "pct_total": "%"},
                color="total_states", color_continuous_scale="Oranges",
            )
            fig.update_traces(texttemplate="%{text}%", textposition="outside")
            fig.update_layout(yaxis={"autorange": "reversed"}, coloraxis_showscale=False, height=450)
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            st.subheader("Tabla completa")
            st.dataframe(
                df_en.style.background_gradient(subset=["total_states"], cmap="Oranges"),
                hide_index=True, use_container_width=True,
            )

# ═════════════════════════════════════════════════════════════════════════════
# TAB 4 — RANKING GENERAL
# ═════════════════════════════════════════════════════════════════════════════
with tab4:
    df_rank = load("full_ranking")

    st.subheader("Top 200 entidades por volumen de estados")

    col_f1, col_f2 = st.columns([1, 3])
    with col_f1:
        dominios = ["Todos"] + sorted(df_rank["domain"].dropna().unique().tolist())
        dominio_sel = st.selectbox("Filtrar por dominio", dominios)
    with col_f2:
        busqueda = st.text_input("Buscar entidad", placeholder="Escribe parte del nombre...")

    df_filtrado = df_rank.copy()
    if dominio_sel != "Todos":
        df_filtrado = df_filtrado[df_filtrado["domain"] == dominio_sel]
    if busqueda:
        df_filtrado = df_filtrado[df_filtrado["entity_id"].str.contains(busqueda, case=False, na=False)]

    st.caption(f"Mostrando {len(df_filtrado)} entidades")

    col_a, col_b = st.columns([3, 2])
    with col_a:
        st.dataframe(
            df_filtrado.style.background_gradient(subset=["total_states"], cmap="Blues"),
            hide_index=True, use_container_width=True, height=500,
        )
    with col_b:
        st.subheader("Top 20")
        fig = px.bar(
            df_filtrado.head(20),
            x="total_states", y="entity_id",
            orientation="h", color="domain",
            labels={"entity_id": "", "total_states": "Estados"},
        )
        fig.update_layout(yaxis={"autorange": "reversed"}, legend_title="Dominio")
        st.plotly_chart(fig, use_container_width=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 5 — EVOLUCIÓN TEMPORAL
# ═════════════════════════════════════════════════════════════════════════════
with tab5:
    df_evo_all = load("evolution")

    if df_evo_all.empty:
        st.info("Sin datos de evolución. Ejecuta fetch_data.py para generarlos.")
    else:
        entidades = sorted(df_evo_all["entity_id"].unique().tolist())
        # Ordenar por volumen total (mayor primero)
        df_rank_order = load("full_ranking")
        if not df_rank_order.empty:
            ordered = [e for e in df_rank_order["entity_id"] if e in entidades]
            rest = [e for e in entidades if e not in ordered]
            entidades = ordered + rest

        selected = st.selectbox(
            "Selecciona una entidad (ordenadas por volumen)",
            entidades,
        )

        df_evo = df_evo_all[df_evo_all["entity_id"] == selected].copy()

        if df_evo.empty:
            st.info("Sin datos para esta entidad.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("Total estados", f"{df_evo['total_states'].sum():,}")
            c2.metric("Días con registros", f"{len(df_evo):,}")
            c3.metric("Media diaria", f"{df_evo['total_states'].mean():,.0f}")

            fig = px.area(
                df_evo, x="day", y="total_states",
                labels={"day": "Fecha", "total_states": "Estados/día"},
                title=f"{selected}",
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("Ver datos brutos"):
                st.dataframe(df_evo[["day", "total_states"]], hide_index=True, use_container_width=True)

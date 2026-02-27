import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(__file__).parent / "data"

st.set_page_config(
    page_title="HA DB Explorer",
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
    return json.loads(path.read_text()).get("updated_at_local", "—")


def noise_label(seconds) -> str:
    if pd.isna(seconds):
        return "—"
    if seconds < 10:
        return "🔴 <10s"
    if seconds < 60:
        return "🟠 <1min"
    if seconds < 300:
        return "🟡 <5min"
    return "🟢 >5min"


# ─── sidebar ─────────────────────────────────────────────────────────────────

st.sidebar.title("🏠 HA DB Explorer")
st.sidebar.caption(f"Datos: **{last_updated()}**")
st.sidebar.markdown("---")

if st.sidebar.button("🔄 Actualizar datos", help="Extrae datos frescos del Pi (varios minutos)"):
    st.sidebar.info("Extrayendo datos... puede tardar varios minutos.")
    script = Path(__file__).parent / "fetch_data.py"
    python = str(Path(__file__).parent / ".venv" / "bin" / "python")
    if not Path(python).exists():
        python = sys.executable
    result = subprocess.run([python, str(script)], capture_output=True, text=True, timeout=1200)
    if result.returncode == 0:
        st.sidebar.success("Datos actualizados.")
        st.rerun()
    else:
        st.sidebar.error(f"Error:\n{result.stderr[-400:]}")

st.sidebar.markdown("---")
st.sidebar.caption("Fuente: `/config/home-assistant_v2.db`  \n`192.168.10.53` vía `ssh ha`")

# ─── sin datos ───────────────────────────────────────────────────────────────

st.title("🏠 Home Assistant DB Explorer")

if not data_ready():
    st.warning("Sin datos cacheados.")
    st.code("uv run python fetch_data.py", language="bash")
    st.stop()

# ─── tabs ────────────────────────────────────────────────────────────────────

tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Dashboard",
    "🔊 Entidades ruidosas",
    "🏆 Ranking histórico",
    "📈 Evolución",
])

# ═════════════════════════════════════════════════════════════════════════════
# TAB 1 — DASHBOARD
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
        st.subheader("Distribución por dominio")
        fig = px.bar(
            df_domain,
            x="total_states", y="domain",
            orientation="h",
            text="pct",
            labels={"domain": "", "total_states": "Nº estados", "pct": "%"},
            color="total_states",
            color_continuous_scale="Blues",
        )
        fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig.update_layout(yaxis={"autorange": "reversed"}, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            df_domain.style.background_gradient(subset=["total_states"], cmap="Blues"),
            hide_index=True,
            use_container_width=True,
        )

    with col_b:
        st.subheader("Crecimiento mensual")
        fig2 = px.area(
            df_month,
            x="month", y="total_states",
            labels={"month": "Mes", "total_states": "Estados"},
            color_discrete_sequence=["#4C9BE8"],
        )
        fig2.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig2, use_container_width=True)

        # Resumen del último mes
        if not df_month.empty:
            last_m = df_month.iloc[-1]
            prev_m = df_month.iloc[-2] if len(df_month) > 1 else None
            delta = int(last_m["total_states"] - prev_m["total_states"]) if prev_m is not None else None
            st.metric(
                f"Estados en {last_m['month']}",
                f"{int(last_m['total_states']):,}",
                delta=f"{delta:+,} vs mes anterior" if delta is not None else None,
            )

# ═════════════════════════════════════════════════════════════════════════════
# TAB 2 — ENTIDADES RUIDOSAS
# ═════════════════════════════════════════════════════════════════════════════
with tab2:
    df_noisy = load("noisy_entities")

    if df_noisy.empty:
        st.info("Sin datos. Actualiza la caché.")
    else:
        st.caption("Entidades ordenadas por registros/día medio en los **últimos 30 días**. Indica qué está creciendo más ahora mismo.")

        # KPIs
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Entidades activas (30d)", f"{len(df_noisy):,}")
        c2.metric("Más ruidosa",
                  df_noisy.iloc[0]["entity_id"].split(".")[-1],
                  f"{df_noisy.iloc[0]['records_per_day']:,.0f} reg/día")
        rojo = (df_noisy["avg_seconds_between"] < 10).sum()
        naranja = ((df_noisy["avg_seconds_between"] >= 10) & (df_noisy["avg_seconds_between"] < 60)).sum()
        c3.metric("🔴 Intervalo <10s", f"{rojo}")
        c4.metric("🟠 Intervalo <1min", f"{naranja}")

        st.markdown("---")

        # Añadir columna de nivel de ruido
        df_noisy["nivel"] = df_noisy["avg_seconds_between"].apply(noise_label)

        # Filtros
        col_f1, col_f2 = st.columns([1, 3])
        with col_f1:
            dominios = ["Todos"] + sorted(df_noisy["domain"].dropna().unique().tolist())
            dom_sel = st.selectbox("Dominio", dominios, key="noisy_domain")
        with col_f2:
            busqueda = st.text_input("Buscar entidad", placeholder="Escribe parte del nombre...", key="noisy_search")

        df_f = df_noisy.copy()
        if dom_sel != "Todos":
            df_f = df_f[df_f["domain"] == dom_sel]
        if busqueda:
            df_f = df_f[df_f["entity_id"].str.contains(busqueda, case=False, na=False)]

        st.caption(f"Mostrando {len(df_f)} entidades")

        col_a, col_b = st.columns([3, 2])

        with col_a:
            cols_show = ["nivel", "domain", "entity_id", "records_per_day", "avg_seconds_between", "total_states_30d"]
            st.dataframe(
                df_f[cols_show].rename(columns={
                    "nivel": "Nivel",
                    "domain": "Dominio",
                    "entity_id": "Entidad",
                    "records_per_day": "Reg/día",
                    "avg_seconds_between": "Intervalo (s)",
                    "total_states_30d": "Total 30d",
                }).style.background_gradient(subset=["Reg/día"], cmap="Reds"),
                hide_index=True,
                use_container_width=True,
                height=520,
            )

        with col_b:
            st.subheader("Top 20 más ruidosas")
            df_plot = df_f.head(20).copy()
            df_plot["label"] = df_plot["entity_id"].apply(lambda x: x.split(".", 1)[-1])
            fig = px.bar(
                df_plot,
                x="records_per_day", y="label",
                orientation="h",
                color="domain",
                labels={"label": "", "records_per_day": "Registros/día"},
            )
            fig.update_layout(
                yaxis={"autorange": "reversed"},
                legend_title="Dominio",
                height=520,
            )
            st.plotly_chart(fig, use_container_width=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 3 — RANKING HISTÓRICO
# ═════════════════════════════════════════════════════════════════════════════
with tab3:
    df_rank = load("full_ranking")

    st.caption("Top 200 entidades por volumen total de estados desde el primer registro.")

    col_f1, col_f2 = st.columns([1, 3])
    with col_f1:
        dominios = ["Todos"] + sorted(df_rank["domain"].dropna().unique().tolist())
        dom_sel2 = st.selectbox("Dominio", dominios, key="rank_domain")
    with col_f2:
        busqueda2 = st.text_input("Buscar entidad", placeholder="Escribe parte del nombre...", key="rank_search")

    df_rf = df_rank.copy()
    if dom_sel2 != "Todos":
        df_rf = df_rf[df_rf["domain"] == dom_sel2]
    if busqueda2:
        df_rf = df_rf[df_rf["entity_id"].str.contains(busqueda2, case=False, na=False)]

    st.caption(f"Mostrando {len(df_rf)} entidades")

    col_a, col_b = st.columns([3, 2])

    with col_a:
        st.dataframe(
            df_rf.rename(columns={
                "entity_id": "Entidad",
                "domain": "Dominio",
                "total_states": "Total estados",
                "pct_total": "% DB",
                "first_seen": "Desde",
                "last_seen": "Hasta",
                "avg_seconds_between": "Intervalo (s)",
            }).style.background_gradient(subset=["Total estados"], cmap="Blues"),
            hide_index=True,
            use_container_width=True,
            height=520,
        )

    with col_b:
        st.subheader("Top 20")
        df_plot2 = df_rf.head(20).copy()
        df_plot2["label"] = df_plot2["entity_id"].apply(lambda x: x.split(".", 1)[-1])
        fig = px.bar(
            df_plot2,
            x="total_states", y="label",
            orientation="h",
            color="domain",
            text="pct_total",
            labels={"label": "", "total_states": "Estados", "pct_total": "%"},
        )
        fig.update_traces(texttemplate="%{text:.2f}%", textposition="outside")
        fig.update_layout(
            yaxis={"autorange": "reversed"},
            legend_title="Dominio",
            height=520,
        )
        st.plotly_chart(fig, use_container_width=True)

# ═════════════════════════════════════════════════════════════════════════════
# TAB 4 — EVOLUCIÓN
# ═════════════════════════════════════════════════════════════════════════════
with tab4:
    df_evo_all = load("evolution")
    df_rank_evo = load("full_ranking")

    if df_evo_all.empty:
        st.info("Sin datos de evolución. Actualiza la caché.")
    else:
        # Selector de entidad ordenado por volumen
        entidades_evo = [e for e in df_rank_evo["entity_id"] if e in df_evo_all["entity_id"].values]

        col_s1, col_s2 = st.columns([3, 1])
        with col_s1:
            selected = st.selectbox(
                "Entidad (ordenadas por volumen histórico)",
                entidades_evo,
            )
        with col_s2:
            rango = st.radio(
                "Periodo",
                ["7 días", "30 días", "90 días", "Todo"],
                index=2,
                horizontal=False,
            )

        df_evo = df_evo_all[df_evo_all["entity_id"] == selected].copy()
        df_evo["day"] = pd.to_datetime(df_evo["day"])

        dias = {"7 días": 7, "30 días": 30, "90 días": 90, "Todo": None}
        d = dias[rango]
        if d:
            cutoff = pd.Timestamp.now() - pd.Timedelta(days=d)
            df_evo = df_evo[df_evo["day"] >= cutoff]

        if df_evo.empty:
            st.info("Sin datos para el periodo seleccionado.")
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total estados", f"{df_evo['total_states'].sum():,}")
            c2.metric("Días con datos", f"{len(df_evo):,}")
            c3.metric("Media diaria", f"{df_evo['total_states'].mean():,.0f}")
            c4.metric("Pico máximo", f"{df_evo['total_states'].max():,}")

            fig = px.area(
                df_evo, x="day", y="total_states",
                labels={"day": "Fecha", "total_states": "Estados/día"},
                title=selected,
                color_discrete_sequence=["#4C9BE8"],
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("Ver datos brutos"):
                st.dataframe(
                    df_evo[["day", "total_states"]].rename(columns={"day": "Fecha", "total_states": "Estados"}),
                    hide_index=True,
                    use_container_width=True,
                )

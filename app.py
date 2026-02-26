import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from db import cached_query, test_connection
import queries

st.set_page_config(
    page_title="HA DB — ¿Por qué tan grande?",
    page_icon="🏠",
    layout="wide",
)

st.title("🏠 Home Assistant DB Explorer")
st.caption("Análisis de `/config/home-assistant_v2.db` vía SSH")

# --- Connection check ---
with st.spinner("Conectando al Pi..."):
    if not test_connection():
        st.error("No se puede conectar al Pi via SSH. Comprueba que `ssh ha` funciona.")
        st.stop()

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Visión General",
    "📡 Device Trackers",
    "⚡ Sensores de Energía",
    "🏆 Ranking General",
    "📈 Evolución Temporal",
])

# ─────────────────────────────────────────────────────────────────────────────
# TAB 1 — VISIÓN GENERAL
# ─────────────────────────────────────────────────────────────────────────────
with tab1:
    with st.spinner("Cargando totales..."):
        df_totals = cached_query(queries.OVERVIEW_TOTALS)
        df_domain = cached_query(queries.OVERVIEW_BY_DOMAIN)
        df_month  = cached_query(queries.OVERVIEW_BY_MONTH)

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

# ─────────────────────────────────────────────────────────────────────────────
# TAB 2 — DEVICE TRACKERS
# ─────────────────────────────────────────────────────────────────────────────
with tab2:
    with st.spinner("Cargando device_trackers..."):
        df_dt = cached_query(queries.DEVICE_TRACKERS)

    if df_dt.empty:
        st.info("No se encontraron device_trackers.")
    else:
        st.subheader(f"{len(df_dt)} device_trackers encontrados")

        c1, c2, c3 = st.columns(3)
        c1.metric("Total estados", f"{df_dt['total_states'].sum():,}")
        c2.metric("% sobre DB total", f"{df_dt['pct_total'].sum():.1f}%")
        c3.metric("Intervalo medio más corto",
                  f"{df_dt['avg_seconds_between'].min():.0f}s"
                  if df_dt['avg_seconds_between'].notna().any() else "—")

        st.markdown("---")
        col_a, col_b = st.columns([2, 3])

        with col_a:
            st.subheader("Top 15 por volumen")
            fig = px.bar(
                df_dt.head(15),
                x="total_states", y="entity_id",
                orientation="h",
                text="pct_total",
                labels={"entity_id": "", "total_states": "Estados", "pct_total": "%"},
                color="total_states",
                color_continuous_scale="Reds",
            )
            fig.update_traces(texttemplate="%{text}%", textposition="outside")
            fig.update_layout(yaxis={"autorange": "reversed"}, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            st.subheader("Tabla completa")
            st.dataframe(
                df_dt.style.background_gradient(subset=["total_states"], cmap="Reds"),
                hide_index=True,
                use_container_width=True,
            )

# ─────────────────────────────────────────────────────────────────────────────
# TAB 3 — SENSORES DE ENERGÍA
# ─────────────────────────────────────────────────────────────────────────────
with tab3:
    with st.spinner("Cargando sensores de energía..."):
        df_en = cached_query(queries.ENERGY_SENSORS)

    if df_en.empty:
        st.info("No se encontraron sensores de energía.")
    else:
        st.subheader(f"{len(df_en)} sensores de energía/potencia encontrados")

        c1, c2, c3 = st.columns(3)
        c1.metric("Total estados", f"{df_en['total_states'].sum():,}")
        c2.metric("% sobre DB total", f"{df_en['pct_total'].sum():.1f}%")
        c3.metric("Intervalo medio más corto",
                  f"{df_en['avg_seconds_between'].min():.0f}s"
                  if df_en['avg_seconds_between'].notna().any() else "—")

        st.markdown("---")
        col_a, col_b = st.columns([2, 3])

        with col_a:
            st.subheader("Top 15 por volumen")
            fig = px.bar(
                df_en.head(15),
                x="total_states", y="entity_id",
                orientation="h",
                text="pct_total",
                labels={"entity_id": "", "total_states": "Estados", "pct_total": "%"},
                color="total_states",
                color_continuous_scale="Oranges",
            )
            fig.update_traces(texttemplate="%{text}%", textposition="outside")
            fig.update_layout(yaxis={"autorange": "reversed"}, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            st.subheader("Tabla completa")
            st.dataframe(
                df_en.style.background_gradient(subset=["total_states"], cmap="Oranges"),
                hide_index=True,
                use_container_width=True,
            )

# ─────────────────────────────────────────────────────────────────────────────
# TAB 4 — RANKING GENERAL
# ─────────────────────────────────────────────────────────────────────────────
with tab4:
    with st.spinner("Cargando ranking (top 200 entidades)..."):
        df_rank = cached_query(queries.FULL_RANKING)

    st.subheader("Top 200 entidades por volumen de estados")

    # Filtros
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
        df_filtrado = df_filtrado[df_filtrado["entity_id"].str.contains(busqueda, case=False)]

    st.caption(f"Mostrando {len(df_filtrado)} entidades")

    col_a, col_b = st.columns([3, 2])
    with col_a:
        st.dataframe(
            df_filtrado.style.background_gradient(subset=["total_states"], cmap="Blues"),
            hide_index=True,
            use_container_width=True,
            height=500,
        )
    with col_b:
        st.subheader("Top 20")
        fig = px.bar(
            df_filtrado.head(20),
            x="total_states", y="entity_id",
            orientation="h",
            color="domain",
            labels={"entity_id": "", "total_states": "Estados"},
        )
        fig.update_layout(yaxis={"autorange": "reversed"}, legend_title="Dominio")
        st.plotly_chart(fig, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# TAB 5 — EVOLUCIÓN TEMPORAL
# ─────────────────────────────────────────────────────────────────────────────
with tab5:
    st.subheader("Evolución diaria de registros por entidad")

    # Selector de entidad — usa el ranking para el dropdown
    with st.spinner("Cargando lista de entidades..."):
        df_rank_evo = cached_query(queries.FULL_RANKING)

    entity_options = df_rank_evo["entity_id"].tolist()
    selected = st.selectbox(
        "Selecciona una entidad",
        entity_options,
        index=0,
        help="Las entidades están ordenadas de mayor a menor volumen",
    )

    if selected:
        with st.spinner(f"Cargando evolución de {selected}..."):
            df_evo = cached_query(queries.ENTITY_EVOLUTION(selected))

        if df_evo.empty:
            st.info("Sin datos para esta entidad.")
        else:
            col_a, col_b, col_c = st.columns(3)
            col_a.metric("Total estados", f"{df_evo['total_states'].sum():,}")
            col_b.metric("Días con registros", f"{len(df_evo):,}")
            col_c.metric("Media diaria", f"{df_evo['total_states'].mean():,.0f}")

            fig = px.area(
                df_evo,
                x="day", y="total_states",
                labels={"day": "Fecha", "total_states": "Estados/día"},
                title=f"Registros diarios — {selected}",
            )
            fig.update_layout(xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

            with st.expander("Ver datos brutos"):
                st.dataframe(df_evo, hide_index=True, use_container_width=True)

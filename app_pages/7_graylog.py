"""
Página: Integración con Graylog
Consulta y visualización de logs en tiempo real desde Graylog.
"""
import streamlit as st
import pandas as pd
from modules.graylog_service import GraylogService

def show():
    """Renderiza la página de integración con Graylog"""
    st.header("🦁 Explorador de Logs (Graylog)")
    st.markdown("Consulta directa a logs centralizados para minería y monitoreo.")

    # --- Barra lateral de Filtros ---
    with st.sidebar:
        st.header("🔍 Filtros de Consulta")
        
        query = st.text_input(
            "Query (Lucene Syntax)", 
            value="*",
            help="Ejemplos: 'source:backend', 'level:3', 'message:error'"
        )
        
        range_options = {
            300: "Últimos 5 minutos",
            900: "Últimos 15 minutos",
            3600: "Última 1 hora",
            86400: "Últimas 24 horas"
        }
        
        selected_range = st.selectbox(
            "Ventana de Tiempo",
            options=list(range_options.keys()),
            format_func=lambda x: range_options[x],
            index=0
        )
        
        limit = st.number_input("Límite de registros", min_value=10, max_value=1000, value=100, step=10)
        
        refresh = st.button("🔄 Actualizar Logs", type="primary")

    # --- Cuerpo Principal ---
    
    # Consultar datos
    # Se usa el query y filters. El cache del servicio manejará la eficiencia si los params no cambian.
    with st.spinner("Conectando a Graylog..."):
        df_logs = GraylogService.fetch_logs(query=query, range_seconds=selected_range, limit=limit)

    if df_logs.empty:
        st.info("No se encontraron logs para los criterios seleccionados o hubo un error de conexión.")
        st.caption("Verifica que Graylog esté activo y la query sea correcta.")
        return

    # --- Métricas Resumen ---
    col1, col2, col3 = st.columns(3)
    
    total_logs = len(df_logs)
    unique_sources = df_logs["source"].nunique() if "source" in df_logs.columns else 0
    
    col1.metric("Total Logs", total_logs)
    col2.metric("Fuentes Únicas", unique_sources)
    
    if "level" in df_logs.columns:
        # Asumiendo syslog levels: 0-3 son críticos/errors
        error_count = df_logs[df_logs["level"].astype(float) <= 3].shape[0] if not df_logs["level"].empty else 0
        col3.metric("Errores/Críticos", error_count)

    st.divider()

    # --- Tabla de Datos ---
    st.subheader("📋 Listado de Logs")
    
    # Selector de columnas para visualizar limpio
    default_cols = ["timestamp", "source", "message", "level"]
    available_cols = [c for c in default_cols if c in df_logs.columns]
    # Agregar el resto de columnas al final si el usuario quiere ver detalles
    all_cols = available_cols + [c for c in df_logs.columns if c not in available_cols]
    
    st.dataframe(
        df_logs[all_cols],
        use_container_width=True,
        hide_index=True,
        column_config={
            "timestamp": st.column_config.DatetimeColumn("Timestamp", format="D MMM HH:mm:ss"),
            "level": st.column_config.NumberColumn("Nivel"),
        }
    )

    # --- Exportación para Minería ---
    st.subheader("🛠️ Acciones")
    col_act1, col_act2 = st.columns([1, 2])
    
    with col_act1:
        if st.button("💾 Preparar para Minería"):
            # Guardamos en session_state para que la página de Carga de Datos o EDA pueda usarlo
            # Nota: Esto es una integración "limpia", solo pasamos datos si el usuario lo pide.
            st.session_state.df_graylog = df_logs
            st.success("Dataset copiado a memoria interna. Ve a 'Carga de Datos' para usarlo.")

    with col_act2:
        csv = df_logs.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Descargar CSV",
            data=csv,
            file_name="graylog_export.csv",
            mime="text/csv"
        )

"""
Página: Monitoreo Avanzado Graylog + ML
Integración de logs en tiempo real, detección de anomalías y reportes automáticos.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import time
import json
import os
from datetime import datetime
from modules.graylog_service import GraylogService
from modules.report_service import ReportService
from modules.llm_service import LLMService
from modules.html_generator import create_html
from modules.data_preprocessing import clean_logs, extract_features
from modules.analysis import detect_anomalies_pipeline, get_anomaly_insights, check_watchlist

LOGS_DUMP_DIR = "logs_dump"

def ensure_dump_dir():
    if not os.path.exists(LOGS_DUMP_DIR):
        os.makedirs(LOGS_DUMP_DIR)

def save_logs_json(df):
    ensure_dump_dir()
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"graylog_dump_{timestamp_str}.json"
    filepath = os.path.join(LOGS_DUMP_DIR, filename)
    
    # Convertir a dict y manejar fechas
    df_export = df.copy()
    if 'timestamp' in df_export.columns:
        df_export['timestamp'] = df_export['timestamp'].astype(str)
    
    data = df_export.to_dict(orient='records')
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    
    return filename

def show():
    st.header("Monitor de Seguridad en Tiempo Real (Graylog + ML)")
    
    # --- Configuración de Conexión ---
    with st.expander("📡 Configuración de Conexión y Opciones", expanded=True):
        col1, col2, col3 = st.columns([2, 2, 1])
        
        with col1:
            query = st.text_input("Query (Lucene)", value="*", help="Filtro de búsqueda similar a Graylog")
            limit = st.number_input("Límite de logs", min_value=100, max_value=10000, value=1000, step=100)

        with col2:
            time_options = {
                "5 Minutos": 300,
                "15 Minutos": 900,
                "30 Minutos": 1800,
                "1 Hora": 3600,
                "4 Horas": 14400,
                "8 Horas": 28800
            }
            
            selected_time_label = st.select_slider(
                "Ventana de tiempo",
                options=list(time_options.keys()),
                value="5 Minutos"
            )
            range_s = time_options[selected_time_label]
            
        with col3:
            st.markdown("### Control")
            auto_refresh = st.checkbox("Autorefresh (5s)", value=False)
            if st.button("🔄 Actualizar", type="primary", use_container_width=True):
                pass

            
    # --- Lógica de Autorefresh ---
    if auto_refresh:
        time.sleep(5)
        st.rerun()

    # --- 1. Consumo de Logs ---
    with st.spinner(f"Obteniendo logs de Graylog (últimos {selected_time_label})..."):
        df_logs = GraylogService.fetch_logs(query=query, range_seconds=range_s, limit=limit)

    if df_logs.empty:
        st.warning("No se recibieron logs. Verifique la conexión o espere a que haya tráfico.")
        return

    # Guardado Automático
    # Guardado Automático (Background DB)
    if not df_logs.empty:
        save_logs_json(df_logs)

    # --- 2. Preparación y ML ---
    ml_results = None
    df_processed = df_logs.copy()
    
    # Ejecutar ML Siempre
    if True:
        if st.session_state.get('model') is None:
            st.error("Modelo ML no cargado. Por favor, asegúrate de que app.py cargó los modelos.")
        else:
            try:
                # Pipeline de Preprocesamiento
                # 1. Limpieza básica
                df_clean = clean_logs(df_logs)
                
                # 2. Feature Extraction (necesitamos features numéricas para el modelo)
                df_features = extract_features(df_clean)
                
                # Si después de limpiar/extraer nos quedamos sin datos
                if not df_features.empty:
                    # 3. Detección de Anomalías
                    ml_results = detect_anomalies_pipeline(
                        df_features,
                        st.session_state.model,
                        st.session_state.scaler
                    )
                    
                    # Unir resultados con el dataframe original para visualización
                    # (Alineamos por índice)
                    df_processed = df_logs.loc[df_features.index].copy()
                    df_processed['prediction'] = ml_results['predictions']
                    df_processed['confidence'] = ml_results['results']['confidence']
                    df_processed['is_anomaly'] = ml_results['is_anomaly']
                    
                    # Generar Reporte Automático de ML
                    source_summary = df_processed['source'].value_counts().to_dict() if 'source' in df_processed.columns else {}
                    
                    # --- MONITOREO PASIVO (Paso 3) ---
                    # Lista de IPs bajo vigilancia
                    WATCHLIST = ["2.57.122.208"]
                    watchlist_alerts = check_watchlist(df_processed, WATCHLIST)
                    
                    if watchlist_alerts:
                        for alert in watchlist_alerts:
                            st.toast(alert, icon="⚠️")
                            st.warning(alert)
                    
                    # ReportService.generate_report(ml_results, source_summary) 
                    # Comentado para no generar SPAM de reportes ML en cada refresh, 
                    # ya guardamos el JSON raw arriba.
                else:
                    st.warning("No se pudieron extraer características numéricas de los logs. Verifique el formato.")
                    with st.expander("Ver logs crudos (Debugging)"):
                        st.write(df_logs.head())
                    with st.expander("Ver columnas detectadas"):
                        st.write(df_clean.columns.tolist())
                    
            except Exception as e:
                st.error(f"Error en Pipeline ML: {str(e)}")

    # --- 3. Dashboard en Tiempo Real ---
    
    # Línea superior de KPIs
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    
    kpi1.metric("Logs (Ventana)", len(df_logs))
    
    if 'source' in df_logs.columns:
        kpi2.metric("Fuentes Activas", df_logs['source'].nunique())
    
    if ml_results:
        anom_count = ml_results['stats']['total_anomalies']
        anom_pct = ml_results['stats']['anomaly_percentage']
        kpi3.metric("Anomalías Detectadas", f"{anom_count}", delta=f"{anom_pct:.1f}%", delta_color="inverse")
        kpi4.metric("Nivel de Riesgo", "ALTO" if anom_pct > 10 else "BAJO")
    else:
        kpi3.metric("ML Estado", "Sin datos")

    st.divider()

    # --- 4. Visualización Avanzada y Clasificación ---
    st.divider()
    
    # Tabs para organizar la vista
    tab_overview, tab_details, tab_insights = st.tabs(["Dashboard General", "Explorador Detallado", "Insights AI"])
    
    with tab_overview:
        col_g1, col_g2 = st.columns(2)

        with col_g1:
            st.subheader("Tráfico y Anomalías en el Tiempo")
            if 'timestamp' in df_processed.columns:
                # Ajustar resample según ventana
                resample_rule = '10s'
                if range_s > 3600: resample_rule = '1min'
                if range_s > 14400: resample_rule = '5min'

                # Gráfico de área para ver volumen total
                df_time = df_processed.set_index('timestamp').resample(resample_rule).size().reset_index(name='count')
                
                # Si tenemos anomalías, intentamos mostrarlas superpuestas o coloreadas
                if 'is_anomaly' in df_processed.columns:
                    df_anom_time = df_processed[df_processed['is_anomaly']].set_index('timestamp').resample(resample_rule).size().reset_index(name='anom_count')
                    df_time = pd.merge(df_time, df_anom_time, on='timestamp', how='left').fillna(0)
                
                fig_time = px.area(df_time, x='timestamp', y='count', title="Volumen de Tráfico", template='plotly_dark')
                
                if 'anom_count' in df_time.columns and df_time['anom_count'].sum() > 0:
                    fig_time.add_scatter(x=df_time['timestamp'], y=df_time['anom_count'], mode='lines', name='Anomalías', line=dict(color='red', width=2))
                    
                st.plotly_chart(fig_time, use_container_width=True)
            else:
                st.info("No hay columna timestamp disponible.")

        with col_g2:
            st.subheader("Clasificación de Severidad")
            target_col = 'prediction' if ('prediction' in df_processed.columns) else 'level'
            
            if target_col in df_processed.columns:
                df_dist = df_processed[target_col].value_counts().reset_index()
                df_dist.columns = [target_col, 'count']
                
                color_map = {'High': 'red', 'Medium': 'orange', 'Low': 'green', 'Critical': 'darkred'} if target_col == 'prediction' else None
                
                fig_bar = px.pie(
                    df_dist, values='count', names=target_col, 
                    title=f"Distribución por {target_col}",
                    color=target_col if color_map else None,
                    color_discrete_map=color_map,
                    hole=0.4,
                    template='plotly_dark'
                )
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.info(f"Columna {target_col} no disponible.")

        # Fila extra de gráficos
        col_g3, col_g4 = st.columns(2)
        
        with col_g3:
            st.subheader("Top Fuentes Sospechosas")
            if 'source' in df_processed.columns:
                # Si tenemos ML, filtramos por anomalías para este top
                if 'is_anomaly' in df_processed.columns:
                    top_sources = df_processed[df_processed['is_anomaly']]['source'].value_counts().head(10).reset_index()
                    title_suffix = "(Solo Anomalías)"
                else:
                    top_sources = df_processed['source'].value_counts().head(10).reset_index()
                    title_suffix = "(Total)"
                    
                top_sources.columns = ['Source', 'Count']
                fig_sources = px.bar(top_sources, x='Count', y='Source', orientation='h', title=f"Top IPs Origen {title_suffix}", template='plotly_dark', color='Count', color_continuous_scale='Reds')
                st.plotly_chart(fig_sources, use_container_width=True)
        
        with col_g4:
            st.subheader("Confianza del Modelo")
            if 'confidence' in df_processed.columns:
                fig_conf = px.histogram(
                    df_processed, x='confidence', color='prediction',
                    nbins=20, title="Distribución de Confianza de Predicción",
                    template='plotly_dark',
                    color_discrete_map={'High': 'red', 'Medium': 'orange', 'Low': 'green'}
                )
                st.plotly_chart(fig_conf, use_container_width=True)
            else:
                st.info("Datos de confianza ML no disponibles.")

    with tab_details:
        st.subheader("Explorador de Logs Detallado")
        
        # Filtros locales
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            f_sev = st.multiselect("Filtrar por Severidad/Nivel", df_processed[target_col].unique()) if target_col in df_processed.columns else []
        with col_f2:
            search_text = st.text_input("Buscar en mensaje (texto)")
            
        df_view = df_processed.copy()
        if f_sev and target_col in df_view.columns:
            df_view = df_view[df_view[target_col].isin(f_sev)]
        
        if search_text and 'message' in df_view.columns:
            df_view = df_view[df_view['message'].astype(str).str.contains(search_text, case=False, na=False)]
            
        st.dataframe(
            df_view.sort_values('confidence', ascending=False) if 'confidence' in df_view.columns else df_view,
            use_container_width=True,
            column_config={
                "timestamp": st.column_config.DatetimeColumn("Tiempo", format="HH:mm:ss"),
                "is_anomaly": st.column_config.CheckboxColumn("Anomalía"),
                "confidence": st.column_config.ProgressColumn(
                    "Confianza ML", 
                    help="Nivel de certeza del modelo", 
                    format="%.2f",
                    min_value=0,
                    max_value=1
                ),
                "source": st.column_config.TextColumn("Origen"),
                "prediction": st.column_config.TextColumn("Clase Predicha"),
            }
        )

    with tab_insights:
        st.subheader("Análisis de Causas Raíz")
        if ml_results:
            anomalies_only = df_processed[df_processed['is_anomaly']]
            normal_only = df_processed[~df_processed['is_anomaly']]
            
            if not anomalies_only.empty and not normal_only.empty:
                # Usar la función de analysis.py para generar insights
                # Necesitamos pasar solo columnas numéricas/features
                insights = get_anomaly_insights(
                    anomalies_only, 
                    normal_only, 
                    st.session_state.scaler.feature_names_in_ if st.session_state.scaler else []
                )
                
                if 'top_differentiating_features' in insights:
                    st.write("### ¿Por qué son anomalías?")
                    st.write("Las siguientes características muestran la mayor desviación respecto al tráfico normal:")
                    
                    for feature, metrics in insights['top_differentiating_features'].items():
                        diff_pct = metrics['difference_pct']
                        color = "red" if diff_pct > 0 else "blue"
                        direction = "MAYOR" if diff_pct > 0 else "MENOR"
                        
                        with st.expander(f"Feature: **{feature}** ({diff_pct:+.1f}%)"):
                            c1, c2 = st.columns(2)
                            c1.metric("Promedio en Anomalías", f"{metrics['anomaly_mean']:.2f}")
                            c2.metric("Promedio Normal", f"{metrics['normal_mean']:.2f}")
                            st.caption(f"El valor en las anomalías es significativamente **{direction}** que en el tráfico normal.")
                else:
                    st.info("No se encontraron diferencias estadísticas significativas en las features individuales.")
            else:
                st.info("Se necesitan tanto logs normales como anómalos para generar comparativas.")
                
            st.divider()
            st.subheader("Informe de Inteligencia (DeepSeek)")
            st.info("Genera un informe narrativo combinando los hallazgos del modelo Random Forest con la capacidad analítica de DeepSeek.")
            
            if st.button("Generar Informe de Situación con IA", type="primary"):
                if not st.session_state.get('model'):
                    st.error("Modelo no cargado.")
                else:
                    with st.spinner("DeepSeek está analizando el escenario de seguridad..."):
                        # Preparar datos para el LLM
                        stats = ml_results.get('stats', {})
                        # Convertir timestamps para que sean serializables
                        top_anomalies = anomalies_only.head(5).copy()
                        if 'timestamp' in top_anomalies.columns:
                            top_anomalies['timestamp'] = top_anomalies['timestamp'].astype(str)
                        
                        top_anomalies_dict = top_anomalies.to_dict(orient='records')
                        
                        # Llamar al servicio LLM
                        ai_report = LLMService.generate_narrative_report(stats, top_anomalies_dict)
                        
                        # Mostrar resultado
                        st.markdown("### Informe Generado")
                        st.markdown(ai_report)
                        
                        # Opción de guardar este reporte específico
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        
                        col_d1, col_d2 = st.columns(2)
                        with col_d1:
                            st.download_button(
                                label="Markdown",
                                data=ai_report,
                                file_name=f"informe_inteligencia_{timestamp}.md",
                                mime="text/markdown"
                            )
                        with col_d2:
                            html_content = create_html(ai_report)
                            st.download_button(
                                label="Reporte Web (Recomendado)",
                                data=html_content,
                                file_name=f"informe_inteligencia_{timestamp}.html",
                                mime="text/html"
                            )
        else:
            st.warning("No hay resultados de ML disponibles (verifique si el modelo cargó correctamente).")

    # --- 6. Historial de Reportes ---
    st.divider()
    st.subheader("Historial de Reportes y Dumps")
    
    # Reportes ML solamente
    st.caption("Reportes ML")
    reports = ReportService.list_reports()
    if reports:
        selected_rep = st.selectbox("Seleccionar Reporte ML", reports)
        if st.button("Ver Reporte ML"):
            rep_data = ReportService.load_report(selected_rep)
            st.json(rep_data)

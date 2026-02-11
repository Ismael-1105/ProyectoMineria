"""
Página: Análisis Detallado de Anomalías
Muestra análisis completo de anomalías detectadas
"""
import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from modules.analysis import get_anomaly_insights


def show():
    """Renderiza la página de análisis de anomalías"""
    st.header("Análisis Detallado de Anomalías")
    
    # Verificar que haya resultados
    if st.session_state.get('anomaly_results') is None:
        st.warning("No hay resultados de detección disponibles.")
        st.info("Por favor, carga un archivo CSV en la página de **Carga de Datos** primero.")
        
        if st.button("Ir a Carga de Datos"):
            st.session_state.current_page = "carga_datos"
            st.rerun()
        return
    
    results = st.session_state.anomaly_results
    stats = results['stats']
    df_results = results['results']
    df_anomalies = results['anomalies']
    
    # Información general
    st.info("""
    **¿Cómo funciona la detección?**
    - El sistema utiliza un modelo de **Random Forest** entrenado con millones de registros de ataques.
    - Cada log es analizado y clasificado en una categoría: **High, Medium, Low**.
    - **High/Medium** se consideran anomalías o ataques potenciales.
    - **Low** se considera tráfico normal.
    - El **Score** representa la confianza del modelo en su predicción (0 a 1).
    """)
    
    # Métricas principales
    st.subheader("Resumen General")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    col1.metric("Total Logs", f"{stats['total_logs']:,}")
    col2.metric(
        "Anomalías", 
        f"{stats['total_anomalies']:,}",
        delta=f"{stats['anomaly_percentage']:.1f}%",
        delta_color="inverse"
    )
    col3.metric("Score Mín", f"{df_results['anomaly_score'].min():.4f}")
    col4.metric("Score Máx", f"{stats['max_score']:.4f}")
    col5.metric("Umbral", f"{stats['threshold']:.4f}")
    
    st.divider()
    
    # Distribución de Anomaly Scores
    st.subheader("Distribución de Anomaly Scores")
    
    col_hist1, col_hist2 = st.columns([3, 1])
    
    with col_hist1:
        # Histograma con línea de umbral
        fig_hist = go.Figure()
        
        # Histograma
        fig_hist.add_trace(go.Histogram(
            x=df_results['anomaly_score'],
            nbinsx=50,
            name='Distribución',
            marker_color='lightblue'
        ))
        
        # Línea de umbral
        fig_hist.add_vline(
            x=stats['threshold'],
            line_dash="dash",
            line_color="red",
            annotation_text=f"Umbral: {stats['threshold']:.4f}",
            annotation_position="top right"
        )
        
        fig_hist.update_layout(
            title="Distribución de Anomaly Scores",
            xaxis_title="Anomaly Score",
            yaxis_title="Frecuencia",
            template="plotly_dark",
            showlegend=False
        )
        
        st.plotly_chart(fig_hist, use_container_width=True)
    
    with col_hist2:
        st.metric("Media", f"{stats['mean_score']:.4f}")
        st.metric("Mediana", f"{df_results['anomaly_score'].median():.4f}")
        st.metric("Desv. Est.", f"{df_results['anomaly_score'].std():.4f}")
        st.metric("Percentil 95", f"{np.percentile(df_results['anomaly_score'], 95):.4f}")
    
    st.divider()
    
    # Distribución de Severidad
    st.subheader("Distribución por Severidad")
    
    severity_counts = df_results['severity'].value_counts()
    
    col_sev1, col_sev2 = st.columns([2, 1])
    
    with col_sev1:
        # Gráfico de barras
        colors_map = {
            'Low': 'green',
            'Medium': 'orange',
            'High': 'red',
            'Critical': 'darkred'
        }
        
        colors = [colors_map.get(sev, 'gray') for sev in severity_counts.index]
        
        fig_sev = go.Figure(data=[
            go.Bar(
                x=severity_counts.index,
                y=severity_counts.values,
                marker_color=colors,
                text=severity_counts.values,
                textposition='auto'
            )
        ])
        
        fig_sev.update_layout(
            title="Logs por Nivel de Severidad",
            xaxis_title="Severidad",
            yaxis_title="Cantidad",
            template="plotly_dark",
            showlegend=False
        )
        
        st.plotly_chart(fig_sev, use_container_width=True)
    
    with col_sev2:
        st.write("**Desglose:**")
        for sev, count in severity_counts.items():
            pct = (count / len(df_results)) * 100
            st.write(f"{sev}: **{count:,}** ({pct:.1f}%)")
    
    st.divider()
    
    # Tabla de anomalías
    if stats['total_anomalies'] > 0:
        st.subheader(f"Anomalías Detectadas ({stats['total_anomalies']:,})")
        
        # Filtros
        col_filter1, col_filter2 = st.columns(2)
        
        with col_filter1:
            severity_filter = st.multiselect(
                "Filtrar por severidad",
                options=df_anomalies['severity'].unique(),
                default=df_anomalies['severity'].unique()
            )
        
        with col_filter2:
            top_n = st.slider(
                "Mostrar top N anomalías",
                min_value=10,
                max_value=min(100, len(df_anomalies)),
                value=min(20, len(df_anomalies)),
                step=10
            )
        
        # Filtrar
        df_filtered = df_anomalies[df_anomalies['severity'].isin(severity_filter)].head(top_n)
        
        # Mostrar tabla
        display_cols = ['anomaly_score', 'severity', 'prediction', 'confidence']
        available_cols = [col for col in display_cols if col in df_filtered.columns]
        
        # Agregar algunas columnas originales si existen
        original_cols = [col for col in df_filtered.columns if col not in ['anomaly_score', 'severity', 'cluster', 'is_anomaly']][:5]
        all_display_cols = available_cols + original_cols
        
        st.dataframe(
            df_filtered[all_display_cols].style.background_gradient(
                subset=['anomaly_score'],
                cmap='Reds'
            ),
            use_container_width=True,
            height=400
        )
        
        # Botón de exportación
        csv = df_anomalies.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="Descargar Anomalías (CSV)",
            data=csv,
            file_name=f"anomalias_{st.session_state.df_name}",
            mime="text/csv"
        )
        
        st.divider()
        
        # Insights
        st.subheader("Insights de Anomalías")
        
        df_normal = df_results[~df_results['is_anomaly']]
        
        if len(df_normal) > 0:
            insights = get_anomaly_insights(
                df_anomalies,
                df_normal,
                df_results.columns.tolist()
            )
            
            if 'top_differentiating_features' in insights and insights['top_differentiating_features']:
                st.write("**Features que más diferencian las anomalías de logs normales:**")
                
                for feature, data in insights['top_differentiating_features'].items():
                    diff_pct = data['difference_pct']
                    direction = "↑" if diff_pct > 0 else "↓"
                    color = "red" if abs(diff_pct) > 100 else "orange"
                    
                    st.markdown(f"""
                    - **{feature}**: {direction} {abs(diff_pct):.1f}% de diferencia
                      - Promedio en anomalías: `{data['anomaly_mean']:.4f}`
                      - Promedio en normales: `{data['normal_mean']:.4f}`
                    """)
            else:
                st.info("No se encontraron diferencias significativas en las features.")
        
        st.divider()
        
        # Distribución por Tipo de Ataque
        st.subheader("Anomalías por Tipo de Ataque (Predicción)")
        
        type_anomalies = df_anomalies.groupby('prediction').size().reset_index(name='count')
        
        fig_type = px.bar(
            type_anomalies,
            x='prediction',
            y='count',
            title="Distribución de Tipos de Ataque",
            labels={'prediction': 'Tipo Predicho', 'count': 'Cantidad'},
            template="plotly_dark",
            color='prediction',
            color_discrete_map={'High': 'red', 'Medium': 'orange', 'Critical': 'darkred'}
        )
        
        st.plotly_chart(fig_type, use_container_width=True)
        
    else:
        st.success("¡Excelente! No se detectaron anomalías en este dataset.")
        st.info("Todos los logs están dentro del rango normal según el modelo entrenado.")


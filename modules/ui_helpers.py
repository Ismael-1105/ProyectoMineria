"""
Módulo de funciones auxiliares para la interfaz de usuario
"""
import streamlit as st
import numpy as np
import pandas as pd
import plotly.express as px


def show_session_state_status():
    """Muestra el estado de carga en la barra lateral"""
    if st.session_state.get('df') is not None:
        st.sidebar.success(f"✅ Datos Cargados\n({len(st.session_state.df)} filas)")
    else:
        st.sidebar.warning("⚠️ Sin datos\nCarga un archivo primero")


def show_data_statistics(df):
    """Muestra estadísticas descriptivas del dataset"""
    st.write("### 📊 Estadísticas Descriptivas")
    st.write(df.describe())
    
    st.write("### 📋 Tipos de Datos")
    st.write(df.dtypes)


def show_clustering_debug_panel(df, numeric_df, kmeans, scaler):
    """Panel de depuración con información técnica del clustering"""
    with st.expander("🔍 Panel de Depuración (Información Técnica)", expanded=False):
        st.write("**Información del Dataset:**")
        col1, col2, col3 = st.columns(3)
        col1.metric("Filas", len(df))
        col2.metric("Columnas Totales", len(df.columns))
        col3.metric("Columnas Numéricas", len(numeric_df.columns))
        
        st.write("**Columnas en el Dataset:**")
        st.code(f"{list(df.columns)}", language="python")
        
        st.write("**Columnas Numéricas Detectadas:**")
        st.code(f"{list(numeric_df.columns)}", language="python")
        
        st.write("**Columnas Esperadas por el Modelo:**")
        if scaler is not None:
            st.code(f"{list(scaler.feature_names_in_)}", language="python")
        
        st.write("**Información del Modelo KMeans:**")
        if kmeans is not None:
            col_km1, col_km2, col_km3 = st.columns(3)
            col_km1.metric("Clusters", kmeans.n_clusters)
            col_km2.metric("Características", kmeans.cluster_centers_.shape[1])
            col_km3.metric("Inercia", f"{kmeans.inertia_:.2f}")
        
        st.write("**Primeras Filas del Dataset Numérico:**")
        st.dataframe(numeric_df.head())


def show_cluster_statistics(labels, kmeans):
    """Muestra estadísticas de distribución de clusters"""
    st.subheader("📊 Estadísticas de Clusters")
    cluster_stats = pd.DataFrame({
        'Cluster': range(kmeans.n_clusters),
        'Eventos': [np.sum(labels == i) for i in range(kmeans.n_clusters)],
        'Porcentaje': [f"{(np.sum(labels == i)/len(labels))*100:.2f}%" for i in range(kmeans.n_clusters)]
    })
    st.dataframe(cluster_stats, use_container_width=True)
    
    # Gráfico de distribución
    fig_cluster_dist = px.bar(
        cluster_stats,
        x='Cluster',
        y='Eventos',
        title='Distribución de Eventos por Cluster',
        color='Cluster',
        template='plotly_dark'
    )
    st.plotly_chart(fig_cluster_dist, use_container_width=True)


def show_anomaly_metrics(df, anomalies):
    """Muestra métricas resumidas de anomalías"""
    normal = df[df['Is_Anomaly'] == False]
    st.subheader("📊 Resumen de Resultados")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Eventos", f"{len(df):,}")
    c2.metric("✅ Normales", len(normal), delta=None)
    c3.metric("⚠️ Anomalías", len(anomalies), delta_color="inverse")
    c4.metric("% Anómalo", f"{(len(anomalies)/len(df))*100:.2f}%")
    
    # Gráfico de proporción
    fig_pie = px.pie(
        values=[len(normal), len(anomalies)],
        names=["Tráfico Normal", "Anomalías Detectadas"],
        color_discrete_sequence=["#1f77b4", "#ff7f0e"],
        title="Proporción de Eventos",
        template="plotly_dark"
    )
    st.plotly_chart(fig_pie, use_container_width=True)


def show_anomalies_table(anomalies):
    """Muestra tabla de anomalías detectadas"""
    if len(anomalies) > 0:
        st.subheader("🚨 Eventos Anómalos Detectados")
        st.write(f"Se encontraron **{len(anomalies)}** eventos sospechosos:")
        
        anomalies_display = anomalies.copy()
        anomalies_display['Anomaly_Score'] = anomalies_display['Anomaly_Score'].apply(lambda x: f"{x:.4f}")
        st.dataframe(
            anomalies_display.style.background_gradient(subset=['Anomaly_Score'], cmap='Reds'),
            use_container_width=True,
            height=400
        )
    else:
        st.success("✅ No se detectaron anomalías con el umbral actual. El tráfico parece normal.")
        st.info("💡 Si crees que debería haber anomalías, intenta **bajar el umbral** para ser más sensible.")


def show_severity_distribution(anomalies):
    """Muestra gráfico de distribución de severidad"""
    if len(anomalies) > 0:
        st.subheader("Distribución de Severidad")
        severity_counts = anomalies['Severity'].value_counts().sort_index()
        fig_sev = px.bar(
            x=severity_counts.index, 
            y=severity_counts.values,
            title="Anomalías por Nivel de Severidad",
            labels={"x": "Severidad", "y": "Cantidad"},
            color=severity_counts.index,
            color_discrete_map={"🟢 Baja": "#1f77b4", "🟡 Media": "#ff7f0e", "🔴 Alta": "#d62728"},
            template="plotly_dark"
        )
        st.plotly_chart(fig_sev, use_container_width=True)
        
        st.write("### 📋 Interpretación por Severidad:")
        st.write("""
        - **🟢 Baja**: Eventos ligeramente atípicos, probablemente comportamiento inusual pero no necesariamente malicioso
        - **🟡 Media**: Eventos claramente anómalos que merecen investigación
        - **🔴 Alta**: Eventos muy atípicos, alta probabilidad de amenaza. ¡Requiere acción inmediata!
        """)

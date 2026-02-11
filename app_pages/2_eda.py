"""
Página: Análisis Exploratorio (EDA)
Visualiza distribuciones, boxplots y correlaciones
"""
import streamlit as st
import numpy as np
import plotly.express as px
from modules.analysis import plot_correlation_matrix


def show():
    """Renderiza la página de EDA"""
    st.header("Análisis Exploratorio de Datos (EDA)")
    
    if st.session_state.df is None:
        st.error("Primero carga un dataset en la sección 'Carga de Datos'.")
    else:
        df = st.session_state.df
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Distribuciones (Histograma)")
            column = st.selectbox("Selecciona Columna para Histograma", df.columns)
            fig_hist = px.histogram(df, x=column, template="plotly_dark", title=f"Distribución de {column}")
            st.plotly_chart(fig_hist, use_container_width=True)
            st.caption(f"**Interpretación:** Muestra la frecuencia de valores de {column}. Picos inusuales pueden indicar anomalías o tipos de tráfico específicos.")

        with col2:
            st.subheader("Boxplot (Detección de Outliers)")
            fig_box = px.box(df, y=column, template="plotly_dark", title=f"Boxplot de {column}")
            st.plotly_chart(fig_box, use_container_width=True)
            st.caption(f"**Interpretación:** Los puntos fuera de los 'bigotes' son estadísticamente atípicos (outliers).")

        st.divider()
        st.subheader("Matriz de Correlación")
        fig_corr = plot_correlation_matrix(df.select_dtypes(include=np.number))
        st.plotly_chart(fig_corr, use_container_width=True)
        st.caption("**Interpretación:** Muestra qué características están relacionadas. Colores oscuros/rojos indican fuerte correlación. Esto ayuda a entender redundancia en los datos.")

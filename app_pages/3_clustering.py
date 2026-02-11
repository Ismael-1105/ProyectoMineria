"""
Página: Clusterización
Esta funcionalidad ha sido deshabilitada al usar el modelo Random Forest.
"""
import streamlit as st

def show():
    """Renderiza el mensaje de página deshabilitada"""
    st.header("🧩 Clusterización No Supervisada")
    
    st.warning("⚠️ Esta funcionalidad no está disponible con el modelo actual.")
    st.info("""
    El sistema está operando en modo **Supervisado (Random Forest)**. 
    
    La clusterización (K-Means) es una técnica no supervisada que requiere un modelo diferente.
    Para ver los resultados del modelo actual, por favor dirígete a la sección de **Detección de Anomalías**.
    """)

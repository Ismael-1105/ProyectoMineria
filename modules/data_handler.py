"""
Módulo de manejo de datos y carga de modelos
"""
import pandas as pd
import streamlit as st
from joblib import load


@st.cache_data
def load_data(uploaded_file):
    """Carga un archivo CSV y lo convierte en DataFrame"""
    if uploaded_file is not None:
        try:
            df = pd.read_csv(uploaded_file)
            return df
        except Exception as e:
            st.error(f"Error al cargar el archivo: {e}")
            return None
    return None


@st.cache_resource
def load_models():
    """
    Carga los modelos pre-entrenados (Random Forest y StandardScaler)
    
    Returns:
        tuple: (model, scaler) o (None, None) si hay error
    """
    try:
        model = load('ids_random_forest_model.joblib')
        scaler = load('scaler.joblib')
        
        # Validar que los modelos se cargaron correctamente
        if model is None or scaler is None:
            st.error("❌ Error: Los modelos se cargaron pero están vacíos")
            return None, None
        
        # Mostrar información de los modelos cargados (solo en debug)
        st.sidebar.success(f"✅ Modelo RF cargado: {len(model.classes_)} clases")
        
        return model, scaler
        
    except FileNotFoundError as e:
        st.error(f"❌ Archivo no encontrado: {e.filename}")
        st.warning("Por favor, asegúrese de que 'ids_random_forest_model.joblib' y 'scaler.joblib' existan en la raíz del proyecto.")
        return None, None
    except Exception as e:
        st.error(f"❌ Error al cargar modelos: {str(e)}")
        return None, None

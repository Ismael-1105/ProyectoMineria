"""
Archivo principal de la aplicación Streamlit
Configura la interfaz y navega entre páginas
"""
import streamlit as st
import sys
from pathlib import Path
from modules.data_handler import load_models
from modules.ui_helpers import show_session_state_status

# Agregar carpeta app_pages al path
pages_dir = Path(__file__).parent / "app_pages"
sys.path.insert(0, str(pages_dir))

# Importar páginas con importlib para evitar problema con nombres que empiezan con números
import importlib
page_carga = importlib.import_module('1_carga_datos')
page_eda = importlib.import_module('2_eda')
page_clustering = importlib.import_module('3_clustering')
page_anomalias = importlib.import_module('4_anomalias')
page_api = importlib.import_module('5_api')
page_conclusiones = importlib.import_module('6_conclusiones')
page_graylog_monitoring = importlib.import_module('7_graylog_monitoring')

# Configuración de página
st.set_page_config(
    page_title="IDS - Sistema Inteligente de Detección de Intrusos",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicializar estado global
if 'df' not in st.session_state:
    st.session_state.df = None
if 'df_name' not in st.session_state:
    st.session_state.df_name = None
if 'df_raw' not in st.session_state:
    st.session_state.df_raw = None
if 'anomaly_results' not in st.session_state:
    st.session_state.anomaly_results = None

# Cargar modelos
model, scaler = load_models()
st.session_state.model = model
st.session_state.scaler = scaler

# --- ENCABEZADO PRINCIPAL ---
st.title("Sistema Inteligente de Detección de Intrusos (IDS)")
st.markdown("""
> **Sistema basado en Clusterización K-Means y Detección de Anomalías.**
> Este frontend permite analizar tráfico de red, detectar comportamientos anómalos y visualizar patrones ocultos mediante minería de datos.
""")

# --- SIDEBAR ---
st.sidebar.image("https://img.icons8.com/fluency/96/security-shield-green.png", width=100)
st.sidebar.title("Estado del Sistema")

show_session_state_status()

# --- MENÚ DE NAVEGACIÓN ---
st.sidebar.markdown("---")
st.sidebar.subheader("Navegación")

# Definir páginas
pages = [
    ("carga_datos", "Carga de Datos"),
    ("eda", "Análisis Exploratorio"),
    # ("clustering", "Clusterización"), # Deshabilitado para RF
    ("anomalias", "Detección de Anomalías"),
    ("api", "Predicción API"),
    ("graylog_monitoring", "Monitor en Vivo"),
    ("conclusiones", "Conclusiones")
]

# Crear botones de navegación
for page_id, name in pages:
    # Resaltar página actual
    if st.session_state.get('current_page', 'carga_datos') == page_id:
        st.sidebar.success(f"**{name}** ← Actual")
    else:
        if st.sidebar.button(f"{name}", key=f"nav_{page_id}", use_container_width=True):
            st.session_state.current_page = page_id
            st.rerun()

if 'current_page' not in st.session_state:
    st.session_state.current_page = "carga_datos"

if st.session_state.current_page == "carga_datos":
    page_carga.show()
elif st.session_state.current_page == "eda":
    page_eda.show()
# elif st.session_state.current_page == "clustering":
#     page_clustering.show()
elif st.session_state.current_page == "anomalias":
    page_anomalias.show()
elif st.session_state.current_page == "api":
    page_api.show()
elif st.session_state.current_page == "conclusiones":
    page_conclusiones.show()
elif st.session_state.current_page == "graylog_monitoring":
    page_graylog_monitoring.show()
else:
    page_carga.show()


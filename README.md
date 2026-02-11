# 🛡️ IDS - Sistema Inteligente de Detección de Intrusos

Sistema modularizado para análisis de tráfico de red, clusterización y detección de anomalías usando K-Means.

---

## � Tabla de Contenidos

1. [Estructura del Proyecto](#-estructura-del-proyecto)
2. [Cómo Ejecutar](#-cómo-ejecutar)
3. [Documentación de Módulos](#-documentación-de-módulos)
4. [Flujo de Trabajo](#-flujo-de-trabajo)
5. [Arquitectura y Flujo de Datos](#-arquitectura-y-flujo-de-datos)
6. [Guía de Extensión](#-guía-de-extensión)
7. [Troubleshooting](#-troubleshooting)
8. [Contacto](#-contacto)

---

## 📁 Estructura del Proyecto

```
Proyecto_miner/
│
├── 📄 app.py                        # Archivo principal - PUNTO DE ENTRADA
├── 📄 deepseek_api.py               # Integración con API DeepSeek
├── 📄 requirements.txt              # Dependencias del proyecto
├── 📄 utils.py                      # [Deprecated] Funciones antiguas
│
├── 🤖 Modelos Pre-entrenados
│   ├── kmeans_model.joblib
│   └── scaler.joblib
│
├── 📦 modules/                      # MÓDULOS DE FUNCIONALIDAD
│   ├── __init__.py
│   ├── data_handler.py              # Carga de datos y modelos
│   ├── analysis.py                  # Análisis y anomalías
│   └── ui_helpers.py                # Helpers de interfaz
│
└── 📄 pages/                        # PÁGINAS DE LA APP
    ├── __init__.py
    ├── 1_carga_datos.py             # Carga de archivos
    ├── 2_eda.py                     # Análisis exploratorio
    ├── 3_clustering.py              # Visualización de clusters
    ├── 4_anomalias.py               # Detección de anomalías
    ├── 5_api.py                     # Predicción con IA
    └── 6_conclusiones.py            # Resumen y recomendaciones
```

### Descripción de Módulos

#### `modules/data_handler.py`
Maneja la carga y almacenamiento de datos

- `load_data(uploaded_file)`: Carga archivos CSV
- `load_models()`: Carga modelos pre-entrenados (K-Means y Scaler)

#### `modules/analysis.py`
Realiza análisis y cálculos de anomalías

- `calculate_anomaly_score()`: Calcula scores de anomalía
- `plot_correlation_matrix()`: Visualiza matriz de correlación
- `plot_clusters_2d()`: Visualización PCA 2D de clusters
- `get_feature_importance_text()`: Interpretación de centroides
- `classify_severity()`: Clasifica anomalías por severidad

#### `modules/ui_helpers.py`
Funciones auxiliares para la interfaz de usuario

- `show_session_state_status()`: Muestra estado en sidebar
- `show_data_statistics()`: Muestra estadísticas del dataset
- `show_clustering_debug_panel()`: Panel de depuración de clustering
- `show_cluster_statistics()`: Estadísticas de clusters
- `show_anomaly_metrics()`: Métricas de anomalías detectadas
- `show_anomalies_table()`: Tabla interactiva de anomalías
- `show_severity_distribution()`: Gráfico de distribución de severidad

---

## 🚀 Cómo Ejecutar

### Requisitos Previos
```bash
python --version  # Python 3.8+
pip install -r requirements.txt
```

### Ejecutar la Aplicación
```bash
streamlit run app.py
```

La app se abrirá en: `http://localhost:8501`

---

## 📚 Documentación de Módulos

### Tabla de Funciones por Módulo

| Módulo | Función | Descripción |
|--------|---------|-------------|
| **data_handler** | `load_data(uploaded_file)` | Carga archivos CSV |
| **data_handler** | `load_models()` | Carga modelos K-Means y Scaler |
| **analysis** | `calculate_anomaly_score()` | Calcula scores de anomalía |
| **analysis** | `plot_correlation_matrix()` | Matriz de correlación |
| **analysis** | `plot_clusters_2d()` | Visualización PCA 2D |
| **analysis** | `classify_severity()` | Clasifica por severidad |
| **analysis** | `get_feature_importance_text()` | Interpretación de centroides |
| **ui_helpers** | `show_session_state_status()` | Estado del sidebar |
| **ui_helpers** | `show_data_statistics()` | Estadísticas básicas |
| **ui_helpers** | `show_clustering_debug_panel()` | Panel de depuración |
| **ui_helpers** | `show_anomaly_metrics()` | Métricas de anomalías |
| **ui_helpers** | `show_anomalies_table()` | Tabla de anomalías |

---

## 🔄 Flujo de Trabajo

1. **📂 Carga de Datos**: Sube un archivo CSV con tráfico de red
2. **📊 EDA**: Explora distribuciones y correlaciones
3. **🧩 Clustering**: Visualiza los clusters encontrados
4. **🚨 Anomalías**: Detecta eventos sospechosos
5. **🤖 API**: Envía logs a DeepSeek para análisis IA
6. **📌 Conclusiones**: Resumen y recomendaciones

---

## 🏗️ Arquitectura y Flujo de Datos

### Arquitectura General

```
┌─────────────────────────────────────────────────────────────┐
│                      APP.PY (MAIN)                          │
│                   Punto de Entrada                          │
└──────────────────────┬──────────────────────────────────────┘
                       │
           ┌───────────┴───────────┐
           │                       │
           ▼                       ▼
    ┌──────────────┐        ┌──────────────┐
    │  modules/    │        │   pages/     │
    │ FUNCIONES    │        │  PÁGINAS     │
    └──────────────┘        └──────────────┘
           │                       │
      ┌────┼────┬────────┐    ┌────┼────┬────────┐
      │    │    │        │    │    │    │        │
      ▼    ▼    ▼        ▼    ▼    ▼    ▼        ▼
     DH   AN   UH       P1   P2   P3   P4   P5   P6


DH = data_handler.py      P1 = 1_carga_datos.py
AN = analysis.py          P2 = 2_eda.py
UH = ui_helpers.py        P3 = 3_clustering.py
                          P4 = 4_anomalias.py
                          P5 = 5_api.py
                          P6 = 6_conclusiones.py
```

### Flujo de Datos Detallado

```
1. USUARIO INICIA APP
    │
    ▼
2. app.py CARGA
    │
    ├─ Importa módulos de modules/
    ├─ Carga modelos (K-Means, Scaler)
    ├─ Inicializa session_state
    └─ Muestra sidebar
    │
    ▼
3. USUARIO SELECCIONA PÁGINA
    │
    ├─ 📂 Carga de Datos (1_carga_datos.py)
    │   └─ Usa: data_handler.load_data()
    │
    ├─ 📊 EDA (2_eda.py)
    │   └─ Usa: analysis.plot_correlation_matrix()
    │
    ├─ 🧩 Clustering (3_clustering.py)
    │   └─ Usa: analysis.calculate_anomaly_score()
    │           analysis.plot_clusters_2d()
    │           ui_helpers.show_cluster_statistics()
    │
    ├─ 🚨 Anomalías (4_anomalias.py)
    │   └─ Usa: analysis.calculate_anomaly_score()
    │           analysis.classify_severity()
    │           ui_helpers.show_anomaly_metrics()
    │
    ├─ 🤖 API (5_api.py)
    │   └─ Usa: deepseek_api.chat()
    │
    └─ 📌 Conclusiones (6_conclusiones.py)
        └─ Solo HTML/Markdown
    │
    ▼
4. PROCESAR DATOS
    │
    ├─ Cargar dataset
    ├─ Validar columnas
    ├─ Calcular anomalías
    ├─ Visualizar resultados
    └─ Guardar en session_state
    │
    ▼
5. MOSTRAR RESULTADOS
    │
    ├─ Gráficos interactivos (Plotly)
    ├─ Tablas formateadas (Streamlit)
    ├─ Métricas (st.metric)
    └─ Descargas (CSV)
```

### Dependencias entre Módulos

```
app.py
├── modules/data_handler.py
│   ├── pandas
│   ├── joblib (load)
│   └── streamlit (@st.cache_*)
│
├── modules/analysis.py
│   ├── numpy
│   ├── pandas
│   ├── plotly.express
│   ├── sklearn.decomposition (PCA)
│   └── streamlit
│
├── modules/ui_helpers.py
│   ├── streamlit
│   ├── numpy
│   ├── pandas
│   └── plotly.express
│
└── pages/*.py
    ├── Cada página importa los módulos que necesita
    ├── Cada página define función show()
    └── Pueden reutilizar funciones de modules/
```

### Flujo de Estado Global

```
st.session_state (app.py)
│
├─ df: DataFrame con datos cargados
├─ df_name: Nombre del archivo
├─ kmeans: Modelo K-Means
└─ scaler: StandardScaler

Acceso desde cualquier página:
  st.session_state.df
  st.session_state.kmeans
  ...
```

---

## 🛠️ Guía de Extensión

### Caso 1: Agregar Nueva Función de Análisis

**Problema**: Quiero agregar exportación a Excel

#### Paso 1: Agregar función a `modules/analysis.py`

```python
# modules/analysis.py

import pandas as pd

def export_to_excel(df, filename="export.xlsx"):
    """
    Exporta un DataFrame a Excel con formato
    
    Args:
        df: DataFrame a exportar
        filename: Nombre del archivo
    
    Returns:
        bytes: Contenido del archivo Excel
    """
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Datos')
        
        # Formatear (opcional)
        workbook = writer.book
        worksheet = writer.sheets['Datos']
        for idx, col in enumerate(df.columns, 1):
            worksheet.column_dimensions[chr(64 + idx)].width = 15
    
    with open(filename, 'rb') as f:
        return f.read()
```

#### Paso 2: Importar en la página donde usarla

```python
# pages/4_anomalias.py

import streamlit as st
from modules.analysis import export_to_excel

def show():
    # ... código existente ...
    
    if st.button("📊 Exportar a Excel"):
        excel_data = export_to_excel(df, "anomalias.xlsx")
        st.download_button(
            "⬇️ Descargar Excel",
            data=excel_data,
            file_name="anomalias.xlsx",
            mime="application/vnd.ms-excel"
        )
```

---

### Caso 2: Agregar Nueva Página Completa

**Problema**: Quiero agregar página de "Configuración"

#### Paso 1: Crear `pages/7_configuracion.py`

```python
# pages/7_configuracion.py
"""
Página: Configuración
Permite ajustar parámetros del sistema
"""
import streamlit as st

def show():
    """Renderiza la página de configuración"""
    st.header("⚙️ Configuración del Sistema")
    
    # Sección 1: Parámetros de K-Means
    st.subheader("🧩 Parámetros K-Means")
    n_clusters = st.number_input("Número de clusters", min_value=2, max_value=10, value=5)
    random_state = st.number_input("Random state", min_value=0, max_value=100, value=42)
    
    # Sección 2: Parámetros de Anomalías
    st.subheader("🚨 Parámetros de Detección")
    sensitivity = st.slider("Sensibilidad", min_value=0.0, max_value=1.0, value=0.95)
    
    # Sección 3: Guardar configuración
    if st.button("💾 Guardar Configuración"):
        st.session_state.config = {
            'n_clusters': n_clusters,
            'random_state': random_state,
            'sensitivity': sensitivity
        }
        st.success("✅ Configuración guardada")
    
    # Mostrar configuración actual
    if 'config' in st.session_state:
        st.info(f"Configuración actual: {st.session_state.config}")
```

#### Paso 2: Modificar `app.py`

```python
# En la sección de importes
import importlib
page_configuracion = importlib.import_module('7_configuracion')

# En options
options = [
    "📂 Carga de Datos",
    "📊 Análisis Exploratorio (EDA)",
    "🧩 Clusterización K-Means",
    "🚨 Detección de Anomalías",
    "🤖 Predicción via API",
    "⚙️ Configuración",      # ← Nueva opción
    "📌 Conclusiones"
]

# En router
elif choice == options[5]:  # Ajustar índice
    page_configuracion.show()
elif choice == options[6]:
    page_conclusiones.show()
```

---

### Caso 3: Agregar Helper de UI

**Problema**: Necesito reutilizar un gráfico personalizado

#### Paso 1: Agregar a `modules/ui_helpers.py`

```python
# modules/ui_helpers.py

import plotly.express as px
import streamlit as st

def show_custom_heatmap(data, title="Heatmap"):
    """Muestra un heatmap personalizado"""
    fig = px.imshow(
        data,
        color_continuous_scale='Viridis',
        title=title,
        template='plotly_dark'
    )
    st.plotly_chart(fig, use_container_width=True)
```

#### Paso 2: Usar en cualquier página

```python
# pages/2_eda.py

from modules.ui_helpers import show_custom_heatmap

# En la función show()
show_custom_heatmap(correlation_matrix, "Mi Heatmap")
```

---

### Caso 4: Agregar Caché para Optimización

**Problema**: Cálculos lentos que se repiten

```python
# modules/analysis.py

import streamlit as st

@st.cache_data
def slow_calculation(data):
    """
    Cálculo lento con caché
    Se ejecuta solo una vez
    """
    # Simulación de cálculo pesado
    result = data.apply(expensive_function)
    return result

# Usar en página
from modules.analysis import slow_calculation

resultado = slow_calculation(df)  # Rápido después de 1ª ejecución
```

---

### Caso 5: Agregar Función de Validación

**Problema**: Validar datos de entrada en múltiples páginas

#### Paso 1: Crear en `modules/data_handler.py`

```python
# modules/data_handler.py

import streamlit as st

def validate_csv(df):
    """
    Valida un DataFrame
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if df is None:
        return False, "DataFrame vacío"
    
    if len(df) == 0:
        return False, "DataFrame sin filas"
    
    numeric_cols = df.select_dtypes(include=['number']).columns
    if len(numeric_cols) == 0:
        return False, "No hay columnas numéricas"
    
    return True, "Válido"
```

#### Paso 2: Usar en páginas

```python
# pages/1_carga_datos.py

from modules.data_handler import validate_csv

if st.session_state.df is not None:
    is_valid, msg = validate_csv(st.session_state.df)
    
    if is_valid:
        st.success(f"✅ {msg}")
    else:
        st.error(f"❌ {msg}")
```

---

### Caso 6: Agregar Logging

**Problema**: Rastrear eventos y errores

```python
# modules/logger.py (nuevo archivo)

import logging
import streamlit as st
from datetime import datetime

def setup_logger(name="IDS"):
    """Configura logging para la app"""
    logger = logging.getLogger(name)
    handler = logging.FileHandler('app.log')
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger

logger = setup_logger()

# Usar en funciones
def process_data(df):
    logger.info(f"Procesando {len(df)} filas")
    try:
        # Tu código
        logger.info("Procesamiento exitoso")
    except Exception as e:
        logger.error(f"Error: {e}")
```

---

### Checklist para Agregar Nueva Funcionalidad

- [ ] ¿Es reutilizable? → Agregar a `modules/`
- [ ] ¿Es específica de una página? → Definir en `pages/`
- [ ] ¿Necesita caché? → Usar `@st.cache_data` o `@st.cache_resource`
- [ ] ¿Valida entrada? → Agregar validación en `data_handler.py`
- [ ] ¿Muestra en UI? → Usar función de `ui_helpers.py`
- [ ] ¿Nueva página? → Crear en `pages/` e importar en `app.py`
- [ ] ¿Está documentada? → Agregar docstrings
- [ ] ¿Se testea? → Crear test_*.py

---

### Comandos Útiles

```bash
# Ejecutar con logging
streamlit run app.py --logger.level=debug

# Limpiar caché
rm -rf .streamlit/cache/* __pycache__ .pytest_cache

# Ejecutar tests
pytest tests/

# Generar documentación
pdoc --html --output-dir docs modules/
```

---

## ✅ Ventajas de la Modularización

| Ventaja | Beneficio |
|---------|-----------|
| **Separación de responsabilidades** | Código más limpio y organizado |
| **Reutilización de código** | Una función, múltiples usos |
| **Fácil mantenimiento** | Cambios localizados |
| **Escalabilidad** | Agregar nuevas páginas fácilmente |
| **Testabilidad** | Módulos independientes |

---

## 📝 Notas Importantes

- El archivo `utils.py` es heredado. Se recomienda usar los módulos nuevos
- El archivo `app_old.py` es un backup de la versión anterior (monolítica)
- La documentación completa está integrada en este README

---

## 🐛 Troubleshooting

**Error: "Modelos no encontrados"**
- Verificar que `kmeans_model.joblib` y `scaler.joblib` existan en la raíz

**Error al subir CSV**
- Asegurar que el CSV tenga columnas numéricas
- Los nombres de columnas deben coincidir con las esperadas

**Problemas de importación**
- Limpiar caché: `rm -rf __pycache__` (Linux/Mac) o `rmdir /s __pycache__` (Windows)
- Reinstalar dependencias: `pip install -r requirements.txt`

---

## 📧 Contacto

Para reportar bugs o sugerencias, contacta al equipo de desarrollo.

---

**Última actualización**: 2026-02-04

**¡Ahora estás listo para usar y extender el proyecto de forma modular y profesional!** 🚀

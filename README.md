# 🛡️ IDS - Sistema Inteligente de Detección de Intrusos

Sistema modularizado para análisis de tráfico de red, clusterización y detección de anomalías usando K-Means.

---

## 📋 Tabla de Contenidos

1. [Estructura](#estructura)
2. [Instalación](#instalación)
3. [Módulos](#módulos)
4. [Flujo de Trabajo](#flujo-de-trabajo)
5. [Extender el Proyecto](#extender-el-proyecto)
6. [Troubleshooting](#troubleshooting)

---

## Estructura

```
Proyecto_miner/
├── app.py                      # Punto de entrada
├── requirements.txt
├── modules/                    # Funcionalidad reutilizable
│   ├── data_handler.py         # Carga de datos y modelos
│   ├── analysis.py             # Análisis y anomalías
│   └── ui_helpers.py           # Componentes UI
├── app_pages/                  # Páginas interactivas
│   ├── 1_carga_datos.py
│   ├── 2_eda.py
│   ├── 3_clustering.py
│   ├── 4_anomalias.py
│   ├── 5_api.py
│   └── 6_conclusiones.py
├── *.joblib                    # Modelos pre-entrenados
└── logs_dump/                  # Logs y dumps
```

---

## Instalación

```bash
pip install -r requirements.txt
streamlit run app.py
```

Abre: `http://localhost:8501`

---

## Módulos

| Módulo | Función |
|--------|---------|
| **data_handler** | `load_data()` - Carga CSV<br>`load_models()` - Carga K-Means y Scaler |
| **analysis** | `calculate_anomaly_score()` - Calcula anomalías<br>`plot_correlation_matrix()` - Matriz de correlación<br>`plot_clusters_2d()` - Visualización PCA<br>`classify_severity()` - Clasifica por severidad |
| **ui_helpers** | Componentes visuales (tablas, gráficos, métricas) |

---

## Flujo de Trabajo

1. **Carga de Datos** - Sube CSV con tráfico de red
2. **EDA** - Explora distribuciones y correlaciones
3. **Clustering** - Visualiza clusters K-Means
4. **Anomalías** - Detecta eventos sospechosos
5. **API** - Análisis con IA (DeepSeek)
6. **Conclusiones** - Resumen y recomendaciones

---

## Extender el Proyecto

### Agregar función de análisis

Agregar a `modules/analysis.py`:
```python
def new_analysis(df):
    """Tu función aquí"""
    return result
```

Usar en página:
```python
from modules.analysis import new_analysis
result = new_analysis(st.session_state.df)
```

### Agregar nueva página

1. Crear `app_pages/N_nombre.py` con función `show()`
2. Importar en `app.py` y agregar a opciones del menú

### Reutilizar código UI

Agregar helper a `modules/ui_helpers.py` e importar en páginas.

---

## Troubleshooting

| Error | Solución |
|-------|----------|
| "Modelos no encontrados" | Verificar `*.joblib` en la raíz |
| Error al cargar CSV | CSV debe tener columnas numéricas |
| Problemas de importación | `pip install -r requirements.txt` |

---

**Última actualización**: 2026-02-22

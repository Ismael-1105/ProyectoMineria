"""
Módulo de preprocesamiento de logs
Limpieza, transformación y extracción de características
"""
import pandas as pd
import numpy as np
import streamlit as st
from sklearn.preprocessing import LabelEncoder


def clean_logs(df):
    """
    Limpia datos crudos de logs
    
    Args:
        df: DataFrame con logs crudos
    
    Returns:
        DataFrame limpio
    """
    df = df.copy()
    
    # 1. Pre-procesamiento: Convertir listas a cadenas para evitar errores de hash (unhashable type: list)
    for col in df.columns:
        if df[col].apply(lambda x: isinstance(x, list)).any():
            df[col] = df[col].apply(lambda x: str(x) if isinstance(x, list) else x)

    # 2. Eliminar duplicados
    initial_rows = len(df)
    df = df.drop_duplicates()
    duplicates_removed = initial_rows - len(df)
    
    if duplicates_removed > 0:
        st.info(f"🧹 Eliminados {duplicates_removed} registros duplicados")
    
    # 2. Manejar valores nulos
    # Eliminar filas con >50% de valores nulos
    threshold = len(df.columns) * 0.5
    df_before_null = len(df)
    df = df.dropna(thresh=threshold)
    null_rows_removed = df_before_null - len(df)
    
    if null_rows_removed > 0:
        st.info(f"🧹 Eliminadas {null_rows_removed} filas con >50% valores nulos")
    
    # Imputar valores nulos en columnas numéricas con la mediana
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].median())
    
    # Imputar valores nulos en columnas categóricas con la moda
    cat_cols = df.select_dtypes(include=['object']).columns
    for col in cat_cols:
        if df[col].isnull().any():
            mode_val = df[col].mode()[0] if not df[col].mode().empty else 'UNKNOWN'
            df[col] = df[col].fillna(mode_val)
    
    # 3. Normalizar nombres de columnas
    df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('-', '_')
    
    # 4. Eliminar columnas con varianza cero (todas iguales)
    for col in df.select_dtypes(include=[np.number]).columns:
        if df[col].nunique() == 1:
            df = df.drop(col, axis=1)
            st.info(f"🧹 Eliminada columna '{col}' (varianza cero)")
    
    return df


def extract_features(df):
    """
    Extrae características numéricas de logs
    
    Args:
        df: DataFrame limpio
    
    Returns:
        DataFrame con solo features numéricas
    """
    df = df.copy()
    features_created = []
    
    # 1. Convertir timestamps a features si existe
    timestamp_cols = [col for col in df.columns if 'time' in col.lower() or 'date' in col.lower()]
    
    for col in timestamp_cols:
        try:
            df[col] = pd.to_datetime(df[col], errors='coerce')
            df[f'{col}_hour'] = df[col].dt.hour
            df[f'{col}_day_of_week'] = df[col].dt.dayofweek
            df[f'{col}_is_weekend'] = df[col].dt.dayofweek.isin([5, 6]).astype(int)
            df[f'{col}_month'] = df[col].dt.month
            df = df.drop(col, axis=1)
            features_created.append(f"{col} → hour, day_of_week, is_weekend, month")
        except:
            pass
    
    # 2. Codificar variables categóricas
    cat_cols = df.select_dtypes(include=['object', 'category']).columns
    
    for col in cat_cols:
        try:
            # Label Encoding para categóricas
            le = LabelEncoder()
            df[f'{col}_encoded'] = le.fit_transform(df[col].astype(str))
            df = df.drop(col, axis=1)
            features_created.append(f"{col} → encoded")
        except:
            df = df.drop(col, axis=1)
    
    # 3. Crear features derivadas comunes en logs
    # Ejemplo: si hay bytes_sent y duration, calcular throughput
    if 'bytes_sent' in df.columns and 'duration' in df.columns:
        df['throughput'] = df['bytes_sent'] / (df['duration'] + 1)
        features_created.append("throughput (bytes_sent/duration)")
    
    # 4. Convertir booleanos a numéricos
    bool_cols = df.select_dtypes(include=['bool']).columns
    for col in bool_cols:
        df[col] = df[col].astype(int)
    
    # 5. Asegurar que todo sea numérico
    df = df.select_dtypes(include=[np.number])
    
    if features_created:
        with st.expander("✨ Features creadas", expanded=False):
            for feat in features_created:
                st.write(f"- {feat}")
    
    return df


def validate_log_format(df):
    """
    Valida formato básico de logs
    
    Args:
        df: DataFrame a validar
    
    Returns:
        tuple: (is_valid, list_of_errors)
    """
    errors = []
    
    # Verificar que no esté vacío
    if df.empty:
        errors.append("❌ DataFrame vacío")
        return False, errors
    
    # Verificar que tenga al menos algunas filas
    if len(df) < 10:
        errors.append(f"⚠️ Dataset muy pequeño ({len(df)} filas). Se recomienda al menos 10 registros.")
    
    # Verificar que tenga columnas
    if len(df.columns) == 0:
        errors.append("❌ No hay columnas en el dataset")
        return False, errors
    
    # Verificar que tenga al menos algunas columnas numéricas
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    if len(numeric_cols) == 0:
        errors.append("⚠️ No se detectaron columnas numéricas. Se intentará convertir.")
    
    return len(errors) == 0, errors


def prepare_for_model(df, scaler):
    """
    Prepara datos para el modelo (alinea con features esperadas)
    
    Args:
        df: DataFrame con features extraídas
        scaler: Scaler pre-entrenado con feature_names_in_
    
    Returns:
        DataFrame alineado con features del modelo
    """
    df = df.copy()  # Asegurar copia
    expected_features = scaler.feature_names_in_
    
    # Verificar qué features faltan
    missing_features = [f for f in expected_features if f not in df.columns]
    
    # Verificar qué features sobran
    extra_features = [f for f in df.columns if f not in expected_features]
    
    if missing_features:
        st.warning(f"⚠️ Features faltantes: {len(missing_features)}")
        with st.expander("Ver features faltantes"):
            st.write(missing_features)
        
        # Agregar features faltantes con valor 0
        for feat in missing_features:
            df[feat] = 0
    
    if extra_features:
        st.info(f"ℹ️ Features adicionales (serán ignoradas): {len(extra_features)}")
        with st.expander("Ver features adicionales"):
            st.write(extra_features)
    
    # Seleccionar solo las features esperadas en el orden correcto
    df_prepared = df[list(expected_features)].copy()
    
    # Verificación de seguridad
    if len(df_prepared.columns) != len(expected_features):
        st.error(f"❌ Error: Se esperaban {len(expected_features)} features, pero se tienen {len(df_prepared.columns)}")
        st.write("Features esperadas:", list(expected_features))
        st.write("Features obtenidas:", list(df_prepared.columns))
    
    return df_prepared


def get_preprocessing_summary(df_original, df_clean, df_features):
    """
    Genera resumen del preprocesamiento
    
    Args:
        df_original: DataFrame original
        df_clean: DataFrame después de limpieza
        df_features: DataFrame final con features
    
    Returns:
        dict con estadísticas
    """
    return {
        'original_rows': len(df_original),
        'original_cols': len(df_original.columns),
        'clean_rows': len(df_clean),
        'clean_cols': len(df_clean.columns),
        'final_rows': len(df_features),
        'final_features': len(df_features.columns),
        'rows_removed': len(df_original) - len(df_features),
        'features_created': len(df_features.columns) - len(df_original.select_dtypes(include=[np.number]).columns)
    }

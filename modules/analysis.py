"""
Módulo de análisis y cálculo de anomalías (Adaptado para Random Forest Supervisado)
"""
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

def prepare_features_for_model(df, model, scaler):
    """
    Alinea las features del DataFrame con lo que espera el modelo.
    Estrategia: Feature Mismatch Resolution (Zero-Padding)
    """
    # 1. Obtener features esperadas
    expected_features = getattr(model, "feature_names_in_", None)
    if expected_features is None and scaler is not None:
         expected_features = getattr(scaler, "feature_names_in_", None)
         
    if expected_features is None:
        # Fallback si no hay info (no debería pasar con este modelo)
        return df

    df_ready = df.copy()
    
    # 2. Rellenar faltantes con 0
    missing_cols = [f for f in expected_features if f not in df_ready.columns]
    if missing_cols:
        # Optimización: asignar de una vez
        df_ready[missing_cols] = 0
            
    # 3. Seleccionar y ordenar
    df_ready = df_ready[expected_features]
    
    return df_ready

def detect_anomalies_pipeline(df, model, scaler, threshold_percentile=None):
    """
    Pipeline de detección usando Random Forest Classifier.
    """
    # 1. Alineación de Features
    df_ready = prepare_features_for_model(df, model, scaler)
    
    # 2. Escalado (si aplica)
    # Nota: Mantenemos la lógica de api_server: intentar escalar, si falla usar raw
    if scaler is not None:
        try:
            scaler_features = getattr(scaler, "feature_names_in_", None)
            if scaler_features is not None:
                # Alinear para scaler
                df_for_scaler = pd.DataFrame(0, index=df.index, columns=scaler_features)
                common_cols = df.columns.intersection(scaler_features)
                df_for_scaler[common_cols] = df[common_cols]
                
                # Escalar
                X_scaled = scaler.transform(df_for_scaler)
                
                # Si el modelo y scaler coinciden en features
                model_features = getattr(model, "feature_names_in_", None)
                if model_features is not None and np.array_equal(model_features, scaler_features):
                    df_ready = pd.DataFrame(X_scaled, columns=model_features)
        except Exception:
            pass # Continuar con df_ready alineado (raw o zero-padded)

    # 3. Predicciones
    predictions = model.predict(df_ready) # ['High', 'Low', 'Medium']
    
    try:
        probs = model.predict_proba(df_ready)
        confidence = probs.max(axis=1)
    except:
        confidence = np.ones(len(predictions))

    # 4. Lógica de Anomalía
    # Identificar anomalías (Clase != 'Low')
    # NUEVO: Forzar umbral de confianza mínimo.
    # Si el modelo dice "Medium" o "High" pero con confianza < 0.6, lo tratamos como "Low" (Normal)
    MIN_CONFIDENCE = 0.6
    
    is_base_anomaly = predictions != 'Low'
    is_high_confidence = confidence >= MIN_CONFIDENCE
    
    # Solo es anomalía si la predicción es mala Y la confianza es alta
    is_anomaly = is_base_anomaly & is_high_confidence
    
    # Ajustar etiquetas de predicción basado en la regla anterior
    # Si era anomalía pero con baja confianza, lo reescribimos a 'Low' (Normal)
    predictions = np.where(is_anomaly, predictions, 'Low')
    
    # 5. Crear DataFrame de resultados
    df_results = df.copy()
    df_results['prediction'] = predictions
    df_results['confidence'] = confidence
    df_results['is_anomaly'] = is_anomaly
    df_results['severity'] = predictions # Mapeo directo: High/Medium/Low
    
    # Compatibilidad con código anterior que esperaba 'anomaly_score'
    # Usaremos confianza de la predicción de anomalía como score, o mapeo simple
    # Si predice anomalía (High/Medium), score alto. Si normal (Low), score bajo.
    # Score = 1.0 (High), 0.5 (Medium), 0.0 (Low) ajustado por confianza
    score_map = {'High': 1.0, 'Medium': 0.5, 'Low': 0.0, 'Critical': 1.0}
    base_scores = np.array([score_map.get(p, 0.0) for p in predictions])
    df_results['anomaly_score'] = base_scores * confidence # Score ponderado por confianza

    # 6. Filtrar solo anomalías
    df_anomalies = df_results[df_results['is_anomaly']].copy()
    df_anomalies = df_anomalies.sort_values('confidence', ascending=False)
    
    # 7. Calcular estadísticas
    stats = {
        'total_logs': len(df),
        'total_anomalies': int(is_anomaly.sum()),
        'total_anomalies': int(is_anomaly.sum()),
        'anomaly_percentage': float((is_anomaly.sum() / len(df)) * 100),
        'threshold': 0.8, # Valor referencial aumentado por seguridad
        'max_score': float(df_results['anomaly_score'].max()),
        'mean_score': float(df_results['anomaly_score'].mean()),
        'severity_distribution': df_results['severity'].value_counts().to_dict()
    }
    
    return {
        'results': df_results,
        'anomalies': df_anomalies,
        'predictions': predictions,
        'anomaly_scores': df_results['anomaly_score'].values,
        'is_anomaly': is_anomaly,
        'severity': predictions,
        'threshold': 0.5,
        'stats': stats,
        'X_scaled': None # No relevante para visualización PCA por ahora
    }

def check_watchlist(df, ip_list):
    """
    Verifica si alguna IP de la lista aparece en los logs.
    Retorna una lista de alertas.
    """
    alerts = []
    if df is None or df.empty or 'source' not in df.columns:
        return alerts
        
    for ip in ip_list:
        # Contar ocurrencias
        count = df[df['source'] == ip].shape[0]
        if count > 0:
            alerts.append(f"⚠️ Alerta de Vigilancia: IP {ip} detectada {count} veces en esta ventana.")
            
    return alerts

def get_anomaly_insights(df_anomalies, df_normal, feature_names):
    """
    Genera insights comparando medias de features numéricas
    """
    insights = {}
    if len(df_anomalies) == 0:
        return {'message': 'No se detectaron anomalías'}
    
    # Comparar promedios solo de features numéricas originales
    # Excluir columnas generadas
    exclude = ['prediction', 'confidence', 'is_anomaly', 'severity', 'anomaly_score']
    numeric_cols = df_anomalies.select_dtypes(include=[np.number]).columns
    numeric_cols = [c for c in numeric_cols if c not in exclude]
    
    differences = {}
    for col in numeric_cols:
        if col in df_normal.columns:
            anomaly_mean = df_anomalies[col].mean()
            normal_mean = df_normal[col].mean()
            
            if normal_mean == 0:
                diff_pct = 100.0 if anomaly_mean > 0 else 0.0
            else:
                diff_pct = ((anomaly_mean - normal_mean) / normal_mean) * 100
            
            if abs(diff_pct) > 20:  # Diferencia > 20%
                differences[col] = {
                    'anomaly_mean': float(anomaly_mean),
                    'normal_mean': float(normal_mean),
                    'difference_pct': float(diff_pct)
                }
    
    # Ordenar por diferencia absoluta
    top_differences = sorted(
        differences.items(), 
        key=lambda x: abs(x[1]['difference_pct']), 
        reverse=True
    )[:5]
    
    insights['top_differentiating_features'] = dict(top_differences)
    return insights

def plot_correlation_matrix(df):
    """
    Genera un heatmap de correlación
    """
    if df is None or df.empty:
        return None
        
    # Calcular matriz de correlación
    corr = df.corr()
    
    # Crear heatmap
    fig = px.imshow(
        corr,
        text_auto=".2f",
        aspect="auto",
        title="Matriz de Correlación",
        color_continuous_scale="RdBu_r",
        origin="lower"
    )
    
    return fig

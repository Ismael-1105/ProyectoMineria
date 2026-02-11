
import sys
import types
from typing import Any, Dict, List, Optional
import pandas as pd
import numpy as np
import joblib
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import os

# Configurar encoding para Windows
try:
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
except AttributeError:
    pass

# --- 1. MOCKING STREAMLIT ---
# Esto es necesario para reutilizar los módulos existentes (data_preprocessing, analysis)
# sin tener que reescribirlos, ya que dependen de 'streamlit' para logs y cache.

class StreamlitMock:
    """Clase para simular Streamlit y capturar logs en consola"""
    
    def __init__(self):
        self.session_state = {}
        self.sidebar = self
    
    def write(self, *args, **kwargs):
        print(f"[INFO] {' '.join(map(str, args))}")
        
    def info(self, *args, **kwargs):
        print(f"[INFO] {' '.join(map(str, args))}")
        
    def success(self, *args, **kwargs):
        print(f"[SUCCESS] {' '.join(map(str, args))}")
        
    def error(self, *args, **kwargs):
        print(f"[ERROR] {' '.join(map(str, args))}")
        
    def warning(self, *args, **kwargs):
        print(f"[WARNING] {' '.join(map(str, args))}")
        
    def cache_data(self, func):
        return func
        
    def cache_resource(self, func):
        return func
        
    def expander(self, label, expanded=False):
        return self
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
        
    def columns(self, n):
        return [self] * n
        
    def metric(self, label, value, delta=None, delta_color="normal"):
        print(f"[METRIC] {label}: {value} (Delta: {delta})")
        
    def empty(self):
        return self

# Inyectar el mock en sys.modules
st_mock = StreamlitMock()
sys.modules["streamlit"] = st_mock

# --- 2. IMPORTAR MÓDULOS EXISTENTES ---
from modules.data_preprocessing import clean_logs, extract_features
from modules.llm_service import LLMService

# --- 3. CONFIGURACIÓN DE FASTAPI ---
app = FastAPI(
    title="IDS Anomaly Detection API",
    description="API para detección de intrusos usando Random Forest",
    version="1.0.0"
)

# Cargar modelos globalmente
MODELS = {
    "rf": None,
    "scaler": None
}

@app.on_event("startup")
def load_models():
    """Cargar modelos al iniciar"""
    try:
        print("Cargando modelos...")
        # Cargar modelo Random Forest
        try:
            MODELS["rf"] = joblib.load('ids_random_forest_model.joblib')
        except FileNotFoundError:
             print("❌ ERROR: No se encontró 'ids_random_forest_model.joblib'")
        
        try:
            MODELS["scaler"] = joblib.load('scaler.joblib')
        except FileNotFoundError:
             print("⚠️ ADVERTENCIA: No se encontró 'scaler.joblib'")

        if MODELS["rf"]:
            print(f"✅ Random Forest cargado. Clases: {MODELS['rf'].classes_}")
            
    except Exception as e:
        print(f"❌ Error fatal cargando modelos: {e}")

# --- 4. DEFINICIÓN DE DATOS ---
class LogInput(BaseModel):
    logs: List[Dict[str, Any]]
    analyze: bool = False
    
    class Config:
        schema_extra = {
            "example": {
                "logs": [
                    {
                        "timestamp": "2023-10-27 10:00:00",
                        "src_ip": "192.168.1.10",
                        "dst_ip": "10.0.0.5",
                        "dst_port": 80,
                        "protocol": "TCP",
                        "bytes_sent": 500,
                        "bytes_received": 1200,
                        "duration": 0.5
                    }
                ]
            }
        }

# --- 5. ENDPOINTS ---

@app.get("/health")
def health_check():
    """Verificar estado del servicio"""
    status = "active"
    if MODELS["rf"] is None:
        status = "degraded (random forest model missing)"
    return {
        "status": status,
        "model_loaded": MODELS["rf"] is not None
    }

@app.post("/predict")
def predict_anomalies(input_data: LogInput):
    """
    Analizar logs enviados en formato JSON
    """
    model = MODELS["rf"]
    scaler = MODELS["scaler"]

    if model is None:
        raise HTTPException(status_code=503, detail="Modelo Random Forest no cargado")

    try:
        # Convertir lista de dicts a DataFrame
        df_raw = pd.DataFrame(input_data.logs)
        
        if df_raw.empty:
            raise HTTPException(status_code=400, detail="Lista de logs vacía")

        # --- PIPELINE ---
        
        # 1. Limpieza
        df_clean = clean_logs(df_raw)
        
        # 2. Extracción de Features
        df_features = extract_features(df_clean)
        
        # 3. Alineación de columnas con el modelo (SOLUCIÓN FEATURE MISMATCH)
        expected_features = getattr(model, "feature_names_in_", None)
        
        # Si el modelo no tiene nombres de features, intentar usar los del scaler
        if expected_features is None and scaler is not None:
             expected_features = getattr(scaler, "feature_names_in_", None)
             
        df_ready = df_features.copy()
        
        if expected_features is not None:
            # Rellenar faltantes con 0 (Estrategia "Zero-Padding")
            for feat in expected_features:
                if feat not in df_ready.columns:
                    df_ready[feat] = 0
            
            # Seleccionar y ordenar
            df_ready = df_ready[expected_features]
        
        # 4. Escalado (si aplica)
        if scaler is not None:
            try:
                # Verificar si scaler espera estas features
                scaler_features = getattr(scaler, "feature_names_in_", None)
                if scaler_features is not None:
                    # Alinear para scaler
                    df_for_scaler = df_features.copy()
                    for feat in scaler_features:
                        if feat not in df_for_scaler.columns:
                            df_for_scaler[feat] = 0
                    df_for_scaler = df_for_scaler[scaler_features]
                    
                    # Escalar
                    X_scaled = scaler.transform(df_for_scaler)
                    
                    # Convertir a DF si es necesario para el modelo
                    if expected_features is not None and np.array_equal(expected_features, scaler_features):
                        df_ready = pd.DataFrame(X_scaled, columns=expected_features)
                    else:
                        pass # Usar lo que se preparó arriba
            except Exception as e:
                print(f"⚠️ Error al intentar escalar: {e}. Usando features sin escalar.")

        # 5. Predicción
        predictions = model.predict(df_ready)
        
        # Intentar obtener probabilidades
        try:
            probs = model.predict_proba(df_ready)
            confidence = probs.max(axis=1)
        except:
            confidence = [1.0] * len(predictions)
        
        # --- PREPARACIÓN DE RESPUESTA ---
        response_logs = []
        anomalies_found = []
        
        for idx, (pred_class, conf) in enumerate(zip(predictions, confidence)):
            is_anomaly = pred_class in ["High", "Medium", "Critical"] 
            
            log_result = {
                "id": idx,
                "prediction": pred_class,
                "is_anomaly": bool(is_anomaly),
                "confidence": float(conf),
                "severity": pred_class,
                "original_data": input_data.logs[idx] # Incluir datos originales para análisis
            }
            response_logs.append(log_result)
            if is_anomaly:
                anomalies_found.append(log_result)

        # --- 6. ANÁLISIS LLM (DEEPSEEK) ---
        llm_analysis = None
        if input_data.analyze:
            try:
                # Construir mensaje para el LLM
                logs_summary = []
                for res in response_logs:
                    logs_summary.append({
                        "timestamp": res["original_data"].get("timestamp", "N/A"),
                        "src_ip": res["original_data"].get("src_ip", "N/A"),
                        "protocol": res["original_data"].get("protocol", "N/A"),
                        "prediction_local": res["prediction"],
                        "confidence": f"{res['confidence']:.2f}"
                    })

                system_prompt = LLMService.generate_system_prompt(
                    model_context=f"El modelo local Random Forest ha detectado {len(anomalies_found)} posibles anomalías."
                )
                
                user_msg = (
                    f"Analiza los siguientes perfiles de tráfico de red.\n"
                    f"El modelo local ya ha procesado estos datos. Confirma o refuta sus hallazgos.\n\n"
                    f"Datos: {json.dumps(logs_summary, indent=2)}"
                )

                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_msg}
                ]
                
                print("⏳ Enviando datos a DeepSeek...")
                llm_response = LLMService.chat(messages)
                
                if "choices" in llm_response and llm_response["choices"]:
                    content = llm_response["choices"][0]["message"]["content"]
                    parsed_analysis = LLMService.parse_response(content)
                    
                    # Si falla el parseo estructurado, devolver texto crudo en un wrapper
                    if not parsed_analysis:
                        llm_analysis = {"text_report": content}
                    else:
                        llm_analysis = {"structured_report": parsed_analysis}
                else:
                    llm_analysis = {"error": "Respuesta vacía de DeepSeek"}
                    
            except Exception as e:
                print(f"❌ Error en análisis LLM: {e}")
                llm_analysis = {"error": f"Fallo en análisis LLM: {str(e)}"}

        return {
            "processed_count": len(df_raw),
            "anomalies_detected": len(anomalies_found),
            "results": response_logs,
            "llm_analysis": llm_analysis
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error procesando logs: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

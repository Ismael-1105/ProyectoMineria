"""
Módulo de servicio para interacción con Graylog
Encapsula la lógica de conexión, consulta y normalización de logs.
"""
import os
import pandas as pd
import requests
import streamlit as st
from typing import Optional, Dict, Any, List
from requests.auth import HTTPBasicAuth

# Configuración por defecto
DEFAULT_GRAYLOG_HOST = "http://217.216.67.99"
DEFAULT_GRAYLOG_PORT = 9000
DEFAULT_GRAYLOG_USER = "admin"
DEFAULT_GRAYLOG_PASSWORD = "admin"

class GraylogService:
    """
    Servicio para interactuar con la API REST de Graylog.
    """

    @staticmethod
    def _get_config() -> Dict[str, str]:
        """Obtiene la configuración desde variables de entorno o defaults."""
        return {
            "host": os.getenv("GRAYLOG_HOST", DEFAULT_GRAYLOG_HOST),
            "port": os.getenv("GRAYLOG_PORT", str(DEFAULT_GRAYLOG_PORT)),
            "user": os.getenv("GRAYLOG_USER", DEFAULT_GRAYLOG_USER),
            "password": os.getenv("GRAYLOG_PASSWORD", DEFAULT_GRAYLOG_PASSWORD),
        }

    @staticmethod
    @st.cache_data(ttl=5, show_spinner=False)
    def fetch_logs(query: str = "*", range_seconds: int = 300, limit: int = 100) -> pd.DataFrame:
        """
        Consulta logs a Graylog y devuelve un DataFrame.
        
        Args:
            query (str): Consulta en formato Lucene (ej: "source:backend AND level:3").
            range_seconds (int): Ventana de tiempo en segundos hacia atrás (Relative).
            limit (int): Número máximo de logs a traer.

        Returns:
            pd.DataFrame: DataFrame con los logs normalizados o vacío si hay error.
        """
        config = GraylogService._get_config()
        base_url = f"{config['host']}:{config['port']}"
        endpoint = f"{base_url}/api/search/universal/relative"
        
        params = {
            "query": query,
            "range": range_seconds,
            "limit": limit,
            "sort": "timestamp:desc" 
        }

        headers = {
            "X-Requested-By": "Streamlit-App",
            "Accept": "application/json"
        }

        try:
            response = requests.get(
                endpoint,
                params=params,
                headers=headers,
                auth=HTTPBasicAuth(config['user'], config['password']),
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                return GraylogService._normalize_logs(data)
            elif response.status_code == 401:
                st.error("🔒 Error de autenticación con Graylog. Verifique credenciales.")
                return pd.DataFrame()
            else:
                st.error(f"❌ Error Graylog ({response.status_code}): {response.text}")
                return pd.DataFrame()

        except requests.exceptions.ConnectionError:
            st.error(f"❌ No se pudo conectar a Graylog en {base_url}. Verifique que el servicio esté activo.")
            return pd.DataFrame()
        except Exception as e:
            st.error(f"❌ Error inesperado al consultar Graylog: {str(e)}")
            return pd.DataFrame()

    @staticmethod
    def _normalize_logs(data: Dict[str, Any]) -> pd.DataFrame:
        """Convierte la respuesta JSON de Graylog en un DataFrame limpio."""
        if not data or "messages" not in data:
            return pd.DataFrame()

        # Extraer solo el contenido del mensaje
        # La estructura de Graylog suele ser: {'messages': [{'message': {...}}, ...]}
        clean_messages = []
        for item in data.get("messages", []):
            msg_content = item.get("message", {})
            clean_messages.append(msg_content)

        if not clean_messages:
            return pd.DataFrame()

        df = pd.DataFrame(clean_messages)

        # Selección y renombrado de columnas clave si existen
        desired_cols = ["timestamp", "source", "level", "message"]
        existing_cols = [c for c in desired_cols if c in df.columns]
        
        # Mantener otras columnas que puedan ser útiles pero priorizar las standard
        df_final = df[existing_cols].copy()
        
        # Agregar otras columnas que no sean las standard para contexto
        other_cols = [c for c in df.columns if c not in desired_cols and not c.startswith("gl_")]
        if other_cols:
            df_final = pd.concat([df_final, df[other_cols]], axis=1)

        # Convertir timestamp a datetime si existe
        if "timestamp" in df_final.columns:
            df_final["timestamp"] = pd.to_datetime(df_final["timestamp"])

        # --- FILTRADO DE SEGURIDAD (Post-procesamiento) ---
        # Paso 2: Excluir eventos de bajo riesgo (systemd / sysstat / CRON / Ruido JSON)
        if "message" in df_final.columns:
            # Identificar filas a excluir con patrones más robustos
            
            # 1. sysstat / debian-sa1
            mask_sysstat = df_final["message"].astype(str).str.contains(r"sysstat|debian-sa1", case=False, regex=True, na=False)
            
            # 2. CRON sessions (pam_unix)
            mask_cron = df_final["message"].astype(str).str.contains(r"pam_unix\(cron:session\)", case=False, regex=True, na=False)
            
            # 3. Ruido de Logs JSON Fragmentados
            # A) Eliminar solo líneas puramente estructurales ({, }, ], }, etc.)
            mask_structure = df_final["message"].astype(str).str.match(r'^\s*[\{\}\[\]\,]+\s*$', na=False)
            
            # B) Parsear líneas "key": "value" para que sean legibles (key: value)
            # Estrategia robusta en 2 pasos para no romper strings con comas internas
            # 1. Limpiar inicio: "key": "val... -> key: val...
            df_final["message"] = df_final["message"].astype(str).str.replace(
                r'^\s*"([\w\.]+)"\s*:\s*"?', 
                r'\1: ', 
                regex=True
            )
            # 2. Limpiar fin: ...val", -> ...val
            df_final["message"] = df_final["message"].str.replace(
                r'"?,?\s*$', 
                '', 
                regex=True
            )

            # Combinar máscaras
            mask_exclude = mask_sysstat | mask_cron | mask_structure
            
            if mask_exclude.any():
                # Filtrar
                df_final = df_final[~mask_exclude].copy()
                
        return df_final

"""
Módulo de servicio para interacción con LLMs (DeepSeek)
Centraliza la lógica de API, gestión de prompts y parsing de respuestas.
"""
import os
import json
import re
import requests
from typing import Any, Dict, List, Optional, Tuple
from dotenv import load_dotenv

load_dotenv()

DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_ENDPOINT = "/chat/completions"
DEFAULT_MODEL = "deepseek-chat"

class LLMService:
    @staticmethod
    def _get_env(name: str, default: str | None = None) -> str:
        value = os.getenv(name)
        if value:
            return value
        if default is not None:
            return default
        raise RuntimeError(f"Missing required environment variable: {name}")

    @staticmethod
    def check_api_key() -> Tuple[bool, str]:
        try:
            api_key = os.getenv("DEEPSEEK_API_KEY")
            if not api_key:
                return False, "DEEPSEEK_API_KEY no está configurada en el archivo .env"
            if len(api_key) < 10:
                return False, "DEEPSEEK_API_KEY parece inválida (muy corta)"
            return True, "API key configurada correctamente"
        except Exception as e:
            return False, f"Error al verificar API key: {str(e)}"

    @staticmethod
    def chat(messages: List[Dict[str, str]], temperature: float = 0.2, max_tokens: int = 4096, **kwargs: Any) -> Dict[str, Any]:
        api_key = LLMService._get_env("DEEPSEEK_API_KEY")
        base_url = LLMService._get_env("DEEPSEEK_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
        endpoint = LLMService._get_env("DEEPSEEK_ENDPOINT", DEFAULT_ENDPOINT)
        model = LLMService._get_env("DEEPSEEK_MODEL", DEFAULT_MODEL)

        url = f"{base_url}{endpoint}"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        payload.update(kwargs)

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            raise RuntimeError("La solicitud a DeepSeek excedió el tiempo de espera (120s)")
        except requests.exceptions.ConnectionError:
            raise RuntimeError("Error de conexión con DeepSeek API. Verifica tu conexión a internet")
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 401:
                raise RuntimeError("API key inválida o expirada")
            elif e.response.status_code == 429:
                raise RuntimeError("Límite de rate excedido. Intenta de nuevo más tarde")
            else:
                raise RuntimeError(f"Error HTTP {e.response.status_code}: {e.response.text}")

    @staticmethod
    def parse_response(text: str) -> List[Dict[str, Any]]:
        """Intenta parsear JSON o Tabla Markdown de la respuesta"""
        # Intentar JSON primero
        try:
            data = json.loads(text)
            if isinstance(data, dict) and "data" in data:
                data = data["data"]
            if isinstance(data, list):
                return [d for d in data if isinstance(d, dict)]
        except json.JSONDecodeError:
            # Buscar bloque JSON
            json_match = re.search(r'```json\s*(\[.*?\])\s*```', text, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group(1))
                    if isinstance(data, list):
                        return [d for d in data if isinstance(d, dict)]
                except json.JSONDecodeError:
                    pass
        
        # Si falla JSON, intentar Markdown Table
        return LLMService._parse_markdown_table(text)

    @staticmethod
    def _parse_markdown_table(text: str) -> List[Dict[str, str]]:
        rows = []
        lines = [ln.strip() for ln in text.splitlines() if "|" in ln]
        
        if len(lines) < 2:
            return rows
        
        header = lines[0].strip("|").split("|")
        header = [h.strip().lower() for h in header]
        
        data_lines = [
            ln for ln in lines[1:]
            if not set(ln.replace("|", "").replace("-", "").strip()) == set()
        ]
        
        for ln in data_lines:
            cols = [c.strip() for c in ln.strip("|").split("|")]
            if len(cols) != len(header):
                continue
            row = {header[i]: cols[i] for i in range(len(header))}
            rows.append(row)
        
        return rows

    @staticmethod
    def generate_system_prompt(model_context: str = "") -> str:
        return (
            "Eres un analista de seguridad de redes experto especializado en detección de intrusiones (IDS). "
            "Tu tarea es analizar logs de tráfico de red, clasificarlos como NORMAL o ANOMALIA, "
            "e identificar el tipo específico de ataque si es una anomalía.\n\n"
            "**Contexto del Sistema:**\n"
            "- Estás trabajando con un sistema IDS basado en Random Forest (Supervisado)\n"
            "- Los logs han sido procesados y clasificados en categorías de riesgo (Low, Medium, High)\n"
            "- El modelo ha sido entrenado con un dataset etiquetado de ataques conocidos\n"
            f"{model_context}\n"
            "**Criterios de Clasificación:**\n"
            "**Criterios de Clasificación:**\n"
            "- NORMAL: Tráfico típico, patrones esperados, comportamiento dentro de rangos normales\n"
            "- ANOMALIA: Tráfico sospechoso, patrones inusuales, posibles ataques o intrusiones\n\n"
            "**Tipos de Ataques a Identificar:**\n"
            "1. **DoS/DDoS**: Denegación de servicio, volumen anormal de tráfico desde una o múltiples fuentes\n"
            "2. **Port Scanning**: Escaneo de puertos, intentos de conexión a múltiples puertos\n"
            "3. **Brute Force**: Intentos repetidos de autenticación, múltiples conexiones fallidas\n"
            "4. **Infiltration**: Intentos de infiltración, patrones de reconocimiento de red\n"
            "5. **Botnet**: Tráfico de red de bots, comunicación con C&C servers\n"
            "6. **Web Attack**: SQL injection, XSS, ataques a aplicaciones web\n"
            "7. **Exfiltration**: Transferencia inusual de datos, posible robo de información\n"
            "8. **Malware**: Comportamiento asociado a malware, comunicaciones sospechosas\n"
            "9. **Man-in-the-Middle**: Interceptación de comunicaciones\n"
            "10. **Other**: Otros tipos de comportamiento anómalo no clasificado\n\n"
            "**Indicadores Clave:**\n"
            "- Volúmenes de tráfico inusuales (muy alto o muy bajo)\n"
            "- Patrones de conexión sospechosos o repetitivos\n"
            "- Protocolos o puertos no estándar\n"
            "- Discrepancia entre la predicción del modelo y las reglas de negocio\n"
            "- Múltiples intentos de conexión fallidos\n"
            "- Transferencias de datos inusuales\n\n"
            "**Formato de Respuesta:**\n"
            "Para cada log, proporciona:\n"
            "1. Clasificación (NORMAL o ANOMALIA)\n"
            "2. Tipo de ataque (si es anomalía) o 'N/A' (si es normal)\n"
            "3. Motivo técnico específico y conciso\n\n"
            "**IMPORTANTE:**\n"
            "- NO omitas ninguna fila por ninguna razón.\n"
            "- NO resumas ni agrupes resultados.\n"
            "- Si se te envían 50 filas, tu tabla debe tener 50 filas."
        )

    @staticmethod
    def generate_narrative_report(stats: Dict[str, Any], top_anomalies: List[Dict[str, Any]]) -> str:
        """
        Genera un informe narrativo sobre el estado de seguridad basado en las estadísticas y anomalías detectadas.
        """
        system_prompt = (
            "Eres un CISO (Chief Information Security Officer) experto redactando informes de incidentes. "
            "Tu objetivo es analizar los datos proporcionados por el sistema de detección de intrusiones (Random Forest) "
            "y generar un **Informe de Situación** ejecutivo y técnico.\n\n"
            "El informe debe ser claro, directo y enfocado en la acción. Estructura tu respuesta en Markdown."
        )

        user_content = (
            f"**Estadísticas del Periodo:**\n"
            f"- Total Logs Analizados: {stats.get('total_logs', 0)}\n"
            f"- Total Anomalías Detectadas: {stats.get('total_anomalies', 0)}\n"
            f"- Porcentaje de Anomalía: {stats.get('anomaly_percentage', 0):.2f}%\n\n"
            f"**Distribución de Severidad:**\n{json.dumps(stats.get('severity_distribution', {}), indent=2)}\n\n"
            f"**Top 5 Anomalías Más Críticas (Muestra):**\n{json.dumps(top_anomalies[:5], indent=2)}\n\n"
            "**Instrucciones:**\n"
            "1. **Resumen Ejecutivo**: Evaluación general del nivel de riesgo (Bajo/Medio/Crítico).\n"
            "2. **Análisis de Amenazas**: Basado en las anomalías, ¿qué tipo de actividad sospechosa se observa? (ej. Fuerza bruta, escaneo, etc).\n"
            "3. **Recomendaciones**: 3 pasos concretos que el operador debería tomar ahora mismo.\n"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]

        try:
            response = LLMService.chat(messages, temperature=0.5, max_tokens=1000)
            return response['choices'][0]['message']['content']
        except Exception as e:
            return f"❌ Error al generar el informe con IA: {str(e)}"

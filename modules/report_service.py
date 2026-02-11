"""
Módulo de servicio para generación de reportes
Se encarga de estructurar y guardar los resultados del análisis.
"""
import os
import json
import pandas as pd
from datetime import datetime

REPORT_DIR = "reports"

class ReportService:
    """
    Servicio para la gestión de reportes automáticos.
    """

    @staticmethod
    def _ensure_report_dir():
        """Asegura que el directorio de reportes exista."""
        if not os.path.exists(REPORT_DIR):
            os.makedirs(REPORT_DIR)

    @staticmethod
    def generate_report(analysis_results: dict, source_summary: dict) -> str:
        """
        Genera un reporte y lo guarda en disco.

        Args:
            analysis_results (dict): Resultados del pipeline de detección.
            source_summary (dict): Resumen de fuentes (para métricas extra).

        Returns:
            str: Ruta del archivo generado.
        """
        ReportService._ensure_report_dir()
        
        timestamp = datetime.now()
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
        filename = f"report_{timestamp_str}.json"
        filepath = os.path.join(REPORT_DIR, filename)

        # Extraer estadísticas clave
        stats = analysis_results.get('stats', {})
        anomalies = analysis_results.get('anomalies', pd.DataFrame())
        
        # Serializar anomalías (top 50 para no hacer el reporte gigante)
        top_anomalies = []
        if not anomalies.empty:
            # Convertir a dict y manejar timestamps
            anomalies_export = anomalies.head(50).copy()
            if 'timestamp' in anomalies_export.columns:
                anomalies_export['timestamp'] = anomalies_export['timestamp'].astype(str)
            top_anomalies = anomalies_export.to_dict(orient='records')

        report_data = {
            "meta": {
                "generated_at": timestamp.isoformat(),
                "report_id": timestamp_str
            },
            "summary": {
                "total_logs_processed": stats.get('total_logs', 0),
                "total_anomalies_detected": stats.get('total_anomalies', 0),
                "anomaly_percentage": stats.get('anomaly_percentage', 0.0),
                "severity_distribution": stats.get('severity_distribution', {})
            },
            "sources": source_summary,
            "top_anomalies": top_anomalies,
            "conclusion": ReportService._generate_conclusion(stats)
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=4, ensure_ascii=False)
            
        return filepath

    @staticmethod
    def _generate_conclusion(stats: dict) -> str:
        """Genera un texto de conclusión basado en reglas simples."""
        pct = stats.get('anomaly_percentage', 0.0)
        total = stats.get('total_logs', 0)
        
        if total == 0:
            return "No se procesaron logs. Sin datos para concluir."
            
        if pct == 0:
            return "El sistema se encuentra estable. No se detectaron anomalías en este periodo."
        elif pct < 5:
            return f"Se detectó actividad anómala leve ({pct:.1f}%). Se recomienda revisar las anomalías puntuales."
        elif pct < 20:
            return f"Actividad sospechosa moderada ({pct:.1f}%). Investigar fuentes de severidad Alta."
        else:
            return f"ALERTA IMPORTANTE: Nivel crítico de anomalías ({pct:.1f}%). Posible ataque en curso o fallo sistémico."

    @staticmethod
    def list_reports() -> list:
        """Lista los reportes existentes ordenados por fecha."""
        ReportService._ensure_report_dir()
        files = [f for f in os.listdir(REPORT_DIR) if f.startswith("report_") and f.endswith(".json")]
        files.sort(reverse=True)
        return files

    @staticmethod
    def load_report(filename: str) -> dict:
        """Carga un reporte específico."""
        filepath = os.path.join(REPORT_DIR, filename)
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

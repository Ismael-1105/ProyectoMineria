"""
Página: Conclusiones
Resumen y recomendaciones del análisis
"""
import streamlit as st


def show():
    """Renderiza la página de conclusiones"""
    st.header("Conclusiones del Análisis")
    
    st.markdown("""
    ### Resumen Ejecutivo
    
    1. **Eficacia de Random Forest**: El modelo supervisado ha demostrado una alta capacidad para clasificar el tráfico de red en categorías de riesgo (Low, Medium, High) basándose en patrones aprendidos de millones de ataques conocidos.
    
    2. **Detección de Anomalías**: A diferencia del clustering, este sistema identifica amenazas específicas con un nivel de confianza asociado. Las predicciones de severidad "High" o "Medium" indican una alta probabilidad de intrusión o comportamiento malicioso.
    
    3. **Aplicación Práctica**: Este sistema actual como un IDS (Intrusion Detection System) activo, capaz de etiquetar tráfico en tiempo real y proporcionar alertas priorizadas para los analistas de seguridad.
    
    ### Recomendaciones Futuras
    * Entrenar modelos específicos para nuevos tipos de ataques (Zero-Day exploits) utilizando técnicas de aprendizaje no supervisado complementarias.
    * Implementar re-entrenamiento automático periódico con los nuevos logs validados por analistas.
    
    ### Tecnologías Utilizadas
    - **Streamlit**: Framework para crear aplicaciones web interactivas
    - **Random Forest**: Algoritmo de clasificación supervisado (Ensemble Learning)
    - **Plotly**: Visualización interactiva de datos
    - **Scikit-learn**: Herramientas de machine learning
    - **DeepSeek API**: Análisis forense de logs con IA Generativa
    """)
    
    if st.session_state.df is None:
        st.info("Carga datos y explora las otras pestañas para ver resultados concretos aquí.")

"""
Página: Carga de Datos y Detección Automática de Anomalías
Permite cargar archivos CSV, preprocesar y detectar anomalías automáticamente
"""
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from modules.data_handler import load_data
from modules.data_preprocessing import (
    clean_logs, 
    extract_features, 
    validate_log_format,
    get_preprocessing_summary
)
from modules.analysis import detect_anomalies_pipeline


def show():
    """Renderiza la página de carga de datos con detección automática"""
    st.header("Carga de Logs y Detección de Anomalías")
    st.info("Sube un archivo CSV con logs. El sistema automáticamente limpiará los datos y detectará anomalías.")
    
    # Verificar que los modelos estén cargados
    if st.session_state.model is None or st.session_state.scaler is None:
        st.error("Modelos no encontrados. Asegúrate de que 'ids_random_forest_model.joblib' y 'scaler.joblib' existan.")
        return
    
    # Mostrar estado actual
    if st.session_state.get('anomaly_results') is not None:
        results = st.session_state.anomaly_results
        stats = results['stats']
        
        st.success(f"Dataset cargado: **{st.session_state.df_name}**")
        
        # Métricas principales
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Logs", f"{stats['total_logs']:,}")
        col2.metric("Anomalías", f"{stats['total_anomalies']:,}", 
                   delta=f"{stats['anomaly_percentage']:.1f}%", delta_color="inverse")
        col3.metric("Score Máx", f"{stats['max_score']:.4f}")
        col4.metric("Umbral", f"{stats['threshold']:.4f}")
        
        # Gráfico de distribución de severidad
        if stats['total_anomalies'] > 0:
            st.subheader("Distribución de Severidad")
            severity_dist = stats['severity_distribution']
            
            fig = go.Figure(data=[
                go.Bar(
                    x=list(severity_dist.keys()),
                    y=list(severity_dist.values()),
                    marker_color=['green', 'yellow', 'orange', 'red'][:len(severity_dist)]
                )
            ])
            fig.update_layout(
                title="Logs por Nivel de Severidad",
                xaxis_title="Severidad",
                yaxis_title="Cantidad",
                template="plotly_dark"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Top 10 anomalías
            st.subheader("Top 10 Anomalías Detectadas")
            top_anomalies = results['anomalies'].head(10)
            
            # Mostrar solo columnas relevantes
            display_cols = ['anomaly_score', 'severity', 'cluster']
            available_cols = [col for col in display_cols if col in top_anomalies.columns]
            
            st.dataframe(
                top_anomalies[available_cols].style.background_gradient(
                    subset=['anomaly_score'], 
                    cmap='Reds'
                ),
                use_container_width=True
            )
            
            # Botón para ir a análisis detallado
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                if st.button("Ver Análisis Detallado", type="primary"):
                    st.session_state.current_page = "anomalias"
                    st.rerun()
            with col_btn2:
                if st.button("Ver Clustering"):
                    st.session_state.current_page = "clustering"
                    st.rerun()
        else:
            st.success("No se detectaron anomalías. Todos los logs parecen normales.")
        
        # Mostrar resultados de API si están disponibles
        if st.session_state.get('api_predictions') is not None:
            st.divider()
            st.subheader("Predicciones de DeepSeek API")
            
            api_df = st.session_state.api_predictions
            total_api = len(api_df)
            anomalias_api = (api_df["prediccion_api"].str.upper() == "ANOMALIA").sum()
            normales_api = (api_df["prediccion_api"].str.upper() == "NORMAL").sum()
            
            col_api1, col_api2, col_api3 = st.columns(3)
            col_api1.metric("Logs Analizados", total_api)
            col_api2.metric("Anomalías API", anomalias_api, 
                          delta=f"{anomalias_api/total_api*100:.1f}%" if total_api > 0 else "0%")
            col_api3.metric("Normales API", normales_api,
                          delta=f"{normales_api/total_api*100:.1f}%" if total_api > 0 else "0%")
            
            # Botón para ver predicciones detalladas
            if st.button("Ver Predicciones API Detalladas", type="secondary"):
                st.session_state.current_page = "api"
                st.rerun()

        
        # Botón para recargar
        st.divider()
        if st.button("Cargar Nuevo Archivo"):
            st.session_state.df = None
            st.session_state.df_name = None
            st.session_state.df_raw = None
            st.session_state.anomaly_results = None
            st.session_state.api_predictions = None  # Limpiar predicciones API
            st.rerun()
        
        return  # IMPORTANTE: Salir aquí para no mostrar el uploader
    
    # Uploader de archivo
    uploaded_file = st.file_uploader(
        "Subir archivo CSV con logs", 
        type=["csv"], 
        key="csv_uploader",
        help="El archivo será procesado automáticamente para detectar anomalías"
    )
    
    # Procesar archivo subido
    if uploaded_file is not None:
        with st.spinner("⏳ Procesando logs..."):
            try:
                # 1. Cargar datos crudos
                st.write("**Paso 1/5:** Cargando archivo...")
                df_raw = load_data(uploaded_file)
                
                if df_raw is None:
                    st.error("Error al cargar el archivo")
                    return
                
                st.success(f"Cargados {len(df_raw)} registros con {len(df_raw.columns)} columnas")
                
                # 2. Validar formato
                st.write("**Paso 2/5:** Validando formato...")
                is_valid, errors = validate_log_format(df_raw)
                
                if not is_valid:
                    st.error("Errores de validación:")
                    for error in errors:
                        st.write(f"- {error}")
                    return
                
                st.success("Formato válido")
                
                # 3. Limpiar datos
                st.write("**Paso 3/5:** Limpiando datos...")
                df_clean = clean_logs(df_raw)
                st.success(f"Datos limpios: {len(df_clean)} registros")
                
                # 4. Extraer features
                st.write("**Paso 4/5:** Extrayendo características...")
                df_features = extract_features(df_clean)
                st.success(f"{len(df_features.columns)} features extraídas")
                
                # Mostrar resumen de preprocesamiento
                with st.expander("Resumen de Preprocesamiento"):
                    summary = get_preprocessing_summary(df_raw, df_clean, df_features)
                    col_s1, col_s2, col_s3 = st.columns(3)
                    col_s1.metric("Filas Originales", summary['original_rows'])
                    col_s1.metric("Filas Finales", summary['final_rows'])
                    col_s2.metric("Columnas Originales", summary['original_cols'])
                    col_s2.metric("Features Finales", summary['final_features'])
                    col_s3.metric("Filas Eliminadas", summary['rows_removed'])
                    col_s3.metric("Features Creadas", summary['features_created'])
                
                # 5. Detectar anomalías
                st.write("**Paso 5/5:** Detectando anomalías...")
                
                # Control de umbral
                threshold_pct = st.slider(
                    "Umbral de detección (percentil)", 
                    min_value=80, 
                    max_value=99, 
                    value=95,
                    help="Percentil para considerar un log como anómalo. Mayor = más estricto"
                )
                
                # Opción de análisis automático con API
                st.divider()
                auto_api_analysis = st.checkbox(
                    "Enviar automáticamente a DeepSeek API después de cargar",
                    value=False,
                    help="Analiza los datos con DeepSeek API inmediatamente después de la detección local"
                )
                
                api_sample_size = 50
                if auto_api_analysis:
                    # Verificar que la API esté configurada
                    from modules.llm_service import LLMService
                    is_configured, _ = LLMService.check_api_key()
                    
                    if not is_configured:
                        st.warning("DeepSeek API no está configurada. El análisis automático será omitido.")
                        auto_api_analysis = False
                    else:
                        api_sample_size = st.slider(
                            "Número de filas para análisis API",
                            min_value=10,
                            max_value=min(100, len(df_features)),
                            value=min(50, len(df_features)),
                            help="Muestra de logs a enviar a DeepSeek (menor = más rápido)"
                        )
                
                results = detect_anomalies_pipeline(
                    df_features,
                    st.session_state.model,
                    st.session_state.scaler,
                    threshold_percentile=threshold_pct
                )
                
                # Guardar en session_state (usamos el DF con resultados para que estén disponibles en EDA)
                st.session_state.df = results['results']
                st.session_state.df_raw = df_raw
                st.session_state.df_name = uploaded_file.name
                st.session_state.anomaly_results = results
                
                st.success("Análisis local completado!")
                
                # Análisis automático con API si está habilitado
                if auto_api_analysis:
                    st.write("---")
                    st.write("**Paso 6/6:** Analizando con DeepSeek API...")
                    
                    try:
                        from modules.llm_service import LLMService
                        
                        # Prepare data for batch processing
                        sample_df = df_features.head(api_sample_size)
                        
                        BATCH_SIZE = 50
                        total_rows = len(sample_df)
                        num_batches = (total_rows + BATCH_SIZE - 1) // BATCH_SIZE
                        
                        all_parsed_results = []
                        progress_bar = st.progress(0)
                        status_text = st.empty()
                        
                        # Construir contexto del modelo (común para todos los lotes)
                        model_context = ""
                        # Construir contexto del modelo (común para todos los lotes)
                        model_context = ""
                        if st.session_state.get('model') is not None:
                            model = st.session_state.model
                            model_context += f"\n\n**Contexto del Modelo de Detección:**\n"
                            model_context += f"- Modelo: Random Forest Classifier\n"
                            model_context += f"- Clases detectables: {model.classes_}\n"
                            model_context += f"- Tasa de anomalías en dataset: {results['stats']['anomaly_percentage']:.1f}%\n"
                            
                            if 'prediction' in sample_df.columns:
                                pred_dist = sample_df['prediction'].value_counts().to_dict()
                                model_context += f"- Distribución de predicciones en muestra: {pred_dist}\n"
                        
                        # Prompt del sistema
                        system_prompt = LLMService.generate_system_prompt(model_context)
                        
                        for ids in range(num_batches):
                            start_idx = ids * BATCH_SIZE
                            end_idx = min((ids + 1) * BATCH_SIZE, total_rows)
                            
                            batch_df = sample_df.iloc[start_idx:end_idx]
                            current_batch_num = ids + 1
                            
                            status_text.text(f"Procesando lote {current_batch_num}/{num_batches} (Filas {start_idx+1}-{end_idx})...")
                            
                            # Preparar datos del lote
                            content = batch_df.to_csv(index=False)
                            
                            # Construir descripción de columnas
                            column_descriptions = []
                            if 'prediction' in batch_df.columns:
                                column_descriptions.append("- 'prediction': Clase predicha por Random Forest (High/Medium/Low)")
                            if 'confidence' in batch_df.columns:
                                column_descriptions.append("- 'confidence': Confianza de la predicción (0-1)")
                            
                            column_info = "\n".join(column_descriptions) if column_descriptions else ""
                            
                            batch_user_message = (
                                f"Analiza este lote de logs ({start_idx+1} a {end_idx}) del total.\n\n"
                                "**Instrucciones:**\n"
                                "1. Revisa cada fila cuidadosamente\n"
                                "2. Considera el contexto del modelo K-Means proporcionado\n"
                                "3. Clasifica como NORMAL o ANOMALIA\n"
                                "4. Si es ANOMALIA, identifica el tipo de ataque específico\n"
                                "5. Proporciona un motivo técnico específico\n\n"
                                "**Formato de respuesta (IMPORTANTE):**\n"
                                "Responde ÚNICAMENTE con una tabla en Markdown wcon estas columnas:\n"
                                "| fila | clasificacion | tipo_ataque | motivo |\n"
                                "|------|--------------|-------------|--------|\n"
                                "| 1    | NORMAL       | N/A         | Tráfico HTTP estándar |\n\n"
                            )
                            
                            if column_info:
                                batch_user_message += f"**Columnas especiales:**\n{column_info}\n\n"
                            
                            batch_user_message += f"**Datos CSV:**\n```csv\n{content}\n```"
                            
                            messages = [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": batch_user_message},
                            ]
                            
                            # Llamada a la API
                            result_api = LLMService.chat(messages, temperature=0.2)
                            
                            # Parsear respuesta
                            api_text = (
                                result_api.get("choices", [{}])[0]
                                .get("message", {})
                                .get("content", "")
                            )
                            
                            parsed_batch = LLMService.parse_response(api_text)
                            
                            if parsed_batch:
                                # Ajustar índices
                                for item in parsed_batch:
                                    row_val = item.get("fila", "")
                                    if str(row_val).isdigit():
                                        relative_idx = int(row_val) - 1
                                        absolute_idx = start_idx + relative_idx
                                        item["_absolute_idx"] = absolute_idx
                                
                                # Fallback secuencial si falla el mapeo
                                if len(parsed_batch) == len(batch_df):
                                    for k, item in enumerate(parsed_batch):
                                        if "_absolute_idx" not in item:
                                            item["_absolute_idx"] = start_idx + k
                            
                                all_parsed_results.extend(parsed_batch)
                            
                            # Actualizar barra de progreso
                            progress_bar.progress((ids + 1) / num_batches)
                        
                        status_text.text("Análisis completado!")
                        progress_bar.empty()

                        if all_parsed_results:
                            # Agregar predicciones al DataFrame
                            pred_df = sample_df.copy()
                            pred_df["prediccion_api"] = "Pendiente"
                            pred_df["tipo_ataque"] = "N/A"
                            pred_df["motivo_api"] = ""
                            
                            for item in all_parsed_results:
                                idx = item.get("_absolute_idx")
                                if idx is not None and 0 <= idx < len(pred_df):
                                    clasif = item.get("clasificacion", item.get("clasificación", "")).strip()
                                    tipo_ataque = item.get("tipo_ataque", item.get("tipo ataque", "N/A")).strip()
                                    motivo = item.get("motivo", "").strip()
                                    
                                    pred_df.iloc[idx, pred_df.columns.get_loc("prediccion_api")] = clasif
                                    pred_df.iloc[idx, pred_df.columns.get_loc("tipo_ataque")] = tipo_ataque
                                    pred_df.iloc[idx, pred_df.columns.get_loc("motivo_api")] = motivo
                            
                            # Guardar predicciones en session_state
                            st.session_state.api_predictions = pred_df
                            
                            # Mostrar resumen
                            procesados_df = pred_df[pred_df["prediccion_api"] != "Pendiente"]
                            anomalias_api = (procesados_df["prediccion_api"].str.upper() == "ANOMALIA").sum()
                            st.success(f"Análisis API completado: {anomalias_api} anomalías detectadas en {len(procesados_df)} logs procesados")
                        else:
                            st.warning("No se pudo parsear la respuesta de la API en ninguno de los lotes")
                    
                    except Exception as e:
                        st.error(f"Error en análisis API: {str(e)}")
                        st.info("Puedes revisar las predicciones en la página 'Predicción API'")
                
                st.rerun()
                
            except Exception as e:
                st.error(f"❌ Error durante el procesamiento: {str(e)}")
                st.exception(e)
    
    # Mostrar información de ayuda
    if st.session_state.get('anomaly_results') is None:
        with st.expander("¿Qué hace este sistema?"):
            st.markdown("""
            ### Pipeline Automático de Detección
            
            1. **Limpieza**: Elimina duplicados, maneja valores nulos
            2. **Transformación**: Convierte datos categóricos a numéricos
            3. **Extracción**: Crea features derivadas (timestamps, etc.)
            4. **Normalización**: Escala datos usando el scaler pre-entrenado
            5. **Predicción**: Asigna cada log a un cluster
            6. **Detección**: Identifica logs anómalos basándose en distancia al centroide
            7. **Clasificación**: Categoriza por severidad (Normal/Advertencia/Alta/Crítica)
            
            ### Formato Esperado
            
            El CSV puede contener cualquier columna. El sistema automáticamente:
            - Convierte timestamps a features temporales
            - Codifica variables categóricas
            - Crea features derivadas
            - Alinea con las features esperadas por el modelo
            """)


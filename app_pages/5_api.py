"""
Página: Predicción via API
Envía muestras de logs a DeepSeek API para análisis
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from modules.llm_service import LLMService
from modules.data_handler import load_data


def show():
    """Renderiza la página de predicción via API"""
    st.header("Predicción de Logs con DeepSeek API")
    
    # Verificar configuración de API
    is_configured, api_msg = LLMService.check_api_key()
    
    if not is_configured:
        st.error(f"{api_msg}")
        with st.expander("Instrucciones de Configuración"):
            st.markdown("""
            ### Cómo configurar la API de DeepSeek
            
            1. Obtén tu API key desde [DeepSeek Platform](https://platform.deepseek.com/)
            2. Crea un archivo `.env` en la raíz del proyecto si no existe
            3. Agrega la siguiente línea:
               ```
               DEEPSEEK_API_KEY=tu_api_key_aqui
               ```
            4. Reinicia la aplicación
            """)
        return
    
    st.success(f"{api_msg}")
    
    # Selector de fuente de datos
    st.subheader("Fuente de Datos")
    
    data_source = st.radio(
        "Selecciona la fuente de datos:",
        options=["session", "upload"],
        format_func=lambda x: "Usar datos cargados" if x == "session" else "Cargar archivo CSV aquí",
        horizontal=True
    )
    
    df_to_analyze = None
    
    if data_source == "session":
        # Usar datos de session_state
        if st.session_state.df is None:
            st.warning("No hay datos cargados. Ve a la sección 'Carga de Datos' o carga un archivo aquí.")
        else:
            st.info(f"Dataset actual: **{st.session_state.df_name}** ({len(st.session_state.df)} filas)")
            df_to_analyze = st.session_state.df
    
    else:  # upload
        uploaded_file = st.file_uploader(
            "Subir archivo CSV",
            type=["csv"],
            help="Carga un archivo CSV con logs para analizar"
        )
        
        if uploaded_file is not None:
            with st.spinner("Cargando archivo..."):
                df_to_analyze = load_data(uploaded_file)
                if df_to_analyze is not None:
                    st.success(f"Archivo cargado: {len(df_to_analyze)} filas, {len(df_to_analyze.columns)} columnas")
                else:
                    st.error("Error al cargar el archivo")
    
    # Si hay datos para analizar
    if df_to_analyze is not None:
        st.divider()
        st.subheader("Configuración de Análisis")
        
        # Configuración de muestra
        col1, col2 = st.columns(2)
        
        with col1:
            max_rows = min(len(df_to_analyze), 200)
            max_rows = max(max_rows, 1)
            rows = st.slider(
                "Número de filas a enviar",
                min_value=1,
                max_value=max_rows,
                value=min(50, max_rows),
                help="Más filas = mayor costo y tiempo de procesamiento"
            )
        
        # Crear muestra primero
        sample_df = df_to_analyze.head(rows)
        
        with col2:
            # Configuración automática de temperatura basada en anomalías
            if 'anomaly_score' in sample_df.columns:
                anomaly_rate = (sample_df['anomaly_score'] > 0).sum() / len(sample_df)
                # Si hay muchas anomalías, usar temperatura más baja para ser más preciso
                auto_temp = 0.1 if anomaly_rate > 0.3 else 0.2
            else:
                auto_temp = 0.2
            
            st.info(f"Temperatura automática: {auto_temp} (optimizada para este dataset)")
            temperature = auto_temp
        
        # Estimación de costo
        estimated_tokens = len(sample_df.to_csv(index=False)) // 4  # Aproximación
        st.info(f"Tokens estimados: ~{estimated_tokens:,} (entrada)")
        
        # Previsualización
        with st.expander("Previsualizar datos a enviar"):
            st.dataframe(sample_df, use_container_width=True, height=300)
        
        # Construir contexto del modelo
        model_context = ""
        if st.session_state.get('kmeans') is not None:
            kmeans = st.session_state.kmeans
            n_clusters = kmeans.n_clusters
            model_context += f"\n\n**Contexto del Modelo de Detección:**\n"
            model_context += f"- Sistema de detección basado en K-Means con {n_clusters} clusters\n"
            model_context += f"- Cada cluster representa un patrón de comportamiento en logs de red\n"
            
            # Si hay resultados de anomalías, agregar estadísticas
            if st.session_state.get('anomaly_results') is not None:
                stats = st.session_state.anomaly_results['stats']
                model_context += f"- Umbral de anomalía: percentil {stats.get('threshold_percentile', 95)}\n"
                model_context += f"- Tasa de anomalías en dataset completo: {stats['anomaly_percentage']:.1f}%\n"
            
            # Si el sample tiene información de clusters
            if 'cluster' in sample_df.columns:
                cluster_dist = sample_df['cluster'].value_counts().to_dict()
                model_context += f"- Distribución de clusters en esta muestra: {cluster_dist}\n"
            
            # Si hay scores de anomalía locales
            if 'anomaly_score' in sample_df.columns:
                local_anomalies = (sample_df['anomaly_score'] > 0).sum()
                model_context += f"- Anomalías detectadas localmente en esta muestra: {local_anomalies}/{len(sample_df)}\n"
        
        # Usar prompt por defecto sin permitir edición
        system_prompt = LLMService.generate_system_prompt(model_context)
        
        # Botón de envío
        if st.button("Analizar datos", type="primary", use_container_width=True):
            try:
                # Preparar datos para enviar
                content = sample_df.to_csv(index=False)
                
                # Construir descripción de columnas
                column_descriptions = []
                if 'cluster' in sample_df.columns:
                    column_descriptions.append("- 'cluster': Cluster asignado por el modelo K-Means")
                if 'anomaly_score' in sample_df.columns:
                    column_descriptions.append("- 'anomaly_score': Score de anomalía calculado localmente (mayor = más anómalo)")
                if 'severity' in sample_df.columns:
                    column_descriptions.append("- 'severity': Nivel de severidad asignado por el sistema local")
                
                column_info = "\n".join(column_descriptions) if column_descriptions else ""
                
                # Construir mensaje de usuario mejorado
                user_message = (
                    "Analiza los siguientes logs de red en formato CSV y clasifica cada uno.\n\n"
                    "**Instrucciones:**\n"
                    "1. Revisa cada fila cuidadosamente\n"
                    "2. Considera el contexto del modelo K-Means proporcionado\n"
                    "3. Si hay 'anomaly_score' o 'cluster', úsalos como referencia complementaria\n"
                    "4. Clasifica como NORMAL o ANOMALIA\n"
                    "5. Si es ANOMALIA, identifica el tipo de ataque específico\n"
                    "6. Proporciona un motivo técnico específico\n\n"
                    "**Formato de respuesta (IMPORTANTE):**\n"
                    "Responde ÚNICAMENTE con una tabla en Markdown con estas columnas:\n"
                    "| fila | clasificacion | tipo_ataque | motivo |\n"
                    "|------|--------------|-------------|--------|\n"
                    "| 1    | NORMAL       | N/A         | Tráfico HTTP estándar, comportamiento esperado |\n"
                    "| 2    | ANOMALIA     | Port Scanning | Múltiples intentos de conexión a puertos secuenciales |\n"
                    "| 3    | ANOMALIA     | DoS         | Volumen anormalmente alto de paquetes desde misma IP |\n\n"
                )
                
                if column_info:
                    user_message += f"**Columnas especiales en los datos:**\n{column_info}\n\n"
                
                user_message += f"**Datos CSV:**\n```csv\n{content}\n```"
                
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ]
                
                # Sección de transparencia: mostrar qué se envía a la API
                with st.expander("Ver qué se está enviando a la API", expanded=False):
                    st.markdown("### Transparencia del Análisis")
                    st.info("Esta sección muestra exactamente qué información se está enviando a DeepSeek para que sepas cómo se está analizando tu data.")
                    
                    st.markdown("#### Configuración")
                    col_t1, col_t2, col_t3 = st.columns(3)
                    col_t1.metric("Filas a analizar", rows)
                    col_t2.metric("Temperatura", temperature)
                    col_t3.metric("Tokens estimados", f"~{estimated_tokens:,}")
                    
                    st.markdown("#### Prompt del Sistema")
                    st.code(system_prompt, language="text")
                    
                    st.markdown("#### Mensaje de Usuario")
                    st.code(user_message[:500] + "..." if len(user_message) > 500 else user_message, language="text")
                    
                    st.markdown("#### Muestra de Datos (primeras 5 filas)")
                    st.dataframe(sample_df.head(5), use_container_width=True)
                    
                    st.markdown("#### Objetivo del Análisis")
                    st.markdown("""
                    La API analizará cada log y proporcionará:
                    1. **Clasificación**: NORMAL o ANOMALIA
                    2. **Tipo de Ataque**: Si es anomalía, identificará el tipo específico (DoS, Port Scanning, Brute Force, etc.)
                    3. **Motivo Técnico**: Explicación detallada de por qué se clasificó así
                    
                    Esto te ayudará a entender qué tipo de amenazas están presentes en tu red.
                    """)

                
                # Inicializar variables para batch processing
                BATCH_SIZE = 50
                total_rows = len(sample_df)
                num_batches = (total_rows + BATCH_SIZE - 1) // BATCH_SIZE
                
                all_parsed_results = []
                progress_bar = st.progress(0)
                status_text = st.empty()
                errors = []
                
                # Contenedor para resultados parciales
                results_container = st.container()
                
                try:
                    for ids in range(num_batches):
                        start_idx = ids * BATCH_SIZE
                        end_idx = min((ids + 1) * BATCH_SIZE, total_rows)
                        
                        batch_df = sample_df.iloc[start_idx:end_idx]
                        current_batch_num = ids + 1
                        
                        status_text.text(f"Procesando lote {current_batch_num}/{num_batches} (Filas {start_idx+1}-{end_idx})...")
                        
                        # Preparar datos del lote
                        content = batch_df.to_csv(index=False)
                        
                        # Construir mensaje de usuario para este lote
                        batch_user_message = (
                            f"Analiza este lote de logs ({start_idx+1} a {end_idx}) del total.\n\n"
                            "**Instrucciones:**\n"
                            "1. Revisa cada fila cuidadosamente\n"
                            "2. Considera el contexto del modelo K-Means proporcionado\n"
                            "3. Si hay 'anomaly_score' o 'cluster', úsalos como referencia complementaria\n"
                            "4. Clasifica como NORMAL o ANOMALIA\n"
                            "5. Si es ANOMALIA, identifica el tipo de ataque específico\n"
                            "6. Proporciona un motivo técnico específico\n\n"
                            "**Formato de respuesta (IMPORTANTE):**\n"
                            "Responde ÚNICAMENTE con una tabla en Markdown con estas columnas:\n"
                            "| fila | clasificacion | tipo_ataque | motivo |\n"
                            "|------|--------------|-------------|--------|\n"
                            "| 1    | NORMAL       | N/A         | Tráfico HTTP estándar |\n\n"
                        )
                        
                        if column_info:
                            batch_user_message += f"**Columnas especiales:**\n{column_info}\n\n"
                        
                        batch_user_message += f"**Datos CSV (Lote {current_batch_num}):**\n```csv\n{content}\n```"
                        
                        messages = [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": batch_user_message},
                        ]
                        
                        # Llamada a la API
                        try:
                            result = LLMService.chat(messages, temperature=temperature)
                            
                            # Extraer y parsear respuesta
                            api_text = (
                                result.get("choices", [{}])[0]
                                .get("message", {})
                                .get("content", "")
                            )
                            
                            parsed_batch = LLMService.parse_response(api_text)
                            
                            if parsed_batch:
                                # Ajustar índices relativos al lote absoluto
                                for item in parsed_batch:
                                    # Si la fila es un número, intentar ajustar si es relativo al csv enviado (1-based)
                                    # La API suele devolver índices 1..50 para cada lote
                                    row_val = item.get("fila", "")
                                    if str(row_val).isdigit():
                                        # Convertir a índice absoluto 0-based del DataFrame original
                                        # Si la API devuelve "1", corresponde a start_idx + 0
                                        # Si devuelve "50", corresponde a start_idx + 49
                                        relative_idx = int(row_val) - 1
                                        absolute_idx = start_idx + relative_idx
                                        item["_absolute_idx"] = absolute_idx
                                    else:
                                        # Fallback si no hay número de fila confiable: usar orden secuencial
                                        # Esto es riesgoso si la API salta filas, pero es lo mejor que tenemos
                                        # Asumimos que parsed_batch[k] corresponde a batch_df.iloc[k]
                                        pass
                                
                                # Si no logramos mapear por fila, asignamos secuencialmente
                                # Esto asume que la API devuelve resultados en orden
                                if len(parsed_batch) == len(batch_df):
                                    for k, item in enumerate(parsed_batch):
                                        if "_absolute_idx" not in item:
                                            item["_absolute_idx"] = start_idx + k
                                
                                all_parsed_results.extend(parsed_batch)
                            else:
                                errors.append(f"Lote {current_batch_num}: No se pudo parsear la respuesta")
                        
                        except Exception as e:
                            errors.append(f"Lote {current_batch_num}: Error API - {str(e)}")
                        
                        # Actualizar barra de progreso
                        progress_bar.progress((ids + 1) / num_batches)
                    
                    status_text.text("Análisis completado!")
                    progress_bar.empty()
                    
                    if errors:
                        with st.expander("Reporte de Errores en Lotes"):
                            for err in errors:
                                st.write(err)
                    
                    # Procesar resultados acumulados
                    if all_parsed_results:
                        st.divider()
                        st.subheader("Resultados del Análisis")
                        
                        # Crear DataFrame con predicciones
                        pred_df = sample_df.copy()
                        pred_df["prediccion_api"] = "Pendiente"
                        pred_df["tipo_ataque"] = "N/A"
                        pred_df["motivo_api"] = ""
                        
                        # Mapear resultados al DataFrame original
                        # Usamos un mapa para acceso rápido
                        for item in all_parsed_results:
                            idx = item.get("_absolute_idx")
                            
                            # Si no tenemos índice absoluto calculado, intentamos inferirlo o saltamos
                            if idx is None:
                                continue
                                
                            if 0 <= idx < len(pred_df):
                                clasif = item.get("clasificacion", item.get("clasificación", "")).strip()
                                tipo_ataque = item.get("tipo_ataque", item.get("tipo ataque", "N/A")).strip()
                                motivo = item.get("motivo", "").strip()
                                
                                pred_df.iloc[idx, pred_df.columns.get_loc("prediccion_api")] = clasif
                                pred_df.iloc[idx, pred_df.columns.get_loc("tipo_ataque")] = tipo_ataque
                                pred_df.iloc[idx, pred_df.columns.get_loc("motivo_api")] = motivo
                        
                        # Marcar filas que fallaron o no se procesaron como "Error/No procesado"
                        # Opcional: llenar huecos
                        
                        # Estadísticas
                        st.subheader("Resumen de Predicciones")
                        
                        # Recalcular métricas excluyendo pendientes
                        procesados_df = pred_df[pred_df["prediccion_api"] != "Pendiente"]
                        total_proc = len(procesados_df)
                        
                        anomalias = (procesados_df["prediccion_api"].str.upper() == "ANOMALIA").sum()
                        normales = (procesados_df["prediccion_api"].str.upper() == "NORMAL").sum()
                        sin_clasificar = len(pred_df) - total_proc
                        
                        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
                        col_m1.metric("Total Logs", len(pred_df))
                        col_m2.metric("Anomalías", anomalias, delta=f"{anomalias/total_proc*100:.1f}%" if total_proc > 0 else "0%")
                        col_m3.metric("Normales", normales, delta=f"{normales/total_proc*100:.1f}%" if total_proc > 0 else "0%")
                        col_m4.metric("Sin Clasificar", sin_clasificar)
                        
                        # Gráfico de distribución
                        if anomalias + normales > 0:
                            fig = go.Figure(data=[
                                go.Pie(
                                    labels=["Normal", "Anomalía", "Sin Clasificar"],
                                    values=[normales, anomalias, sin_clasificar],
                                    marker_colors=["#00CC96", "#EF553B", "#636EFA"],
                                    hole=0.4
                                )
                            ])
                            fig.update_layout(
                                title="Distribución de Predicciones",
                                template="plotly_dark"
                            )
                            st.plotly_chart(fig, use_container_width=True)
                        
                        # Gráfico de tipos de ataques detectados
                        if anomalias > 0:
                            st.subheader("Tipos de Ataques Detectados")
                            
                            # Filtrar solo anomalías y contar tipos de ataque
                            anomalias_df = procesados_df[procesados_df["prediccion_api"].str.upper() == "ANOMALIA"]
                            attack_counts = anomalias_df["tipo_ataque"].value_counts()
                            
                            if len(attack_counts) > 0:
                                fig_attacks = go.Figure(data=[
                                    go.Bar(
                                        x=attack_counts.index,
                                        y=attack_counts.values,
                                        marker_color='#EF553B',
                                        text=attack_counts.values,
                                        textposition='auto',
                                    )
                                ])
                                fig_attacks.update_layout(
                                    title="Distribución de Tipos de Ataque",
                                    xaxis_title="Tipo de Ataque",
                                    yaxis_title="Cantidad",
                                    template="plotly_dark",
                                    showlegend=False
                                )
                                st.plotly_chart(fig_attacks, use_container_width=True)
                                
                                # Mostrar resumen de ataques
                                st.markdown("**Resumen de Amenazas Detectadas:**")
                                for attack_type, count in attack_counts.items():
                                    percentage = (count / anomalias * 100) if anomalias > 0 else 0
                                    st.markdown(f"- **{attack_type}**: {count} logs ({percentage:.1f}% de las anomalías)")

                        
                        # Tabla de predicciones mejorada
                        st.subheader("Predicciones Detalladas")
                        
                        st.info("Mostrando las predicciones más importantes. Las anomalías se priorizan sobre logs normales.")
                        
                        # Preparar DataFrame simplificado con solo columnas esenciales
                        essential_cols = ["prediccion_api", "tipo_ataque", "motivo_api"]
                        
                        # Separar anomalías y normales
                        anomalias_df = procesados_df[procesados_df["prediccion_api"].str.upper() == "ANOMALIA"].copy()
                        normales_df = procesados_df[procesados_df["prediccion_api"].str.upper() == "NORMAL"].copy()
                        pendientes_df = pred_df[pred_df["prediccion_api"] == "Pendiente"].copy()
                        
                        # Determinar cuántos mostrar
                        max_anomalias = min(10, len(anomalias_df))  # Máximo 10 anomalías
                        max_normales = min(5, len(normales_df))     # Máximo 5 normales
                        
                        # Mostrar Anomalías
                        if len(anomalias_df) > 0:
                            st.markdown("### Anomalías Detectadas")
                            top_anomalies = anomalias_df.head(max_anomalias)[essential_cols].copy()
                            # Ajustar índice visual para coincidir con fila original
                            
                            styled_anomalias = top_anomalies.style.apply(
                                lambda x: ['background-color: #ff4b4b20' if i % 2 == 0 else 'background-color: #ff4b4b10' for i in range(len(x))],
                                axis=0
                            )
                            
                            st.dataframe(styled_anomalias, use_container_width=True)
                            
                            if len(anomalias_df) > max_anomalias:
                                st.caption(f"... y {len(anomalias_df) - max_anomalias} anomalías más")
                        
                        # Mostrar Normales
                        if len(normales_df) > 0:
                            with st.expander(f"Logs Normales (mostrando {max_normales} de {len(normales_df)})", expanded=False):
                                top_normales = normales_df.head(max_normales)[essential_cols].copy()
                                st.dataframe(top_normales, use_container_width=True)
                        
                        # Mostrar no procesados si hay
                        if len(pendientes_df) > 0:
                            st.warning(f"{len(pendientes_df)} logs no pudieron ser clasificados por la API.")
                            with st.expander("Ver logs sin clasificar"):
                                st.dataframe(pendientes_df, use_container_width=True)
                        
                        # Opción para ver tabla completa
                        with st.expander("Ver tabla completa con todas las columnas", expanded=False):
                            st.dataframe(pred_df, use_container_width=True, height=400)
                        
                        # Comparación con detección local (si está disponible)
                        if "anomaly_score" in pred_df.columns:
                            st.subheader("Comparación con Detección Local")
                            
                            pred_df["clasificacion_local"] = pred_df["anomaly_score"].apply(
                                lambda x: "ANOMALIA" if pd.notna(x) and x > 0 else "NORMAL"
                            )
                            
                            # Solo comparar procesados
                            df_comp = pred_df[pred_df["prediccion_api"] != "Pendiente"]
                            
                            if len(df_comp) > 0:
                                coincidencias = (
                                    df_comp["prediccion_api"].str.upper() == df_comp["clasificacion_local"]
                                ).sum()
                                
                                st.metric(
                                    "Coincidencias",
                                    f"{coincidencias}/{len(df_comp)}",
                                    delta=f"{coincidencias/len(df_comp)*100:.1f}%"
                                )
                        
                        # Exportación
                        st.divider()
                        st.subheader("Exportar Resultados")
                        
                        col_exp1, col_exp2 = st.columns(2)
                        
                        with col_exp1:
                            csv_data = pred_df.to_csv(index=False)
                            st.download_button(
                                "Descargar CSV",
                                data=csv_data,
                                file_name="predicciones_deepseek.csv",
                                mime="text/csv",
                                use_container_width=True
                            )
                        
                        with col_exp2:
                            import json
                            json_data = {
                                "metadata": {
                                    "total_logs": len(pred_df),
                                    "anomalias": int(anomalias),
                                    "normales": int(normales),
                                    "temperatura": temperature,
                                    "filas_analizadas": rows
                                },
                                "predicciones": pred_df.to_dict(orient="records")
                            }
                            st.download_button(
                                "Descargar JSON",
                                data=json.dumps(json_data, indent=2, ensure_ascii=False),
                                file_name="predicciones_deepseek.json",
                                mime="application/json",
                                use_container_width=True
                            )
                    else:
                        st.error("No se obtuvieron resultados válidos de ninguno de los lotes.")
                
                except Exception as e:
                    st.error(f"Error crítico en el proceso de lotes: {str(e)}")
                    st.exception(e)

            except Exception as e:
                st.error(f"Error en la preparación o ejecución del análisis: {str(e)}")

    
    else:
        st.info("Selecciona una fuente de datos para comenzar el análisis")

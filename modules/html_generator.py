"""
Generador de reportes en HTML (Estilo Documento)
No requiere librerías externas.
"""
import re
import html

def create_html(markdown_text):
    """
    Convierte el texto Markdown del reporte en un HTML estilizado
    que parece un documento de Word/PDF.
    """
    
    # Procesamiento simple de Markdown a HTML
    # 1. Escapar HTML base
    text = html.escape(markdown_text)
    
    # 2. Reemplazos básicos
    # Headers
    text = re.sub(r'^# (.*)$', r'<h1>\1</h1>', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.*)$', r'<h2>\1</h2>', text, flags=re.MULTILINE)
    text = re.sub(r'^### (.*)$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    
    # Bold
    text = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', text)
    
    # Listas
    text = re.sub(r'^- (.*)$', r'<li>\1</li>', text, flags=re.MULTILINE)
    
    # Saltos de línea
    text = text.replace('\n\n', '<br><br>')
    
    # Envolver listas (muy básico)
    text = text.replace('</li><br><br><li>', '</li><li>')
    text = re.sub(r'(<li>.*?</li>)', r'<ul>\1</ul>', text, flags=re.DOTALL)
    # Limpieza de ul anidados incorrectos por regex simple
    text = text.replace('</ul><ul>', '')
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Informe de Inteligencia</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                background-color: #f0f2f5;
                color: #333;
                line-height: 1.6;
                padding: 20px;
            }}
            .document {{
                max_width: 800px;
                margin: 0 auto;
                background: white;
                padding: 50px;
                border-radius: 8px;
                box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            }}
            h1 {{ color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
            h2 {{ color: #34495e; margin-top: 30px; }}
            h3 {{ color: #16a085; }}
            ul {{ padding-left: 20px; }}
            li {{ margin-bottom: 8px; }}
            strong {{ color: #e74c3c; }}
            .footer {{
                margin-top: 50px;
                font-size: 0.8em;
                color: #7f8c8d;
                text-align: center;
                border-top: 1px solid #eee;
                padding-top: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="document">
            {text}
            <div class="footer">
                Generado automáticamente por DeepSeek + IDS System
            </div>
        </div>
    </body>
    </html>
    """
    
    return html_content

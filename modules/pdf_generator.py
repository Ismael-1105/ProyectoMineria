try:
    from fpdf import FPDF
    FPDF_AVAILABLE = True
except ImportError:
    FPDF_AVAILABLE = False
    class FPDF: pass # Dummy class to avoid NameError in definition below

import re

class PDFReport(FPDF):
    def header(self):
        if not FPDF_AVAILABLE: return
        self.set_font('helvetica', 'B', 15)
        self.cell(0, 10, 'Informe de Inteligencia de Seguridad', border=0, align='C', new_x="LMARGIN", new_y="NEXT")
        self.ln(5)

    def footer(self):
        if not FPDF_AVAILABLE: return
        self.set_y(-15)
        self.set_font('helvetica', 'I', 8)
        self.cell(0, 10, f'Página {self.page_no()}/{{nb}}', align='C')

def create_pdf(markdown_text):
    if not FPDF_AVAILABLE:
        return None
        
    pdf = PDFReport()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)
    
    # Procesamiento básico de Markdown a PDF text
    lines = markdown_text.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            pdf.ln(5)
            continue
            
        # Headers
        if line.startswith('# '):
            pdf.set_font("helvetica", 'B', 16)
            pdf.multi_cell(0, 10, line.replace('# ', ''))
            pdf.set_font("helvetica", size=12)
        elif line.startswith('## '):
            pdf.set_font("helvetica", 'B', 14)
            pdf.multi_cell(0, 10, line.replace('## ', ''))
            pdf.set_font("helvetica", size=12)
        elif line.startswith('### '):
            pdf.set_font("helvetica", 'B', 12)
            pdf.multi_cell(0, 10, line.replace('### ', ''))
            pdf.set_font("helvetica", size=12)
            
        # Listas
        elif line.startswith('- ') or line.startswith('* '):
            pdf.set_x(20) # Indent
            pdf.multi_cell(0, 8, f"• {line[2:]}")
            
        # Bold (muy simple, solo al inicio o completo)
        elif '**' in line:
            # Reemplazo simple para visualización limpia sin asteriscos
            clean_line = line.replace('**', '')
            pdf.multi_cell(0, 8, clean_line)
            
        else:
            pdf.multi_cell(0, 8, line)
            
    return pdf.output(dest='S')

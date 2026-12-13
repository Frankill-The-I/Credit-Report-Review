import os
import re
from datetime import datetime
from flask import Flask, render_template, request, send_file
import pdfplumber
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

app = Flask(__name__)
UPLOAD_FOLDER = 'temp_uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def extract_report_data(pdf_path):
    """
    Extrae texto, fecha de emisión, cuentas y inquiries de un reporte de crédito en PDF.
    (Implementa lógica heurística adaptable al formato de los burós).
    """
    full_text = ""
    report_date = datetime.now() # Fecha por defecto si no se detecta
    accounts = set()
    inquiries = set()

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                full_text += text + "\n"

    # 1. Búsqueda de fecha del reporte (ej: "Report Date: MM/DD/YYYY" o similar)
    date_matches = re.findall(r'(?:Report Date|Date Issued|Fecha)[:\s]*([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})', full_text, re.IGNORECASE)
    if date_matches:
        try:
            report_date = datetime.strptime(date_matches[0], '%m/%d/%Y')
        except ValueError:
            try:
                report_date = datetime.strptime(date_matches[0], '%m/%d/%y')
            except:
                pass

    # 2. Extracción simulada/heurística de cuentas (Trade Lines) y estado
    # (En producción, ajusta estas RegEx según el formato exacto de IdentityIQ o SmartCredit)
    account_lines = re.findall(r'(EQUIFAX|EXPERIAN|TRANSUNION)?[\s\-]*([A-Z0-9\*\s]{4,30})\s+(Open|Closed|Derogatory|Collection)', full_text, re.IGNORECASE)
    for bureau, acc_name, status in account_lines:
        clean_name = acc_name.strip()
        if len(clean_name) > 3:
            accounts.add((clean_name, status.capitalize()))

    # Si el parser encuentra pocas líneas, simulamos la extracción basada en líneas con palabras clave de cuentas
    if not accounts:
        for line in full_text.split('\n'):
            if "COLLECTION" in line.upper() or "CHARGED-OFF" in line.upper() or "DEROGATORY" in line.upper():
                accounts.add((line.strip()[:40], "Derogatory"))

    # 3. Extracción de Inquiries
    inquiry_lines = re.findall(r'(Inquiry|Consultas)[\s:]*([A-Za-z0-9\s]{3,25})[\s\-]*([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})', full_text, re.IGNORECASE)
    for _, creditor, date_str in inquiry_lines:
        inquiries.add(creditor.strip())

    return {
        "date": report_date,
        "accounts": accounts,
        "inquiries": inquiries,
        "raw_text": full_text
    }

def generate_audit_pdf(output_path, comparison_results):
    """Genera un reporte PDF profesional y ejecutivo utilizando ReportLab."""
    doc = SimpleDocTemplate(output_path, pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ExecTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#1E3A8A'),
        spaceAfter=6
    )

    subtitle_style = ParagraphStyle(
        'ExecSubtitle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=15
    )

    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#0F172A'),
        spaceBefore=10,
        spaceAfter=6
    )

    normal_style = ParagraphStyle(
        'ExecNormal',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#334155')
    )

    elements = []

    # Encabezado
    elements.append(Paragraph("AUDITORÍA Y COMPARACIÓN DE REPORTES DE CRÉDITO", title_style))
    elements.append(Paragraph(f"Fecha de Generación: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Análisis Intermensual", subtitle_style))
    elements.append(Spacer(1, 10))

    # Resumen Ejecutivo (Métricas)
    elements.append(Paragraph("1. Resumen de Resultados Logrados", section_heading))

    summary_data = [
        ["Métrica Evaluada", "Cantidad Detectada"],
        ["Cuentas Negativas / Colecciones Removidas", str(len(comparison_results['removed_accounts']))],
        ["Inquiries (Consultas Duras) Eliminados", str(len(comparison_results['removed_inquiries']))],
        ["Cuentas Nuevas / Añadidas", str(len(comparison_results['new_accounts']))]
    ]

    t_summary = Table(summary_data, colWidths=[300, 200])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (1,0), colors.HexColor('#1E3A8A')),
        ('TEXTCOLOR', (0,0), (1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#F8FAFC')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('FONTSIZE', (0,0), (-1,-1), 9),
    ]))
    elements.append(t_summary)
    elements.append(Spacer(1, 15))

    # Detalle de Cuentas Removidas
    elements.append(Paragraph("2. Detalle de Cuentas Removidas con Éxito", section_heading))
    if comparison_results['removed_accounts']:
        acc_data = [["Cuenta / Prestamista", "Estado Anterior"]]
        for acc in comparison_results['removed_accounts']:
            acc_data.append([acc[0], acc[1]])

        t_acc = Table(acc_data, colWidths=[350, 150])
        t_acc.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (1,0), colors.HexColor('#059669')), # Verde éxito
            ('TEXTCOLOR', (0,0), (1,0), colors.whitesmoke),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('FONTSIZE', (0,0), (-1,-1), 8.5),
        ]))
        elements.append(t_acc)
    else:
        elements.append(Paragraph("No se registraron eliminaciones de cuentas en este periodo.", normal_style))

    doc.build(elements)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/compare', methods=['POST'])
def compare_reports():
    if 'file1' not in request.files or 'file2' not in request.files:
        return "Debe subir ambos archivos", 400

    f1 = request.files['file1']
    f2 = request.files['file2']

    path1 = os.path.join(UPLOAD_FOLDER, f1.filename)
    path2 = os.path.join(UPLOAD_FOLDER, f2.filename)
    f1.save(path1)
    f2.save(path2)

    try:
        # Extraer datos de ambos reportes
        reportA = extract_report_data(path1)
        reportB = extract_report_data(path2)

        # Ordenar cronológicamente de forma automática (Mes Antiguo vs Mes Reciente)
        if reportA['date'] <= reportB['date']:
            old_rep, new_rep = reportA, reportB
        else:
            old_rep, new_rep = reportB, reportA

        # Lógica de comparación de conjuntos
        removed_accounts = old_rep['accounts'] - new_rep['accounts']
        new_accounts = new_rep['accounts'] - old_rep['accounts']
        removed_inquiries = old_rep['inquiries'] - new_rep['inquiries']

        results = {
            "removed_accounts": list(removed_accounts),
            "new_accounts": list(new_accounts),
            "removed_inquiries": list(removed_inquiries)
        }

        # Generar PDF de salida temporal
        pdf_output_path = os.path.join(UPLOAD_FOLDER, 'Auditoria_Credito_Resultado.pdf')
        generate_audit_pdf(pdf_output_path, results)

        # Enviar archivo PDF generado al usuariorue, download_name='Reporte_Auditoria_Credito.pdf')

        return send_file(pdf_output_path, as_attachment=True, download_name='Reporte_Auditoria_Credito.pdf')

    finally:
        # Limpieza inmediata de archivos temporales del servidor (Enfoque Stateless)
        if os.path.exists(path1): os.remove(path1)
        if os.path.exists(path2): os.remove(path2)

if __name__ == '__main__':
    app.run(debug=True, port=5000)

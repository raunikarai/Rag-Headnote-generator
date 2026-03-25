from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
import os

def render_headnote_pdf(data, output_path):
    """
    Renders a formal legal headnote PDF.
    
    Args:
        data (dict): The full headnote payload containing metadata, structured_headnote, etc.
        output_path (str): Path to save the PDF.
    """
    doc = SimpleDocTemplate(output_path, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontSize=14,
        alignment=1, # Center
        spaceAfter=12
    )
    
    section_style = ParagraphStyle(
        'SectionStyle',
        parent=styles['Heading2'],
        fontSize=12,
        bold=True,
        spaceBefore=10,
        spaceAfter=5
    )
    
    normal_style = styles['Normal']
    
    story = []

    # 1. Metadata / Title
    meta = data.get("metadata", {})
    case_name = f"{meta.get('appellant', 'Appellant')} vs. {meta.get('respondent', 'Respondent')}"
    story.append(Paragraph(case_name.upper(), title_style))
    story.append(Paragraph(f"Citation: {meta.get('citation', 'Pending')}", normal_style))
    story.append(Paragraph(f"Date: {meta.get('judgment_date', 'N/A')}", normal_style))
    story.append(Spacer(1, 12))

    # 2. Structured Sections
    structured = data.get("structured_headnote", {})
    for section_name, content in structured.items():
        if content:
            story.append(Paragraph(section_name.upper(), section_style))
            # If it's a list (like in Held), join it
            if isinstance(content, list):
                content_text = " ".join(content)
            else:
                content_text = str(content)
            story.append(Paragraph(content_text, normal_style))
            story.append(Spacer(1, 6))

    # 3. SCR Full Formatting (optional block)
    scr_text = data.get("scr_formatted_headnote", "")
    if scr_text:
        story.append(Spacer(1, 20))
        story.append(Paragraph("SCR COMPLIANT FORMAT", section_style))
        story.append(Paragraph(scr_text.replace("\n", "<br/>"), normal_style))

    doc.build(story)
    return output_path

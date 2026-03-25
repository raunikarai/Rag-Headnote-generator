from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

def render_headnote_docx(data, output_path):
    """
    Renders a headnote to MS Word (.docx) format.
    
    Args:
        data (dict): The full headnote payload.
        output_path (str): Path to save the DOCX.
    """
    document = Document()

    # 1. Metadata / Title
    meta = data.get("metadata", {})
    case_name = f"{meta.get('appellant', 'Appellant')} vs. {meta.get('respondent', 'Respondent')}".upper()
    title = document.add_heading(case_name, level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta_paragraph = document.add_paragraph()
    meta_paragraph.add_run(f"Citation: {meta.get('citation', 'Pending')}\n").bold = True
    meta_paragraph.add_run(f"Date: {meta.get('judgment_date', 'N/A')}")
    meta_paragraph.add_run(f"\nBench: {meta.get('bench', 'N/A')}")

    # 2. Structured Sections
    structured = data.get("structured_headnote", {})
    for section_name, content in structured.items():
        if content:
            document.add_heading(section_name.upper(), level=1)
            # Handle list vs string
            if isinstance(content, list):
                content_text = " ".join(content)
            else:
                content_text = str(content)
            document.add_paragraph(content_text)

    # 3. SCR Full Formatting (optional block)
    scr_text = data.get("scr_formatted_headnote", "")
    if scr_text:
        document.add_page_break()
        document.add_heading("SCR COMPLIANT FORMAT", level=1)
        document.add_paragraph(scr_text)

    document.save(output_path)
    return output_path

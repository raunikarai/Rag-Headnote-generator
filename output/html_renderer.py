def render_headnote_html(data, output_path):
    """
    Renders a headnote to HTML format with a clean, legal-professional design.
    
    Args:
        data (dict): The full headnote payload.
        output_path (str): Path to save the HTML.
    """
    meta = data.get("metadata", {})
    case_name = f"{meta.get('appellant', 'Appellant')} vs. {meta.get('respondent', 'Respondent')}".upper()
    citation = f"{meta.get('citation', 'Pending')}"
    judgment_date = f"{meta.get('judgment_date', 'N/A')}"
    bench = f"{meta.get('bench', 'N/A')}"

    # Generate section blocks
    sections_html = ""
    structured = data.get("structured_headnote", {})
    for section_name, content in structured.items():
        if content:
            # Handle list vs string
            if isinstance(content, list):
                content_text = " ".join(content)
            else:
                content_text = str(content)
            sections_html += f"""
            <div class='section'>
                <div class='section-title'>{section_name.upper()}</div>
                <div class='section-content'>{content_text}</div>
            </div>
            """

    # Generate SCR formatted block
    scr_text = data.get("scr_formatted_headnote", "").replace("\n", "<br/>")
    scr_html = f"""
    <div class='section'>
        <div class='section-title'>SCR COMPLIANT FORMAT</div>
        <div class='section-content' style='font-family: serif; white-space: pre-wrap;'>{scr_text}</div>
    </div>
    """ if scr_text else ""

    html_content = f"""
    <!DOCTYPE html>
    <html lang='en'>
    <head>
        <meta charset='UTF-8'>
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <title>Headnote: {case_name}</title>
        <style>
            body {{
                font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
                margin: 0;
                padding: 40px;
                background-color: #f4f4f4;
                color: #333;
                line-height: 1.6;
            }}
            .container {{
                max-width: 800px;
                margin: 0 auto;
                background-color: #fff;
                padding: 40px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                border-radius: 8px;
            }}
            h1 {{
                font-size: 24px;
                text-align: center;
                border-bottom: 2px solid #333;
                padding-bottom: 15px;
                margin-top: 0;
            }}
            .meta-info {{
                margin-bottom: 30px;
                padding-bottom: 15px;
                border-bottom: 1px solid #ddd;
            }}
            .meta-info div {{
                margin-bottom: 8px;
            }}
            .meta-info strong {{
                font-weight: 600;
            }}
            .section {{
                margin-bottom: 25px;
            }}
            .section-title {{
                font-size: 16px;
                font-weight: 700;
                background-color: #f0f0f0;
                padding: 8px 12px;
                margin-bottom: 10px;
                border-left: 4px solid #333;
            }}
            .section-content {{
                padding: 5px 12px;
                text-align: justify;
            }}
            @media print {{
                body {{
                    background-color: #fff;
                    padding: 0;
                }}
                .container {{
                    box-shadow: none;
                    width: 100%;
                }}
            }}
        </style>
    </head>
    <body>
        <div class='container'>
            <h1>{case_name}</h1>
            <div class='meta-info'>
                <div><strong>Citation:</strong> {citation}</div>
                <div><strong>Date of Judgment:</strong> {judgment_date}</div>
                <div><strong>Bench:</strong> {bench}</div>
            </div>
            {sections_html}
            {scr_html}
        </div>
    </body>
    </html>
    """

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    return output_path

import pdfplumber
from typing import List, Dict

from ingest.ocr_fallback import extract_text_with_ocr


def load_pdf(pdf_path: str) -> List[Dict]:
    """
    Extract page-wise text from a PDF.

    Returns:
        [
          {
            "page": int,
            "text": str
          }
        ]
    """
    pages = []

    with pdfplumber.open(pdf_path) as pdf:
        for idx, page in enumerate(pdf.pages):
            text = page.extract_text()

            if not text or not text.strip():
                text = extract_text_with_ocr(page)

            if text and text.strip():
                pages.append(
                    {
                        "page": idx + 1,
                        "text": text.strip(),
                    }
                )

    return pages

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Dict, List

from docx import Document


def get_doc_runtime_status() -> dict:
    antiword = subprocess.run(
        ["which", "antiword"], capture_output=True, text=True, check=False
    )
    return {
        "docx_available": True,
        "doc_available": antiword.returncode == 0,
        "doc_reason": "antiword found" if antiword.returncode == 0 else "antiword not installed",
    }


def _load_docx(docx_path: str) -> List[Dict]:
    doc = Document(docx_path)
    lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
    if not lines:
        return []

    # Keep the same page-wise interface as PDF ingestion.
    return [{"page": 1, "text": "\n".join(lines)}]


def _load_doc(doc_path: str) -> List[Dict]:
    # Attempt .doc extraction via antiword when available.
    antiword = subprocess.run(
        ["which", "antiword"], capture_output=True, text=True, check=False
    )
    if antiword.returncode != 0:
        raise ValueError(
            "Legacy .doc support requires 'antiword' to be installed on the host."
        )

    result = subprocess.run(
        ["antiword", doc_path], capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        raise ValueError("Failed to read .doc file with antiword.")

    text = result.stdout.strip()
    if not text:
        return []
    return [{"page": 1, "text": text}]


def load_doc_file(file_path: str) -> List[Dict]:
    suffix = Path(file_path).suffix.lower()
    if suffix == ".docx":
        return _load_docx(file_path)
    if suffix == ".doc":
        return _load_doc(file_path)
    raise ValueError("Unsupported document type for doc loader.")

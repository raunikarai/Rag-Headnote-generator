from __future__ import annotations

import shutil
import subprocess
from typing import Optional


try:
	import pytesseract
except Exception:  # pragma: no cover
	pytesseract = None


def get_ocr_runtime_status() -> dict:
	if pytesseract is None:
		return {
			"available": False,
			"reason": "pytesseract Python package is not installed",
		}

	tesseract_bin = shutil.which("tesseract")
	if not tesseract_bin:
		return {
			"available": False,
			"reason": "tesseract binary not found on PATH",
		}

	version_proc = subprocess.run(
		[tesseract_bin, "--version"], capture_output=True, text=True, check=False
	)
	if version_proc.returncode != 0:
		return {
			"available": False,
			"reason": "tesseract binary exists but failed to execute",
		}

	first_line = (version_proc.stdout or "").splitlines()
	return {
		"available": True,
		"reason": first_line[0] if first_line else "tesseract runtime detected",
	}


def extract_text_with_ocr(pdfplumber_page) -> str:
	"""
	OCR fallback for scanned pages.

	Returns empty string when OCR is unavailable or fails, so the caller can
	continue processing without crashing.
	"""
	status = get_ocr_runtime_status()
	if not status["available"]:
		return ""

	try:
		page_image = pdfplumber_page.to_image(resolution=200)
		pil_image = page_image.original
		text: Optional[str] = pytesseract.image_to_string(pil_image)
		return (text or "").strip()
	except Exception:
		return ""

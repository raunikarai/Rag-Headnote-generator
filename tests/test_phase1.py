import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document

from generation.summary_generator import build_irac_summary
from ingest.doc_loader import load_doc_file
from ingest import file_validator
from ingest.file_validator import validate_and_fingerprint_file, register_processed_file
from ingest.pdf_loader import load_pdf
from processing.metadata_extractor import metadata_completeness_report


class _FakePage:
    def __init__(self, text=None):
        self._text = text

    def extract_text(self):
        return self._text


class _FakePdf:
    def __init__(self, pages):
        self.pages = pages

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class Phase1Tests(unittest.TestCase):
    def test_docx_ingestion(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            docx_path = Path(tmpdir) / "sample.docx"
            doc = Document()
            doc.add_paragraph("Issue: Whether appeal is maintainable")
            doc.add_paragraph("Held: Appeal is dismissed")
            doc.save(docx_path)

            pages = load_doc_file(str(docx_path))
            self.assertEqual(len(pages), 1)
            self.assertEqual(pages[0]["page"], 1)
            self.assertIn("Issue", pages[0]["text"])

    def test_pdf_loader_uses_ocr_fallback(self):
        fake_pdf = _FakePdf([_FakePage(text=None)])
        with patch("ingest.pdf_loader.pdfplumber.open", return_value=fake_pdf), patch(
            "ingest.pdf_loader.extract_text_with_ocr", return_value="OCR extracted text"
        ):
            pages = load_pdf("dummy.pdf")

        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0]["text"], "OCR extracted text")

    def test_duplicate_detection(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            sample_file = Path(tmpdir) / "sample.pdf"
            sample_file.write_bytes(b"%PDF-1.4 sample data")

            hash_db = Path(tmpdir) / "hashes.db"
            hash_store = Path(tmpdir) / "hashes.json"
            with patch.object(file_validator, "HASH_DB_PATH", hash_db), patch.object(
                file_validator, "HASH_STORE_PATH", hash_store
            ), patch(
                "ingest.file_validator._validate_readable", return_value=None
            ):
                file_info = validate_and_fingerprint_file("sample.pdf", str(sample_file))
                register_processed_file(file_info["sha256"], "sample.pdf")

                with self.assertRaises(ValueError) as ctx:
                    validate_and_fingerprint_file("sample.pdf", str(sample_file))

                self.assertIn("Duplicate file detected", str(ctx.exception))
                conn = sqlite3.connect(hash_db)
                try:
                    row = conn.execute(
                        "SELECT file_name FROM processed_files WHERE file_hash = ?",
                        (file_info["sha256"],),
                    ).fetchone()
                finally:
                    conn.close()

                self.assertIsNotNone(row)
                self.assertEqual(row[0], "sample.pdf")

    def test_irac_creac_structure(self):
        summary = build_irac_summary(
            {
                "Issues": "Whether limitation bars the petition.",
                "Facts": "The delay was 120 days without sufficient cause.",
                "Held": "Petition dismissed.",
            },
            metadata={"statutes": ["Section 5 of the Limitation Act"]},
        )

        self.assertIn("irac", summary)
        self.assertIn("creac", summary)
        self.assertIn("issue", summary["irac"])
        self.assertIn("rule", summary["irac"])
        self.assertIn("explanation", summary["creac"])

    def test_metadata_completeness_report(self):
        report = metadata_completeness_report(
            {
                "case_number": "W.P. No. 123 of 2024",
                "parties": "A vs B",
                "counsel": ["X", "Y"],
                "coram": "Justice A",
                "reservation_date": "01.01.2024",
                "pronouncement_date": "10.01.2024",
                "outcome": "dismissed",
                "statutes": ["Section 5 of Limitation Act"],
                "precedents": ["ABC vs DEF"],
                "keywords": ["limitation"],
            }
        )
        self.assertEqual(report["score_percent"], 100.0)


if __name__ == "__main__":
    unittest.main()

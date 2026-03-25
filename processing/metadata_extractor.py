from __future__ import annotations

import re
from typing import Dict, List


def _first_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return match.group(1).strip() if match else ""


def _collect_unique(pattern: str, text: str) -> List[str]:
    values = re.findall(pattern, text, flags=re.IGNORECASE)
    cleaned = []
    seen = set()
    for value in values:
        normalized = value.strip()
        if normalized and normalized.lower() not in seen:
            cleaned.append(normalized)
            seen.add(normalized.lower())
    return cleaned


def extract_metadata(pages: List[Dict]) -> Dict:
    full_text = "\n".join(page.get("text", "") for page in pages)

    metadata = {
        "case_number": _first_match(r"(?:C\.?A\.?|W\.?P\.?|Crl\.?\s*O\.?P\.?|S\.?L\.?P\.?|Case\s*No\.?)[\s:.-]*([^\n,;]{4,80})", full_text),
        "parties": _first_match(r"([A-Z][^\n]{2,80}\s+v(?:s\.?|ersus)\s+[^\n]{2,80})", full_text),
        "coram": _first_match(r"Coram\s*[:.-]?\s*([^\n]{3,200})", full_text),
        "reservation_date": _first_match(r"(?:Reserved\s*on|Reserved\s*for\s*orders\s*on)\s*[:.-]?\s*([^\n]{4,40})", full_text),
        "pronouncement_date": _first_match(r"(?:Pronounced\s*on|Delivered\s*on|Dated)\s*[:.-]?\s*([^\n]{4,40})", full_text),
        "outcome": _first_match(r"(?:petition|appeal|suit)[^\n]{0,80}(allowed|dismissed|partly allowed|disposed of)", full_text),
        "statutes": _collect_unique(r"(Section\s+\d+[A-Za-z0-9()\/-]*\s+of\s+[^\n,.]{3,120})", full_text),
        "precedents": _collect_unique(r"([A-Z][^\n]{2,100}\s+v(?:s\.?|ersus)\s+[^\n]{2,100})", full_text),
        "keywords": _collect_unique(r"\b(ratio decidendi|natural justice|jurisdiction|limitation|burden of proof|constitutional|writ|appeal)\b", full_text),
    }

    # Counsel extraction is often formatted as "For Petitioner" / "For Respondent".
    metadata["counsel"] = _collect_unique(
        r"For\s+(?:Petitioner|Respondent|Appellant|Defendant)\s*[:.-]?\s*([^\n]{3,120})",
        full_text,
    )

    return metadata


def metadata_completeness_report(metadata: Dict) -> Dict:
    required_fields = [
        "case_number",
        "parties",
        "counsel",
        "coram",
        "reservation_date",
        "pronouncement_date",
        "outcome",
        "statutes",
        "precedents",
        "keywords",
    ]

    present = 0
    missing = []

    for field in required_fields:
        value = metadata.get(field)
        is_present = False
        if isinstance(value, list):
            is_present = len(value) > 0
        elif isinstance(value, str):
            is_present = bool(value.strip())
        else:
            is_present = value is not None

        if is_present:
            present += 1
        else:
            missing.append(field)

    score = round((present / len(required_fields)) * 100, 2)
    return {
        "score_percent": score,
        "present_fields": present,
        "total_fields": len(required_fields),
        "missing_fields": missing,
    }

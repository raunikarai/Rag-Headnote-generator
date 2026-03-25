from __future__ import annotations

import re
from typing import Dict


NEUTRALITY_REPLACEMENTS = {
    "clearly": "",
    "obviously": "",
    "undoubtedly": "",
    "baseless": "unsupported",
    "frivolous": "not sustainable",
}


def apply_neutral_tone(text: str) -> str:
    cleaned = text
    for src, target in NEUTRALITY_REPLACEMENTS.items():
        cleaned = re.sub(rf"\b{re.escape(src)}\b", target, cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def normalize_outcome(outcome_text: str) -> str:
    text = (outcome_text or "").lower()
    if "partly" in text and "allow" in text:
        return "Partly Allowed"
    if "dismiss" in text:
        return "Dismissed"
    if "allow" in text:
        return "Allowed"
    if "disposed" in text:
        return "Disposed Of"
    return (outcome_text or "").strip()


def post_process_structured_headnote(headnote: Dict) -> Dict:
    processed = dict(headnote)

    for field in [
        "issues_for_determination",
        "material_facts",
        "findings_and_ratio_decidendi",
        "bench_composition",
    ]:
        value = processed.get(field)
        if isinstance(value, str):
            processed[field] = apply_neutral_tone(value)

    processed["outcome"] = normalize_outcome(str(processed.get("outcome", "")))
    return processed

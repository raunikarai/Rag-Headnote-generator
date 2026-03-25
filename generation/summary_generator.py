from __future__ import annotations

from typing import Dict


def _join_text(section_text: str, fallback: str) -> str:
    if section_text and section_text.strip():
        return section_text.strip()
    return fallback


def build_irac_summary(headnote: Dict[str, str], metadata: Dict | None = None) -> Dict[str, Dict[str, str]]:
    metadata = metadata or {}

    issues = _join_text(headnote.get("Issues", ""), "Issues were not clearly identified.")
    facts = _join_text(headnote.get("Facts", ""), "Material facts were not clearly identified.")
    held = _join_text(headnote.get("Held", ""), "Final findings were not clearly identified.")

    statutes = metadata.get("statutes") or []
    if statutes:
        rule = "Applicable legal framework includes: " + "; ".join(statutes[:3])
    else:
        rule = "Applicable statutory provisions and legal principles are identified from the judgment context."

    explanation = (
        "The legal rule is interpreted in light of the extracted facts, cited authorities, and court reasoning."
    )

    irac = {
        "issue": issues,
        "rule": rule,
        "application": facts,
        "conclusion": held,
    }

    return {
        "irac": irac,
        "creac": {
            "conclusion_opening": held,
            "rule": rule,
            "explanation": explanation,
            "application": facts,
            "conclusion_final": held,
        },
    }

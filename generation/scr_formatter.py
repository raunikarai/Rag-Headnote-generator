from __future__ import annotations

from typing import Dict, List, Any


REQUIRED_FIELDS = [
    "bench_composition",
    "issues_for_determination",
    "material_facts",
    "statutory_provisions_and_principles",
    "findings_and_ratio_decidendi",
    "cited_authorities_and_precedents",
    "outcome",
]


def _line(label: str, value) -> str:
    if isinstance(value, list):
        value = "; ".join(value)
    value = str(value or "").strip()
    return f"{label}: {value if value else 'Not available'}"


def calculate_template_compliance_score(structured_headnote: Dict[str, Any]) -> Dict[str, Any]:
    field_scores = {}
    for field in REQUIRED_FIELDS:
        val = structured_headnote.get(field)
        # Score based on presence and minimum length (avoiding empty placeholders)
        if val and len(str(val)) > 10:
            field_scores[field] = 1.0
        elif val:
            field_scores[field] = 0.5
        else:
            field_scores[field] = 0.0

    total_fields = len(REQUIRED_FIELDS)
    sum_scores = sum(field_scores.values())
    overall_compliance = round((sum_scores / total_fields) * 100, 2) if total_fields else 100.0

    return {
        "overall_compliance_percent": overall_compliance,
        "detail": field_scores,
    }


def format_scr_style_headnote(structured_headnote: Dict, citation_report: Dict, metadata: Dict) -> Dict:
    lines = [
        _line("Bench Composition", structured_headnote.get("bench_composition") or metadata.get("coram")),
        _line("Issue(s) for Determination", structured_headnote.get("issues_for_determination")),
        _line("Material Facts", structured_headnote.get("material_facts")),
        _line("Statutory Provisions / Legal Principles", structured_headnote.get("statutory_provisions_and_principles")),
        _line("Findings and Ratio Decidendi", structured_headnote.get("findings_and_ratio_decidendi")),
        _line("Authorities / Precedents", structured_headnote.get("cited_authorities_and_precedents")),
        _line("Outcome", structured_headnote.get("outcome")),
    ]

    compliance = calculate_template_compliance_score(structured_headnote)

    return {
        "formatted_text": "\n\n".join(lines),
        "compliance_report": {
            "template_compliance_percent": compliance["overall_compliance_percent"],
            "citation_coverage_percent": citation_report.get('summary', {}).get('verification_coverage_percent', 0),
            "missing_fields": [f for f, s in compliance["detail"].items() if s == 0],
        }
    }

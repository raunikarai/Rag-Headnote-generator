from __future__ import annotations

import re
import os
from pathlib import Path
from typing import Dict, List, Set

# External knowledge source for authoritative Indian acts/statutes
_KNOWN_ACTS_PATH = Path("data/knowledge_base/indian_acts.txt")


def _load_known_acts() -> Set[str]:
    if not _KNOWN_ACTS_PATH.exists():
        # Default fallback subset if the file is not yet populated
        return {
            "indian penal code", "code of criminal procedure", "code of civil procedure",
            "constitution of india", "evidence act", "contract act", "transfer of property act",
            "limitation act", "specific relief act", "hindu marriage act", "negotiable instruments act",
            "arbitration and conciliation act", "companies act", "income tax act", "gst act",
        }
    try:
        with open(_KNOWN_ACTS_PATH, "r", encoding="utf-8") as f:
            return {line.strip().lower() for line in f if line.strip()}
    except Exception:
        return set()


KNOWN_ACTS = _load_known_acts()

STATUTE_PATTERN = re.compile(
    r"(Section\s+\d+[A-Za-z0-9()\/-]*\s+of\s+[A-Za-z][^\n,.]{2,120})",
    flags=re.IGNORECASE,
)
CASE_PATTERN = re.compile(
    r"([A-Z][A-Za-z0-9 .,&()'-]{1,90}\s+v(?:s\.?|ersus)\s+[A-Z][A-Za-z0-9 .,&()'-]{1,90})",
    flags=re.IGNORECASE,
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _dedupe(items: List[str]) -> List[str]:
    output = []
    seen = set()
    for item in items:
        key = item.lower()
        if key not in seen:
            output.append(item)
            seen.add(key)
    return output


def extract_citations(text: str) -> Dict[str, List[str]]:
    statutes = _dedupe([_normalize(m) for m in STATUTE_PATTERN.findall(text)])
    precedents = _dedupe([_normalize(m) for m in CASE_PATTERN.findall(text)])
    return {"statutes": statutes, "precedents": precedents}


def _verify_statute(citation: str) -> Dict:
    has_section = bool(re.search(r"\bSection\s+\d", citation, flags=re.IGNORECASE))
    found_known_act = False
    citation_lower = citation.lower()

    for act in KNOWN_ACTS:
        if act in citation_lower:
            found_known_act = True
            break

    verified = has_section and found_known_act
    return {
        "citation": citation,
        "verified": verified,
        "confidence": 0.95 if verified else (0.6 if has_section else 0.3),
        "reason": "Verified against authoritative statutes list" if verified else (
            "Pattern matched statute format but act not in registry" if has_section else "Incomplete statute format"
        ),
    }


def _verify_precedent(citation: str) -> Dict:
    has_versus = bool(re.search(r"\bv(?:s\.?|ersus)\b", citation, flags=re.IGNORECASE))
    party_count = len([p for p in re.split(r"\bv(?:s\.?|ersus)\b", citation, flags=re.IGNORECASE) if p.strip()])
    verified = has_versus and party_count == 2
    return {
        "citation": citation,
        "verified": verified,
        "confidence": 0.85 if verified else 0.35,
        "reason": "Pattern matched precedent format" if verified else "Malformed party/case structure",
    }


def verify_citations(text: str) -> Dict:
    extracted = extract_citations(text)
    statutes = [_verify_statute(c) for c in extracted["statutes"]]
    precedents = [_verify_precedent(c) for c in extracted["precedents"]]

    total = len(statutes) + len(precedents)
    verified_count = sum(1 for item in statutes + precedents if item["verified"])
    coverage = round((verified_count / total) * 100, 2) if total else 100.0

    return {
        "statutes": statutes,
        "precedents": precedents,
        "summary": {
            "total_citations": total,
            "verified_citations": verified_count,
            "verification_coverage_percent": coverage,
        },
    }

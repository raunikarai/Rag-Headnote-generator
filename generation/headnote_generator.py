# generation/headnote_generator.py

from __future__ import annotations

import re
from typing import Dict, List, Any, Optional
from generation.llm import generate_headnote as llm_generate_headnote


def _extract_statutes(text: str):
    return list(
        dict.fromkeys(
            re.findall(
                r"(Section\s+\d+[A-Za-z0-9()\/-]*\s+of\s+[^\n,.]{3,120})",
                text,
                flags=re.IGNORECASE,
            )
        )
    )


def _extract_precedents(text: str):
    return list(
        dict.fromkeys(
            re.findall(
                r"([A-Z][^\n]{2,100}\s+v(?:s\.?|ersus)\s+[^\n]{2,100})",
                text,
                flags=re.IGNORECASE,
            )
        )
    )

def build_headnote(retrieved_sections):
    """
    retrieved_sections = {
        "Facts": [ {text, page, section}, ... ],
        "Issues": [ ... ],
        "Held": [ ... ]
    }
    """
    parts = {}
    for section, chunks in retrieved_sections.items():
        combined = []
        for c in chunks:
            combined.append(f"(Page {c['page']}) {c['text']}")
        parts[section] = "\n\n".join(combined)

    return parts


def build_headnote_from_parts(parts):
    """
    Concatenate pre-processed section strings into a single headnote.
    """
    return "\n\n".join([f"{k}: {v}" for k, v in parts.items() if v])


def build_structured_headnote(retrieved_sections, metadata):
    legacy = build_headnote(retrieved_sections)

    combined_text = "\n".join(legacy.values())
    statutes = metadata.get("statutes") or _extract_statutes(combined_text)
    precedents = metadata.get("precedents") or _extract_precedents(combined_text)

    maxims = metadata.get("keywords", [])

    return {
        "issues_for_determination": legacy.get("Issues", ""),
        "material_facts": legacy.get("Facts", ""),
        "statutory_provisions_and_principles": statutes,
        "findings_and_ratio_decidendi": legacy.get("Held", ""),
        "cited_authorities_and_precedents": precedents,
        "bench_composition": metadata.get("coram", ""),
        "outcome": metadata.get("outcome", "") or legacy.get("Held", ""),
        "grouped_headnotes": {
            "by_statute": statutes,
            "by_issue": [legacy.get("Issues", "")],
            "by_maxim": maxims,
            "by_precedent": precedents,
        },
    }


def _prepare_context_for_llm(retrieved_sections: Dict[str, List[Dict]]) -> str:
    """
    Prepare combined context from retrieved chunks for LLM input.
    
    Args:
        retrieved_sections: Dictionary with 'Facts', 'Issues', 'Held' keys
        
    Returns:
        Cleaned and combined context string
    """
    context_parts = []
    
    for section_name, chunks in retrieved_sections.items():
        if not chunks:
            continue
            
        section_text = f"\n--- {section_name.upper()} ---\n"
        for idx, chunk in enumerate(chunks[:5], 1):  # Limit to top 5 chunks per section
            text = chunk.get("text", "").strip()
            # Clean up excess whitespace
            text = re.sub(r'\s+', ' ', text)
            if text and len(text) > 10:  # Skip very short chunks
                section_text += f"{text}\n\n"
        
        if section_text != f"\n--- {section_name.upper()} ---\n":
            context_parts.append(section_text)
    
    combined_context = "\n".join(context_parts)
    return combined_context


def build_headnote_with_llm(retrieved_sections: Dict[str, List[Dict]]) -> Dict[str, Any]:
    """
    Generate structured legal headnote using Gemini LLM.
    
    This function replaces rule-based generation with AI-powered analysis.
    
    Args:
        retrieved_sections: Dictionary containing retrieved chunks for each section
        
    Returns:
        Dictionary with keys: facts, issues, held, irac, creac
    """
    try:
        # Prepare context for LLM
        context = _prepare_context_for_llm(retrieved_sections)
        
        if not context.strip():
            print("[LLM] Warning: Empty context provided to LLM")
            return _get_empty_headnote_response()
        
        # Generate headnote using LLM
        llm_result = llm_generate_headnote(context)
        
        print("[LLM] Successfully generated structured headnote")
        return llm_result
        
    except Exception as e:
        print(f"[Headnote] Error generating headnote with LLM: {str(e)}")
        return _get_empty_headnote_response()


def build_headnote_hybrid(retrieved_sections: Dict[str, List[Dict]], metadata: Dict) -> Dict[str, Any]:
    """
    Generate headnote using both LLM (structured sections) and rule-based (citations).
    
    This combines AI-powered analysis with deterministic extraction of legal authorities.
    
    Args:
        retrieved_sections: Retrieved chunks for generation
        metadata: Metadata including extracted statutes and precedents
        
    Returns:
        Dictionary combining LLM output with citation extraction
    """
    try:
        # Generate base headnote with LLM
        llm_headnote = build_headnote_with_llm(retrieved_sections)
        
        # Extract statutes and precedents from retrieved text
        combined_text = _prepare_context_for_llm(retrieved_sections)
        statutes = metadata.get("statutes") or _extract_statutes(combined_text)
        precedents = metadata.get("precedents") or _extract_precedents(combined_text)
        
        # Enhance with structured metadata
        llm_headnote["citations"] = {
            "statutes": statutes,
            "precedents": precedents,
        }
        
        llm_headnote["metadata"] = {
            "coram": metadata.get("coram", ""),
            "outcome": metadata.get("outcome", ""),
            "keywords": metadata.get("keywords", []),
        }
        
        print("[Headnote] Generated hybrid headnote with LLM + citation extraction")
        return llm_headnote
        
    except Exception as e:
        print(f"[Headnote] Error in hybrid generation: {str(e)}")
        return _get_empty_headnote_response()


def _get_empty_headnote_response() -> Dict[str, Any]:
    """Return a safe empty response structure when generation fails."""
    return {
        "facts": [],
        "issues": [],
        "held": "Unable to generate holding - insufficient context",
        "irac": {
            "issue": "",
            "rule": "",
            "application": "",
            "conclusion": ""
        },
        "creac": {
            "conclusion": "",
            "rule": "",
            "explanation": "",
            "application": ""
        }
    }


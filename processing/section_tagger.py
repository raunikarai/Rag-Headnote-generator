from __future__ import annotations

from typing import List

import numpy as np


KEYWORDS = {
    "Issues": ["issue", "issues", "question for determination", "point for consideration"],
    "Held": [
        "we hold",
        "held that",
        "accordingly",
        "stands dismissed",
        "stands allowed",
        "appeal is allowed",
        "appeal is dismissed",
        "petition is allowed",
        "petition is dismissed",
        "disposed of",
        "therefore",
    ],
    "Facts": ["facts", "background", "brief facts", "factual matrix"],
}

LABEL_DESCRIPTORS = {
    "Facts": "Background facts, chronology of events, and factual matrix of the case",
    "Issues": "Questions of law and issues for determination by the court",
    "Held": "Findings, ratio decidendi, disposition and final court decision",
}

_semantic_model = None
_label_embeddings = None


def _keyword_tag(text: str) -> str:
    t = text.lower()
    for label, keys in KEYWORDS.items():
        if any(k in t for k in keys):
            return label
    return "Other"


def _get_semantic_model():
    global _semantic_model
    if _semantic_model is not None:
        return _semantic_model

    try:
        from sentence_transformers import SentenceTransformer

        _semantic_model = SentenceTransformer("all-MiniLM-L6-v2")
        return _semantic_model
    except Exception:
        return None


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def _semantic_tag(text: str) -> str:
    global _label_embeddings
    model = _get_semantic_model()
    if model is None:
        return "Other"

    if _label_embeddings is None:
        labels = list(LABEL_DESCRIPTORS.keys())
        descs = [LABEL_DESCRIPTORS[l] for l in labels]
        emb = model.encode(descs)
        _label_embeddings = dict(zip(labels, emb))

    text_emb = model.encode(text)

    scores = {
        label: _cosine_similarity(np.array(text_emb), np.array(label_emb))
        for label, label_emb in _label_embeddings.items()
    }
    best_label = max(scores, key=scores.get)
    return best_label if scores[best_label] >= 0.35 else "Other"


def tag_section(text: str) -> str:
    label = _keyword_tag(text)
    if label != "Other":
        return label
    return _semantic_tag(text)


def apply_section_tags(chunks: List[dict]) -> List[dict]:
    for chunk in chunks:
        chunk["section"] = tag_section(chunk.get("text", ""))
    return chunks

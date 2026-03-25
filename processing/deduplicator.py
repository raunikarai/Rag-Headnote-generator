# processing/deduplicator.py

from typing import List, Dict
import hashlib


def _text_hash(text: str) -> str:
    """Stable hash for deduping exact text."""
    return hashlib.md5(text.strip().encode("utf-8")).hexdigest()


def deduplicate_chunks(
    chunks: List[Dict],
    max_per_section: int = 3
) -> List[Dict]:
    """
    Deduplicate retrieved chunks by:
    1) Removing exact text duplicates
    2) Keeping only one chunk per page
    3) Capping total chunks per section

    Expected chunk format:
    {
        "text": str,
        "page": int,
        "section": str
    }
    """

    seen_texts = set()
    seen_pages = set()
    result = []

    for c in chunks:
        text = c.get("text", "").strip()
        page = c.get("page")

        if not text:
            continue

        h = _text_hash(text)

        # Rule 1: exact text dedup
        if h in seen_texts:
            continue

        # Rule 2: one chunk per page
        if page in seen_pages:
            continue

        seen_texts.add(h)
        seen_pages.add(page)
        result.append(c)

        # Rule 3: cap per section
        if len(result) >= max_per_section:
            break

    return result

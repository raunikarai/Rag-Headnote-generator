from __future__ import annotations

import re
from typing import List, Dict, Set
from database.kg_store import link_doc_to_entity, get_linked_entities
from processing.citation_verifier import extract_citations, KNOWN_ACTS

# Common Legal Maxims (for knowledge graph population)
LEGAL_MAXIMS = {
    "audi alteram partem", "caveat emptor", "de minimis non curat lex",
    "ex turpi causa non oritur actio", "ignorantia juris non excusat",
    "res ipsa loquitur", "stare decisis", "ubi jus ibi remedium",
    "volenti non fit injuria", "pacta sunt servanda"
}

def extract_and_link_entities(file_hash: str, text: str):
    """
    Extracts entities (Statutes, Maxims, Precedents) and links them to the Document in KG.
    """
    # 1. Citations
    citations = extract_citations(text)
    
    for s in citations["statutes"]:
        link_doc_to_entity(file_hash, s, "STATUTE", context="Extracted from judgment text.")
    
    for p in citations["precedents"]:
        link_doc_to_entity(file_hash, p, "PRECEDENT", context="Cited authority in judgment.")

    # 2. Maxims
    text_lower = text.lower()
    for m in LEGAL_MAXIMS:
        if m in text_lower:
            # Find snippet for context
            start = text_lower.find(m)
            snippet = text[max(0, start-50):min(len(text), start+len(m)+50)]
            link_doc_to_entity(file_hash, m.upper(), "MAXIM", context=f"...{snippet}...")

def enrich_retrieval_with_kg(file_hash: str, retrieved_chunks: List[Dict]) -> List[Dict]:
    """
    Enriches retrieved chunks with links to existing Knowledge Graph entities.
    """
    linked = get_linked_entities(file_hash)
    if not linked:
        return retrieved_chunks

    # Add entity metadata to chunks if they contain the entity
    for chunk in retrieved_chunks:
        chunk_text = chunk["text"].lower()
        chunk["kg_entities"] = []
        for entity in linked:
            if entity["name"].lower() in chunk_text:
                chunk["kg_entities"].append({
                    "name": entity["name"],
                    "type": entity["entity_type"]
                })
    
    return retrieved_chunks

from __future__ import annotations

import os
import urllib.parse
from typing import Dict, List, Optional, Any
from datetime import datetime

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    psycopg2 = None

DATABASE_URL = os.getenv("DATABASE_URL")

def _get_connection():
    if not DATABASE_URL or not DATABASE_URL.startswith(("postgresql://", "postgres://")):
        # Knowledge Graph requires a relational structure, defaulting to Postgres for this phase
        raise ValueError("Phase 4 Knowledge Graph requires a PostgreSQL backend.")
    
    try:
        url_parts = urllib.parse.urlparse(DATABASE_URL)
        if url_parts.password:
            encoded_password = urllib.parse.quote_plus(url_parts.password)
            safe_url = DATABASE_URL.replace(f":{url_parts.password}@", f":{encoded_password}@")
            return psycopg2.connect(safe_url)
        return psycopg2.connect(DATABASE_URL)
    except Exception:
        return psycopg2.connect(DATABASE_URL)

def init_kg_db():
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        
        # 1. Entities Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS kg_entities (
                id SERIAL PRIMARY KEY,
                name TEXT UNIQUE NOT NULL,
                entity_type TEXT NOT NULL, -- STATUTE, MAXIM, PRECEDENT, COURT
                metadata JSONB DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 2. Relations Table (Linking entities)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS kg_relations (
                id SERIAL PRIMARY KEY,
                source_id INTEGER REFERENCES kg_entities(id),
                target_id INTEGER REFERENCES kg_entities(id),
                relation_type TEXT NOT NULL, -- OVERRULED_BY, CITED_BY, INTERPRETS, FALLS_UNDER
                metadata JSONB DEFAULT '{}',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_id, target_id, relation_type)
            )
        """)

        # 3. Document-Entity Mapping (Linking judgments to graph nodes)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS kg_document_entities (
                id SERIAL PRIMARY KEY,
                file_hash TEXT NOT NULL,
                entity_id INTEGER REFERENCES kg_entities(id),
                context_snippet TEXT, -- snippet where entity was found
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(file_hash, entity_id)
            )
        """)
        
        conn.commit()
    finally:
        conn.close()

def upsert_entity(name: str, entity_type: str, metadata: Dict = None) -> int:
    conn = _get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO kg_entities (name, entity_type, metadata)
                VALUES (%s, %s, %s)
                ON CONFLICT (name) DO UPDATE SET
                    metadata = kg_entities.metadata || EXCLUDED.metadata
                RETURNING id
            """, (name, entity_type, psycopg2.extras.Json(metadata or {})))
            eid = cursor.fetchone()[0]
            conn.commit()
            return eid
    finally:
        conn.close()

def link_doc_to_entity(file_hash: str, entity_name: str, entity_type: str, context: str = ""):
    eid = upsert_entity(entity_name, entity_type)
    conn = _get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                INSERT INTO kg_document_entities (file_hash, entity_id, context_snippet)
                VALUES (%s, %s, %s)
                ON CONFLICT (file_hash, entity_id) DO NOTHING
            """, (file_hash, eid, context))
            conn.commit()
    finally:
        conn.close()

def get_linked_entities(file_hash: str) -> List[Dict]:
    conn = _get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT e.name, e.entity_type, de.context_snippet
                FROM kg_entities e
                JOIN kg_document_entities de ON e.id = de.entity_id
                WHERE de.file_hash = %s
            """, (file_hash,))
            return cursor.fetchall()
    finally:
        conn.close()

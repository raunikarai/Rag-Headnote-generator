from __future__ import annotations

import os
import sqlite3
import urllib.parse
from datetime import datetime
from typing import Dict, List, Optional, Any

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    psycopg2 = None

DATABASE_URL = os.getenv("DATABASE_URL")

def _get_connection():
    if not DATABASE_URL:
        # Fallback to sqlite for local dev if no DB_URL
        os.makedirs("data/db", exist_ok=True)
        return sqlite3.connect("data/db/qa_audit.db")

    if DATABASE_URL.startswith(("postgresql://", "postgres://")):
        if psycopg2 is None:
            raise ImportError("psycopg2-binary is required for PostgreSQL support.")
        
        # Handle password encoding for special characters like '@'
        try:
            url_parts = urllib.parse.urlparse(DATABASE_URL)
            if url_parts.password:
                encoded_password = urllib.parse.quote_plus(url_parts.password)
                safe_url = DATABASE_URL.replace(f":{url_parts.password}@", f":{encoded_password}@")
                return psycopg2.connect(safe_url)
            return psycopg2.connect(DATABASE_URL)
        except Exception:
            return psycopg2.connect(DATABASE_URL)
    
    return sqlite3.connect(DATABASE_URL)

def init_qa_db():
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        
        # Table for storing generated headnotes pending review or completed
        # headnote_json stores the full structured response
        if DATABASE_URL and DATABASE_URL.startswith("postgre"):
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS headnote_reviews (
                    id SERIAL PRIMARY KEY,
                    file_hash TEXT UNIQUE NOT NULL,
                    file_name TEXT NOT NULL,
                    headnote_json JSONB NOT NULL,
                    status TEXT DEFAULT 'pending_review', -- pending_review, approved, rejected, revision_needed
                    reviewer_id TEXT,
                    reviewer_notes TEXT,
                    is_sampled BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Audit log for every action taken
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS qa_audit_logs (
                    id SERIAL PRIMARY KEY,
                    headnote_id INTEGER REFERENCES headnote_reviews(id),
                    user_id TEXT NOT NULL,
                    action TEXT NOT NULL, -- create, assign, approve, reject, comment
                    prev_status TEXT,
                    new_status TEXT,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS headnote_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_hash TEXT UNIQUE NOT NULL,
                    file_name TEXT NOT NULL,
                    headnote_json TEXT NOT NULL,
                    status TEXT DEFAULT 'pending_review',
                    reviewer_id TEXT,
                    reviewer_notes TEXT,
                    is_sampled BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS qa_audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    headnote_id INTEGER,
                    user_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    prev_status TEXT,
                    new_status TEXT,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(headnote_id) REFERENCES headnote_reviews(id)
                )
            """)
        conn.commit()
    finally:
        conn.close()

def save_for_review(file_hash: str, file_name: str, headnote_data: Dict, is_sampled: bool = False):
    import json
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        h_json = json.dumps(headnote_data)
        
        if DATABASE_URL and DATABASE_URL.startswith("postgre"):
            cursor.execute("""
                INSERT INTO headnote_reviews (file_hash, file_name, headnote_json, is_sampled)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (file_hash) DO UPDATE SET
                    headnote_json = EXCLUDED.headnote_json,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """, (file_hash, file_name, h_json, is_sampled))
            hid = cursor.fetchone()[0]
        else:
            cursor.execute("""
                INSERT OR REPLACE INTO headnote_reviews (file_hash, file_name, headnote_json, is_sampled, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (file_hash, file_name, h_json, is_sampled))
            hid = cursor.lastrowid
        
        conn.commit()
        return hid
    finally:
        conn.close()

def get_headnote_by_id(qa_id: int) -> Optional[Dict[str, Any]]:
    import json
    conn = _get_connection()
    try:
        if DATABASE_URL and DATABASE_URL.startswith("postgre"):
            if psycopg2:
                # Use RealDictCursor if available for cleaner dict access
                with conn.cursor(cursor_factory=RealDictCursor) as dict_cur:
                    dict_cur.execute("SELECT id, file_hash, file_name, headnote_json, status FROM headnote_reviews WHERE id=%s", (qa_id,))
                    row = dict_cur.fetchone()
                    if row:
                        return dict(row)
            else:
                cursor = conn.cursor()
                cursor.execute("SELECT id, file_hash, file_name, headnote_json, status FROM headnote_reviews WHERE id=%s", (qa_id,))
                row = cursor.fetchone()
                if row:
                    return {"id": row[0], "file_hash": row[1], "file_name": row[2], "headnote_json": row[3], "status": row[4]}
        else:
            cursor = conn.cursor()
            cursor.execute("SELECT id, file_hash, file_name, headnote_json, status FROM headnote_reviews WHERE id=?", (qa_id,))
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "file_hash": row[1],
                    "file_name": row[2],
                    "headnote_json": json.loads(row[3]) if isinstance(row[3], str) else row[3],
                    "status": row[4]
                }
        return None
    finally:
        conn.close()

def log_qa_action(headnote_id: int, user_id: str, action: str, prev_status: str = None, new_status: str = None, details: str = None):
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        if DATABASE_URL and DATABASE_URL.startswith("postgre"):
            cursor.execute("""
                INSERT INTO qa_audit_logs (headnote_id, user_id, action, prev_status, new_status, details)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (headnote_id, user_id, action, prev_status, new_status, details))
        else:
            cursor.execute("""
                INSERT INTO qa_audit_logs (headnote_id, user_id, action, prev_status, new_status, details)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (headnote_id, user_id, action, prev_status, new_status, details))
        conn.commit()
    finally:
        conn.close()

def list_documents(limit: int = 50, offset: int = 0) -> List[Dict[str, Any]]:
    """List all processed documents with basic metadata."""
    import json
    conn = _get_connection()
    try:
        if DATABASE_URL and DATABASE_URL.startswith("postgre"):
            if psycopg2:
                with conn.cursor(cursor_factory=RealDictCursor) as dict_cur:
                    dict_cur.execute("""
                        SELECT id, file_name, status, created_at, updated_at
                        FROM headnote_reviews
                        ORDER BY created_at DESC
                        LIMIT %s OFFSET %s
                    """, (limit, offset))
                    rows = dict_cur.fetchall()
                    return [dict(row) for row in rows]
            else:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT id, file_name, status, created_at, updated_at
                    FROM headnote_reviews
                    ORDER BY created_at DESC
                    LIMIT %s OFFSET %s
                """, (limit, offset))
                rows = cursor.fetchall()
                return [
                    {
                        "id": row[0],
                        "file_name": row[1],
                        "status": row[2],
                        "created_at": row[3],
                        "updated_at": row[4],
                    }
                    for row in rows
                ]
        else:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, file_name, status, created_at, updated_at
                FROM headnote_reviews
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))
            rows = cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "file_name": row[1],
                    "status": row[2],
                    "created_at": row[3],
                    "updated_at": row[4],
                }
                for row in rows
            ]
    finally:
        conn.close()

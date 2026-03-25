from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import urllib.parse
from pathlib import Path
from typing import Dict

import pdfplumber
from docx import Document

try:
    import psycopg2
except Exception:  # pragma: no cover
    psycopg2 = None

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx"}
MAX_FILE_SIZE_BYTES = 30 * 1024 * 1024
HASH_STORE_PATH = Path("data/extracted_text/processed_file_hashes.json")
HASH_DB_PATH = Path("data/extracted_text/processed_file_hashes.db")
# Using DATABASE_URL to determine the backend (postgres:// or postgresql:// vs sqlite)
DATABASE_URL = os.getenv("DATABASE_URL")


def _compute_sha256(file_path: str) -> str:
    digest = hashlib.sha256()
    with open(file_path, "rb") as handle:
        while True:
            chunk = handle.read(8192)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _load_hash_store() -> Dict[str, str]:
    if not HASH_STORE_PATH.exists():
        return {}

    try:
        with open(HASH_STORE_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:
        return {}


def _save_hash_store(store: Dict[str, str]) -> None:
    HASH_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(HASH_STORE_PATH, "w", encoding="utf-8") as handle:
        json.dump(store, handle, indent=2)


def _get_sqlite_connection() -> sqlite3.Connection:
    HASH_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(HASH_DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS processed_files (
            file_hash TEXT PRIMARY KEY,
            file_name TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    return conn


def _get_postgres_connection():
    if psycopg2 is None:
        raise ValueError(
            "Postgres backend selected but psycopg2 is not installed. Install psycopg2-binary."
        )
    if not DATABASE_URL:
        raise ValueError(
            "Postgres backend selected but DATABASE_URL is not set."
        )

    # Automatically handle special characters (like '@' in your password)
    # by parsing and re-encoding the URL properly.
    if DATABASE_URL.startswith(("postgresql://", "postgres://")):
        try:
            url_parts = urllib.parse.urlparse(DATABASE_URL)
            if url_parts.password:
                encoded_password = urllib.parse.quote_plus(url_parts.password)
                safe_url = DATABASE_URL.replace(f":{url_parts.password}@", f":{encoded_password}@")
                conn = psycopg2.connect(safe_url)
            else:
                conn = psycopg2.connect(DATABASE_URL)
        except Exception:
            # Fallback to direct connection if parsing fails
            conn = psycopg2.connect(DATABASE_URL)
    else:
        conn = psycopg2.connect(DATABASE_URL)

    with conn.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS processed_files (
                file_hash TEXT PRIMARY KEY,
                file_name TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        )
    conn.commit()
    return conn


def _backend() -> str:
    if not DATABASE_URL:
        return "sqlite"
    if DATABASE_URL.startswith(("postgresql://", "postgres://")):
        return "postgres"
    return "sqlite"


def _get_db_connection():
    if _backend() == "postgres":
        return _get_postgres_connection()
    return _get_sqlite_connection()


def _migrate_legacy_json_if_needed() -> None:
    # One-time best-effort migration from old JSON storage to DB backend.
    legacy_store = _load_hash_store()
    if not legacy_store:
        return

    conn = _get_db_connection()
    try:
        if _backend() == "postgres":
            with conn.cursor() as cursor:
                for file_hash, file_name in legacy_store.items():
                    cursor.execute(
                        """
                        INSERT INTO processed_files (file_hash, file_name)
                        VALUES (%s, %s)
                        ON CONFLICT (file_hash) DO NOTHING
                        """,
                        (file_hash, file_name),
                    )
        else:
            for file_hash, file_name in legacy_store.items():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO processed_files (file_hash, file_name)
                    VALUES (?, ?)
                    """,
                    (file_hash, file_name),
                )
        conn.commit()

        # Keep an audit copy once migrated, then clear active JSON store.
        backup_path = HASH_STORE_PATH.with_suffix(".migrated.json")
        if not backup_path.exists():
            with open(backup_path, "w", encoding="utf-8") as handle:
                json.dump(legacy_store, handle, indent=2)
        HASH_STORE_PATH.unlink(missing_ok=True)
    finally:
        conn.close()


def _get_registered_file_name(file_hash: str) -> str | None:
    _migrate_legacy_json_if_needed()
    conn = _get_db_connection()
    try:
        if _backend() == "postgres":
            with conn.cursor() as cursor:
                cursor.execute(
                    "SELECT file_name FROM processed_files WHERE file_hash = %s",
                    (file_hash,),
                )
                row = cursor.fetchone()
        else:
            row = conn.execute(
                "SELECT file_name FROM processed_files WHERE file_hash = ?",
                (file_hash,),
            ).fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def _validate_readable(file_path: str, ext: str) -> None:
    if ext == ".pdf":
        with pdfplumber.open(file_path) as pdf:
            _ = len(pdf.pages)
        return

    if ext == ".docx":
        _ = Document(file_path)
        return

    if ext == ".doc":
        # Legacy doc integrity is validated during parsing with antiword.
        return


def validate_and_fingerprint_file(file_name: str, file_path: str) -> Dict[str, str]:
    ext = Path(file_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF, DOC, and DOCX files are supported.")

    file_size = os.path.getsize(file_path)
    if file_size <= 0:
        raise ValueError("Uploaded file is empty.")
    if file_size > MAX_FILE_SIZE_BYTES:
        raise ValueError("File is too large. Maximum allowed size is 30MB.")

    _validate_readable(file_path, ext)

    file_hash = _compute_sha256(file_path)
    existing_file_name = _get_registered_file_name(file_hash)
    if existing_file_name:
        raise ValueError(
            f"Duplicate file detected. Already processed as: {existing_file_name}"
        )

    return {"sha256": file_hash, "extension": ext, "size_bytes": str(file_size)}


def register_processed_file(file_hash: str, file_name: str) -> None:
    _migrate_legacy_json_if_needed()
    conn = _get_db_connection()
    try:
        if _backend() == "postgres":
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO processed_files (file_hash, file_name)
                    VALUES (%s, %s)
                    ON CONFLICT (file_hash) DO NOTHING
                    """,
                    (file_hash, file_name),
                )
        else:
            conn.execute(
                """
                INSERT OR IGNORE INTO processed_files (file_hash, file_name)
                VALUES (?, ?)
                """,
                (file_hash, file_name),
            )
        conn.commit()
    finally:
        conn.close()

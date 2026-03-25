from __future__ import annotations

import random
import os
from typing import Dict
from database.qa_store import save_for_review, log_qa_action

# Configuration: default sampling rate is 20% (MHC requirement)
SAMPLING_RATE = float(os.getenv("QA_SAMPLING_RATE", "0.20"))

def process_qa_workflow(file_hash: str, file_name: str, payload: Dict, user_id: str):
    """
    Determines if a headnote should be sampled for QA and persists it.
    """
    is_sampled = random.random() < SAMPLING_RATE
    
    # Save to review table
    hid = save_for_review(file_hash, file_name, payload, is_sampled)
    
    # Audit log the creation
    log_qa_action(
        headnote_id=hid,
        user_id=user_id,
        action="CREATION",
        new_status="PENDING_REVIEW",
        details=f"File: {file_name} sampled as: {is_sampled}"
    )
    
    return {
        "qa_id": hid,
        "is_sampled_for_mandatory_qa": is_sampled
    }

def update_review_status(qa_id: int, user_id: str, new_status: str, notes: str = None):
    # This will be called from API endpoints to approve/reject
    from database.qa_store import _get_connection
    conn = _get_connection()
    try:
        cursor = conn.cursor()
        
        # Get prev status for audit
        if hasattr(cursor, "execute"):
            if "psycopg2" in str(type(conn)).lower():
                cursor.execute("SELECT status FROM headnote_reviews WHERE id=%s", (qa_id,))
                row = cursor.fetchone()
                if not row: return False
                prev_status = row[0]
                cursor.execute("""
                    UPDATE headnote_reviews 
                    SET status=%s, reviewer_id=%s, reviewer_notes=%s, updated_at=CURRENT_TIMESTAMP
                    WHERE id=%s
                """, (new_status, user_id, notes, qa_id))
            else:
                cursor.execute("SELECT status FROM headnote_reviews WHERE id=?", (qa_id,))
                row = cursor.fetchone()
                if not row: return False
                prev_status = row[0]
                cursor.execute("""
                    UPDATE headnote_reviews 
                    SET status=?, reviewer_id=?, reviewer_notes=?, updated_at=CURRENT_TIMESTAMP
                    WHERE id=?
                """, (new_status, user_id, notes, qa_id))
            
            conn.commit()
            
            log_qa_action(
                headnote_id=qa_id,
                user_id=user_id,
                action="MANUAL_REVIEW",
                prev_status=prev_status,
                new_status=new_status,
                details=f"Reviewer notes: {notes}"
            )
            return True
    finally:
        conn.close()
    return False

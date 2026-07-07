import os
import sqlite3
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "claim_checker.db")

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            input_url TEXT,
            input_text TEXT,
            language TEXT,
            status TEXT,
            transcription TEXT,
            error_message TEXT,
            created_at TEXT
        )
    """)
    
    # Create claims table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS claims (
            id TEXT PRIMARY KEY,
            session_id TEXT,
            claim_text TEXT,
            speaker TEXT,
            veracity TEXT,
            explanation TEXT,
            evidence_sources TEXT,
            confidence_score INTEGER DEFAULT 0,
            created_at TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE
        )
    """)
    
    try:
        cursor.execute("ALTER TABLE sessions ADD COLUMN error_message TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE claims ADD COLUMN confidence_score INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass
    
    conn.commit()
    conn.close()

def create_session(session_id: str, input_url: str = "", input_text: str = "", language: str = "auto"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (id, input_url, input_text, language, status, transcription, error_message, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (session_id, input_url, input_text, language, "pending", "", None, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

def update_session(session_id: str, status: str = None, transcription: str = None, error_message: str = None):
    conn = get_db_connection()
    cursor = conn.cursor()
    updates = []
    params = []
    if status is not None:
        updates.append("status = ?")
        params.append(status)
    if transcription is not None:
        updates.append("transcription = ?")
        params.append(transcription)
    if error_message is not None:
        updates.append("error_message = ?")
        params.append(error_message)
        
    if updates:
        query = f"UPDATE sessions SET {', '.join(updates)} WHERE id = ?"
        params.append(session_id)
        cursor.execute(query, tuple(params))
    conn.commit()
    conn.close()

def add_claim(claim_id: str, session_id: str, claim_text: str, speaker: str, veracity: str, explanation: str, evidence_sources: list, confidence_score: int = 0):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO claims (id, session_id, claim_text, speaker, veracity, explanation, evidence_sources, confidence_score, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (claim_id, session_id, claim_text, speaker, veracity, explanation, json.dumps(evidence_sources), confidence_score, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

def get_session(session_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    row = cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    if not row:
        conn.close()
        return None
    session = dict(row)
    
    # Get claims
    claims_rows = cursor.execute("SELECT * FROM claims WHERE session_id = ?", (session_id,)).fetchall()
    claims = []
    for r in claims_rows:
        claim = dict(r)
        claim["evidence_sources"] = json.loads(claim["evidence_sources"])
        claims.append(claim)
    
    session["claims"] = claims
    conn.close()
    return session

def get_all_sessions():
    conn = get_db_connection()
    cursor = conn.cursor()
    rows = cursor.execute("SELECT * FROM sessions ORDER BY created_at DESC").fetchall()
    sessions = [dict(r) for r in rows]
    conn.close()
    return sessions

import os
import sqlite3
import json
from typing import Dict, Any, Optional, List

DB_NAME = "resume_parser.db"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, DB_NAME)

def get_db_connection() -> sqlite3.Connection:
    """Establish and return a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """
    Initialize the SQLite database and create the candidates table if it does not exist.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS candidates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            education TEXT,
            skills TEXT,
            experience TEXT,
            projects TEXT,
            certifications TEXT,
            resume_filename TEXT,
            job_description TEXT,
            match_score INTEGER,
            matched_skills TEXT,
            missing_skills TEXT,
            recommendation TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def _serialize_field(val: Any) -> str:
    """Helper to cleanly serialize list or dict fields to JSON strings."""
    if val is None:
        return "[]"
    if isinstance(val, (list, dict)):
        return json.dumps(val)
    return str(val)

def _deserialize_field(val: Any) -> Any:
    """Helper to deserialize JSON strings back to Python objects."""
    if not val:
        return []
    if isinstance(val, (list, dict)):
        return val
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return [val] if val else []

def save_candidate_analysis(
    parsed_data: Dict[str, Any],
    match_result: Optional[Dict[str, Any]],
    resume_filename: str,
    job_description: str
) -> int:
    """
    Save the candidate's parsed resume and matching results into SQLite database.
    Never stores API keys or sensitive secrets.
    """
    if not parsed_data:
        parsed_data = {}
    if not match_result:
        match_result = {}

    name = parsed_data.get("name", "")
    email = parsed_data.get("email", "")
    phone = parsed_data.get("phone", "")
    education = _serialize_field(parsed_data.get("education", []))
    skills = _serialize_field(parsed_data.get("skills", []))
    experience = _serialize_field(parsed_data.get("experience", []))
    projects = _serialize_field(parsed_data.get("projects", []))
    certifications = _serialize_field(parsed_data.get("certifications", []))

    match_score = int(match_result.get("overall_score", 0))
    matched_skills = _serialize_field(match_result.get("matched_skills", []))
    missing_skills = _serialize_field(match_result.get("missing_skills", []))
    recommendation = match_result.get("recommendation", "")

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO candidates (
            name,
            email,
            phone,
            education,
            skills,
            experience,
            projects,
            certifications,
            resume_filename,
            job_description,
            match_score,
            matched_skills,
            missing_skills,
            recommendation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        name,
        email,
        phone,
        education,
        skills,
        experience,
        projects,
        certifications,
        resume_filename,
        job_description,
        match_score,
        matched_skills,
        missing_skills,
        recommendation
    ))
    conn.commit()
    inserted_id = cursor.lastrowid
    conn.close()
    return inserted_id

def get_all_candidates() -> List[Dict[str, Any]]:
    """Retrieve all candidate analyses ordered by newest first."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            id,
            name,
            email,
            phone,
            resume_filename,
            job_description,
            match_score,
            created_at,
            matched_skills,
            missing_skills,
            recommendation
        FROM candidates
        ORDER BY created_at DESC, id DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    results = []
    for r in rows:
        d = dict(r)
        # Extract a short job title from the job_description
        jd = (d.get("job_description") or "").strip()
        first_line = jd.splitlines()[0] if jd else "Target Role"
        d["job_title"] = first_line[:60] if len(first_line) > 60 else first_line
        results.append(d)
    return results

def get_candidate_by_id(candidate_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve full candidate analysis details by ID with deserialized JSON lists."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None

    data = dict(row)
    data["education"] = _deserialize_field(data.get("education"))
    data["skills"] = _deserialize_field(data.get("skills"))
    data["experience"] = _deserialize_field(data.get("experience"))
    data["projects"] = _deserialize_field(data.get("projects"))
    data["certifications"] = _deserialize_field(data.get("certifications"))
    data["matched_skills"] = _deserialize_field(data.get("matched_skills"))
    data["missing_skills"] = _deserialize_field(data.get("missing_skills"))

    # Extract clean job title
    jd = (data.get("job_description") or "").strip()
    first_line = jd.splitlines()[0] if jd else "Target Role"
    data["job_title"] = first_line[:60] if len(first_line) > 60 else first_line

    return data

def delete_candidate(candidate_id: int) -> bool:
    """Delete a candidate record by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
    conn.commit()
    rows_affected = cursor.rowcount
    conn.close()
    return rows_affected > 0

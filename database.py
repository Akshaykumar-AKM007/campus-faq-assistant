import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DB_PATH = Path(__file__).parent / "campus_faq.db"

CATEGORIES = [
    "Admissions",
    "Academics",
    "Examination",
    "Library",
    "Placement",
    "Facilities",
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the campus_faq.db database and faq table if they do not exist."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS faq (
                faq_id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL UNIQUE,
                answer TEXT NOT NULL,
                category TEXT NOT NULL,
                last_updated TEXT NOT NULL
            )
            """
        )
        conn.commit()


def add_faq(question: str, answer: str, category: str) -> Tuple[bool, str]:
    """Validate and insert a new FAQ record."""
    clean_q = question.strip()
    clean_a = answer.strip()
    clean_cat = category.strip()

    if not clean_q or len(clean_q) < 5:
        return False, "Question must be at least 5 characters long."
    if not clean_a or len(clean_a) < 5:
        return False, "Approved answer must be at least 5 characters long."
    if clean_cat not in CATEGORIES:
        return False, f"Invalid category. Choose from: {', '.join(CATEGORIES)}."

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO faq (question, answer, category, last_updated)
                VALUES (?, ?, ?, ?)
                """,
                (clean_q, clean_a, clean_cat, timestamp),
            )
            conn.commit()
        return True, "FAQ record added successfully."
    except sqlite3.IntegrityError:
        return False, "An FAQ with this exact question already exists."
    except sqlite3.Error as exc:
        return False, f"Database error: {exc}"


def get_all_faqs(category: Optional[str] = None) -> List[Dict]:
    """Retrieve all FAQs, optionally filtered by category."""
    with get_connection() as conn:
        if category and category != "All":
            rows = conn.execute(
                """
                SELECT faq_id, question, answer, category, last_updated
                FROM faq
                WHERE category = ?
                ORDER BY faq_id ASC
                """,
                (category,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT faq_id, question, answer, category, last_updated
                FROM faq
                ORDER BY faq_id ASC
                """
            ).fetchall()
    return [dict(row) for row in rows]


def delete_faq(faq_id: int) -> Tuple[bool, str]:
    """Delete an FAQ by ID."""
    try:
        with get_connection() as conn:
            cursor = conn.execute("DELETE FROM faq WHERE faq_id = ?", (faq_id,))
            conn.commit()
            if cursor.rowcount == 0:
                return False, f"No FAQ found with ID {faq_id}."
        return True, f"FAQ #{faq_id} deleted."
    except sqlite3.Error as exc:
        return False, f"Database error: {exc}"


def get_faq_count() -> int:
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS total FROM faq").fetchone()
    return int(row["total"]) if row else 0
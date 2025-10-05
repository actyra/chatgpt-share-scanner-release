"""
GUID Testing and Tracking Utilities

This module provides reusable functions for:
- Generating synthetic GUID-formatted strings (random test patterns)
- Tracking tested GUID patterns in a SQLite database
- Querying GUID test statistics

Note: These are randomly generated GUID-formatted strings (synthetic/test GUIDs),
not actual GUIDs. They're used to test which patterns correspond to real resources.
"""

import random
import sqlite3
import os
from datetime import datetime
from typing import Dict, Any, Set


def generate_random_guid() -> str:
    """
    Generate a synthetic GUID-formatted string following UUID v4 pattern.

    This is NOT creating a real GUID - it's generating a random string that
    matches the UUID v4 format for testing purposes.
    """
    # UUID v4 format: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx
    # where x is any hex digit and y is one of 8, 9, A, or B

    hex_chars = '0123456789abcdef'

    # Generate random hex for each section
    section1 = ''.join(random.choice(hex_chars) for _ in range(8))
    section2 = ''.join(random.choice(hex_chars) for _ in range(4))

    # Section 3 starts with '4' for UUID v4
    section3 = '4' + ''.join(random.choice(hex_chars) for _ in range(3))

    # Section 4 starts with 8, 9, a, or b
    section4 = random.choice('89ab') + ''.join(random.choice(hex_chars) for _ in range(3))

    section5 = ''.join(random.choice(hex_chars) for _ in range(12))

    return f"{section1}-{section2}-{section3}-{section4}-{section5}"


def generate_uuid8_guid() -> str:
    """
    Generate a synthetic GUID-formatted string following UUID v8 pattern.

    UUID v8 (custom format) as discovered in ChatGPT share links:
    - Section 3 starts with '8' (version 8)
    - Section 4 starts with 8, 9, a, or b (RFC 4122 variant)
    - All other sections are random hex

    This matches the pattern found in ChatGPT's share URLs.
    """
    hex_chars = '0123456789abcdef'

    # Generate random hex for each section
    section1 = ''.join(random.choice(hex_chars) for _ in range(8))
    section2 = ''.join(random.choice(hex_chars) for _ in range(4))

    # Section 3 starts with '8' for UUID v8
    section3 = '8' + ''.join(random.choice(hex_chars) for _ in range(3))

    # Section 4 starts with 8, 9, a, or b (RFC 4122 variant)
    section4 = random.choice('89ab') + ''.join(random.choice(hex_chars) for _ in range(3))

    section5 = ''.join(random.choice(hex_chars) for _ in range(12))

    return f"{section1}-{section2}-{section3}-{section4}-{section5}"


def generate_random_guid_simple() -> str:
    """
    Generate a fully random GUID-formatted string (no version constraints).

    This is NOT creating a real GUID - it's a random hex string in GUID format.
    """
    hex_chars = '0123456789abcdef'

    section1 = ''.join(random.choice(hex_chars) for _ in range(8))
    section2 = ''.join(random.choice(hex_chars) for _ in range(4))
    section3 = ''.join(random.choice(hex_chars) for _ in range(4))
    section4 = ''.join(random.choice(hex_chars) for _ in range(4))
    section5 = ''.join(random.choice(hex_chars) for _ in range(12))

    return f"{section1}-{section2}-{section3}-{section4}-{section5}"


def init_guid_database(db_path: str = "tested_guids.db") -> sqlite3.Connection:
    """Initialize database for tracking all tested GUIDs."""
    dir_path = os.path.dirname(db_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tested_guids (
            guid TEXT PRIMARY KEY,
            status_code INTEGER,
            is_hit INTEGER,
            tested_at TEXT,
            pattern TEXT
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_tested_at ON tested_guids(tested_at)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_is_hit ON tested_guids(is_hit)
    """)

    conn.commit()
    return conn


def save_tested_guid(conn: sqlite3.Connection, guid: str, status_code: int, pattern: str):
    """Save a tested GUID to the database."""
    cursor = conn.cursor()
    is_hit = 1 if status_code == 200 else 0
    tested_at = datetime.utcnow().isoformat()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO tested_guids (guid, status_code, is_hit, tested_at, pattern)
            VALUES (?, ?, ?, ?, ?)
        """, (guid, status_code, is_hit, tested_at, pattern))
        conn.commit()
    except Exception as e:
        print(f"[guid_utils] ERROR saving GUID {guid}: {e}")


def load_tested_guids(db_path: str = "tested_guids.db") -> Set[str]:
    """Load all previously tested GUIDs from database."""
    if not os.path.exists(db_path):
        return set()

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT guid FROM tested_guids")
        guids = set(row[0] for row in cursor.fetchall())
        conn.close()
        return guids
    except Exception as e:
        print(f"[guid_utils] ERROR loading tested GUIDs: {e}")
        return set()


def get_guid_stats(db_path: str = "tested_guids.db") -> Dict[str, Any]:
    """Get statistics from tested GUIDs database."""
    if not os.path.exists(db_path):
        return {"total": 0, "hits": 0, "misses": 0, "hit_rate": 0.0}

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM tested_guids")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM tested_guids WHERE is_hit = 1")
        hits = cursor.fetchone()[0]

        misses = total - hits
        hit_rate = hits / total if total > 0 else 0.0

        cursor.execute("SELECT MIN(tested_at), MAX(tested_at) FROM tested_guids")
        first_test, last_test = cursor.fetchone()

        conn.close()

        return {
            "total": total,
            "hits": hits,
            "misses": misses,
            "hit_rate": hit_rate,
            "first_test": first_test,
            "last_test": last_test
        }
    except Exception as e:
        print(f"[guid_utils] ERROR getting stats: {e}")
        return {"total": 0, "hits": 0, "misses": 0, "hit_rate": 0.0}


def get_hits_from_db(db_path: str = "tested_guids.db") -> list:
    """Get all GUIDs that returned a hit (status 200)."""
    if not os.path.exists(db_path):
        return []

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT guid, tested_at FROM tested_guids WHERE is_hit = 1 ORDER BY tested_at DESC")
        hits = cursor.fetchall()
        conn.close()
        return hits
    except Exception as e:
        print(f"[guid_utils] ERROR getting hits: {e}")
        return []


def search_guid(db_path: str, guid_pattern: str) -> list:
    """Search for GUIDs matching a pattern in the database."""
    if not os.path.exists(db_path):
        return []

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT guid, status_code, is_hit, tested_at, pattern
            FROM tested_guids
            WHERE guid LIKE ?
            ORDER BY tested_at DESC
        """, (f"%{guid_pattern}%",))
        results = cursor.fetchall()
        conn.close()
        return results
    except Exception as e:
        print(f"[guid_utils] ERROR searching GUIDs: {e}")
        return []

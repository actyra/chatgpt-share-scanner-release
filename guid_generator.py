#!/usr/bin/env python3
"""
Standalone Synthetic GUID Generator

Generates synthetic GUID-formatted strings and stores them in a database.
No URL testing - just pure GUID pattern generation and storage.
"""

import argparse
import json
import sqlite3
import sys
from datetime import datetime
from typing import Dict, Any

from guid_utils import (
    generate_random_guid,
    generate_random_guid_simple
)


def init_guid_storage(db_path: str = "generated_guids.db") -> sqlite3.Connection:
    """Initialize database for storing generated GUIDs."""
    import os
    dir_path = os.path.dirname(db_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS generated_guids (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guid TEXT UNIQUE NOT NULL,
            pattern_type TEXT,
            generated_at TEXT,
            batch_id TEXT
        )
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_guid ON generated_guids(guid)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_pattern ON generated_guids(pattern_type)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_batch ON generated_guids(batch_id)
    """)

    conn.commit()
    return conn


def save_guid(conn: sqlite3.Connection, guid: str, pattern_type: str, batch_id: str = None):
    """Save a generated GUID to database."""
    cursor = conn.cursor()
    generated_at = datetime.utcnow().isoformat()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO generated_guids (guid, pattern_type, generated_at, batch_id)
            VALUES (?, ?, ?, ?)
        """, (guid, pattern_type, generated_at, batch_id))
        conn.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"[db] ERROR saving GUID: {e}", file=sys.stderr)
        return False


def get_stats(db_path: str = "generated_guids.db") -> Dict[str, Any]:
    """Get statistics from GUID database."""
    import os
    if not os.path.exists(db_path):
        return {"total": 0, "by_pattern": {}}

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM generated_guids")
        total = cursor.fetchone()[0]

        cursor.execute("SELECT pattern_type, COUNT(*) FROM generated_guids GROUP BY pattern_type")
        by_pattern = dict(cursor.fetchall())

        cursor.execute("SELECT MIN(generated_at), MAX(generated_at) FROM generated_guids")
        first, last = cursor.fetchone()

        cursor.execute("SELECT COUNT(DISTINCT batch_id) FROM generated_guids WHERE batch_id IS NOT NULL")
        batches = cursor.fetchone()[0]

        conn.close()

        return {
            "total": total,
            "by_pattern": by_pattern,
            "first_generated": first,
            "last_generated": last,
            "total_batches": batches
        }
    except Exception as e:
        print(f"[db] ERROR getting stats: {e}", file=sys.stderr)
        return {"total": 0, "by_pattern": {}}


def export_guids(db_path: str, output_file: str, pattern: str = None, limit: int = None):
    """Export GUIDs to text file."""
    import os
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    query = "SELECT guid FROM generated_guids"
    params = []

    if pattern:
        query += " WHERE pattern_type = ?"
        params.append(pattern)

    query += " ORDER BY generated_at DESC"

    if limit:
        query += " LIMIT ?"
        params.append(limit)

    cursor.execute(query, params)
    guids = [row[0] for row in cursor.fetchall()]
    conn.close()

    with open(output_file, "w", encoding="utf-8") as f:
        for guid in guids:
            f.write(f"{guid}\n")

    print(f"Exported {len(guids):,} GUIDs to {output_file}")


def generate_batch(
    count: int,
    pattern: str = "random",
    db_path: str = "generated_guids.db",
    show_progress: bool = True
) -> Dict[str, Any]:
    """Generate a batch of synthetic GUIDs."""

    batch_id = datetime.utcnow().isoformat()
    conn = init_guid_storage(db_path)

    generated = 0
    duplicates = 0

    print(f"[generate] Starting batch: {batch_id}")
    print(f"[generate] Pattern: {pattern}")
    print(f"[generate] Target count: {count:,}")
    print()

    for i in range(count):
        if pattern == "uuid4":
            guid = generate_random_guid()
        else:
            guid = generate_random_guid_simple()

        saved = save_guid(conn, guid, pattern, batch_id)

        if saved:
            generated += 1
        else:
            duplicates += 1

        if show_progress and (i + 1) % 100 == 0:
            print(f"[generate] {i + 1:,} / {count:,} | Generated: {generated:,} | Duplicates: {duplicates:,}", flush=True)

    conn.close()

    print(f"\n[generate] ===== BATCH COMPLETE =====")
    print(f"  Batch ID: {batch_id}")
    print(f"  Total generated: {generated:,}")
    print(f"  Duplicates skipped: {duplicates:,}")
    print(f"  Database: {db_path}")
    print()

    return {
        "batch_id": batch_id,
        "generated": generated,
        "duplicates": duplicates,
        "pattern": pattern
    }


def main():
    ap = argparse.ArgumentParser(
        description="Synthetic GUID Generator - Generate and store GUID-formatted strings"
    )
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Generate command
    sp = sub.add_parser("generate", help="Generate synthetic GUIDs")
    sp.add_argument("--count", type=int, default=1000, help="Number of GUIDs to generate")
    sp.add_argument("--pattern", choices=["random", "uuid4"], default="random", help="Pattern type")
    sp.add_argument("--db", default="generated_guids.db", help="Database file path")
    sp.add_argument("--quiet", action="store_true", help="Suppress progress output")

    # Stats command
    sp = sub.add_parser("stats", help="Show database statistics")
    sp.add_argument("--db", default="generated_guids.db", help="Database file path")
    sp.add_argument("--json", action="store_true", help="Output as JSON")

    # Export command
    sp = sub.add_parser("export", help="Export GUIDs to text file")
    sp.add_argument("--db", default="generated_guids.db", help="Database file path")
    sp.add_argument("--out", default="exported_guids.txt", help="Output file")
    sp.add_argument("--pattern", help="Filter by pattern type (random or uuid4)")
    sp.add_argument("--limit", type=int, help="Maximum GUIDs to export")

    args = ap.parse_args()

    if args.cmd == "generate":
        generate_batch(
            count=args.count,
            pattern=args.pattern,
            db_path=args.db,
            show_progress=not args.quiet
        )

    elif args.cmd == "stats":
        stats = get_stats(args.db)

        if args.json:
            print(json.dumps(stats, indent=2))
        else:
            print(f"\n===== GUID GENERATOR STATISTICS =====")
            print(f"Database: {args.db}")
            print(f"Total GUIDs: {stats['total']:,}")

            if stats['by_pattern']:
                print(f"\nBy Pattern:")
                for pattern, count in sorted(stats['by_pattern'].items()):
                    print(f"  {pattern}: {count:,}")

            if stats.get('first_generated'):
                print(f"\nFirst generated: {stats['first_generated']}")
            if stats.get('last_generated'):
                print(f"Last generated: {stats['last_generated']}")

            if stats.get('total_batches'):
                print(f"Total batches: {stats['total_batches']}")
            print()

    elif args.cmd == "export":
        export_guids(args.db, args.out, args.pattern, args.limit)


if __name__ == "__main__":
    main()

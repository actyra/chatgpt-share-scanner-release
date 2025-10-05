#!/usr/bin/env python3
"""
Merge GUID Databases

Combines multiple GUID databases into a single unified database.
Handles deduplication and preserves metadata where possible.
"""

import argparse
import os
import sqlite3
import sys
from datetime import datetime


def merge_tested_and_generated(tested_db: str, generated_db: str, output_db: str):
    """Merge tested_guids.db and generated_guids.db into one."""

    # Create output database
    out_conn = sqlite3.connect(output_db)
    out_cursor = out_conn.cursor()

    # Create unified schema
    out_cursor.execute("""
        CREATE TABLE IF NOT EXISTS all_guids (
            guid TEXT PRIMARY KEY,
            status_code INTEGER,
            is_hit INTEGER,
            pattern_type TEXT,
            source_db TEXT,
            tested_at TEXT,
            generated_at TEXT,
            first_seen TEXT,
            notes TEXT
        )
    """)

    out_cursor.execute("CREATE INDEX IF NOT EXISTS idx_guid ON all_guids(guid)")
    out_cursor.execute("CREATE INDEX IF NOT EXISTS idx_is_hit ON all_guids(is_hit)")
    out_cursor.execute("CREATE INDEX IF NOT EXISTS idx_source ON all_guids(source_db)")

    total_added = 0
    duplicates = 0

    # Import from tested_guids.db
    if os.path.exists(tested_db):
        print(f"[merge] Reading from {tested_db}...")
        tested_conn = sqlite3.connect(tested_db)
        tested_cursor = tested_conn.cursor()

        try:
            tested_cursor.execute("SELECT guid, status_code, is_hit, tested_at, pattern FROM tested_guids")
            rows = tested_cursor.fetchall()

            for guid, status_code, is_hit, tested_at, pattern in rows:
                try:
                    out_cursor.execute("""
                        INSERT INTO all_guids
                        (guid, status_code, is_hit, pattern_type, source_db, tested_at, first_seen)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (guid, status_code, is_hit, pattern, 'tested', tested_at, tested_at))
                    total_added += 1
                except sqlite3.IntegrityError:
                    duplicates += 1

            tested_conn.close()
            print(f"  Added {total_added:,} GUIDs from tested database")

        except Exception as e:
            print(f"  ERROR reading tested database: {e}")
            tested_conn.close()
    else:
        print(f"[merge] Tested database not found: {tested_db}")

    # Import from generated_guids.db
    if os.path.exists(generated_db):
        print(f"[merge] Reading from {generated_db}...")
        gen_conn = sqlite3.connect(generated_db)
        gen_cursor = gen_conn.cursor()

        try:
            gen_cursor.execute("SELECT guid, pattern_type, generated_at FROM generated_guids")
            rows = gen_cursor.fetchall()

            gen_added = 0
            for guid, pattern_type, generated_at in rows:
                try:
                    out_cursor.execute("""
                        INSERT INTO all_guids
                        (guid, pattern_type, source_db, generated_at, first_seen)
                        VALUES (?, ?, ?, ?, ?)
                    """, (guid, pattern_type, 'generated', generated_at, generated_at))
                    gen_added += 1
                    total_added += 1
                except sqlite3.IntegrityError:
                    # GUID already exists (from tested db), update it
                    out_cursor.execute("""
                        UPDATE all_guids
                        SET generated_at = ?, source_db = 'tested+generated'
                        WHERE guid = ?
                    """, (generated_at, guid))
                    duplicates += 1

            gen_conn.close()
            print(f"  Added {gen_added:,} new GUIDs from generated database")

        except Exception as e:
            print(f"  ERROR reading generated database: {e}")
            gen_conn.close()
    else:
        print(f"[merge] Generated database not found: {generated_db}")

    out_conn.commit()

    # Show statistics
    out_cursor.execute("SELECT COUNT(*) FROM all_guids")
    total = out_cursor.fetchone()[0]

    out_cursor.execute("SELECT COUNT(*) FROM all_guids WHERE is_hit = 1")
    hits = out_cursor.fetchone()[0]

    out_cursor.execute("SELECT source_db, COUNT(*) FROM all_guids GROUP BY source_db")
    by_source = dict(out_cursor.fetchall())

    out_conn.close()

    print(f"\n[merge] ===== MERGE COMPLETE =====")
    print(f"  Output database: {output_db}")
    print(f"  Total unique GUIDs: {total:,}")
    print(f"  Discovered hits: {hits:,}")
    print(f"  Duplicates skipped: {duplicates:,}")
    print(f"\n  By Source:")
    for source, count in sorted(by_source.items()):
        print(f"    {source}: {count:,}")
    print()


def export_all_guids(db_path: str, output_file: str):
    """Export all GUIDs from merged database to text file."""
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT guid FROM all_guids ORDER BY first_seen DESC")
    guids = [row[0] for row in cursor.fetchall()]
    conn.close()

    with open(output_file, "w", encoding="utf-8") as f:
        for guid in guids:
            f.write(f"{guid}\n")

    print(f"[export] Exported {len(guids):,} GUIDs to {output_file}")


def show_stats(db_path: str):
    """Show statistics for merged database."""
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM all_guids")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM all_guids WHERE is_hit = 1")
    hits = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM all_guids WHERE is_hit = 0 OR is_hit IS NULL")
    misses = cursor.fetchone()[0]

    cursor.execute("SELECT source_db, COUNT(*) FROM all_guids GROUP BY source_db")
    by_source = dict(cursor.fetchall())

    cursor.execute("SELECT pattern_type, COUNT(*) FROM all_guids WHERE pattern_type IS NOT NULL GROUP BY pattern_type")
    by_pattern = dict(cursor.fetchall())

    cursor.execute("SELECT MIN(first_seen), MAX(first_seen) FROM all_guids")
    first, last = cursor.fetchone()

    conn.close()

    print(f"\n===== MERGED DATABASE STATISTICS =====")
    print(f"Database: {db_path}")
    print(f"Total GUIDs: {total:,}")
    print(f"  Hits (discovered): {hits:,}")
    print(f"  Misses/Untested: {misses:,}")

    if by_source:
        print(f"\nBy Source:")
        for source, count in sorted(by_source.items()):
            print(f"  {source}: {count:,}")

    if by_pattern:
        print(f"\nBy Pattern:")
        for pattern, count in sorted(by_pattern.items()):
            print(f"  {pattern}: {count:,}")

    if first:
        print(f"\nFirst seen: {first}")
    if last:
        print(f"Last seen: {last}")
    print()


def main():
    ap = argparse.ArgumentParser(description="Merge GUID databases into one unified database")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Merge command
    sp = sub.add_parser("merge", help="Merge tested and generated databases")
    sp.add_argument("--tested-db", default="tested_guids.db", help="Tested GUIDs database")
    sp.add_argument("--generated-db", default="generated_guids.db", help="Generated GUIDs database")
    sp.add_argument("--output", default="all_guids.db", help="Output merged database")

    # Stats command
    sp = sub.add_parser("stats", help="Show merged database statistics")
    sp.add_argument("--db", default="all_guids.db", help="Merged database path")

    # Export command
    sp = sub.add_parser("export", help="Export all GUIDs to text file")
    sp.add_argument("--db", default="all_guids.db", help="Merged database path")
    sp.add_argument("--out", default="all_guids.txt", help="Output text file")

    args = ap.parse_args()

    if args.cmd == "merge":
        merge_tested_and_generated(args.tested_db, args.generated_db, args.output)

    elif args.cmd == "stats":
        show_stats(args.db)

    elif args.cmd == "export":
        export_all_guids(args.db, args.out)


if __name__ == "__main__":
    main()

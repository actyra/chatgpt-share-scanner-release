#!/usr/bin/env python3
"""
Example: Using guid_utils module in other applications

This demonstrates how to use the reusable GUID testing utilities in your own projects.

Note: This module generates synthetic GUID-formatted strings (random test patterns)
to test against resources, NOT actual/real GUIDs.
"""

from guid_utils import (
    generate_random_guid,
    generate_random_guid_simple,
    init_guid_database,
    save_tested_guid,
    load_tested_guids,
    get_guid_stats,
    get_hits_from_db,
    search_guid
)


def example_1_generate_guids():
    """Example 1: Generate synthetic GUID-formatted strings"""
    print("=== Example 1: Generate Synthetic GUID Patterns ===\n")

    # Generate UUID v4 compliant GUID-formatted string
    guid_v4 = generate_random_guid()
    print(f"UUID v4 format:    {guid_v4}")

    # Generate fully random GUID-formatted string
    guid_random = generate_random_guid_simple()
    print(f"Fully random:      {guid_random}")
    print()
    print("Note: These are synthetic test patterns, not real GUIDs")
    print()


def example_2_track_guids():
    """Example 2: Track tested GUIDs in database"""
    print("=== Example 2: Track Tested GUIDs ===\n")

    # Initialize database
    db_path = "example_guids.db"
    conn = init_guid_database(db_path)

    # Generate and save some test GUIDs
    for i in range(10):
        guid = generate_random_guid()
        # Simulate testing: randomly assign 200 or 404
        status = 200 if i < 2 else 404  # First 2 are "hits"
        save_tested_guid(conn, guid, status, "uuid4")

        if status == 200:
            print(f"✓ HIT:  {guid}")
        else:
            print(f"  MISS: {guid}")

    conn.close()
    print(f"\nSaved 10 GUIDs to {db_path}")
    print()


def example_3_query_stats():
    """Example 3: Query database statistics"""
    print("=== Example 3: Query Database Stats ===\n")

    db_path = "example_guids.db"
    stats = get_guid_stats(db_path)

    print(f"Total tested: {stats['total']}")
    print(f"Hits:         {stats['hits']}")
    print(f"Misses:       {stats['misses']}")
    print(f"Hit rate:     {stats['hit_rate']*100:.2f}%")
    print()


def example_4_get_hits():
    """Example 4: Retrieve all discovered GUIDs"""
    print("=== Example 4: Get All Discovered GUIDs ===\n")

    db_path = "example_guids.db"
    hits = get_hits_from_db(db_path)

    print(f"Found {len(hits)} discovered GUIDs:\n")
    for guid, tested_at in hits:
        print(f"  {guid} (found: {tested_at})")
    print()


def example_5_search_guids():
    """Example 5: Search for specific GUID patterns"""
    print("=== Example 5: Search GUID Database ===\n")

    db_path = "example_guids.db"

    # Search for GUIDs containing 'a'
    results = search_guid(db_path, "a")

    print(f"GUIDs containing 'a': {len(results)}\n")
    for guid, status, is_hit, tested_at, pattern in results[:3]:
        hit_str = "HIT" if is_hit else "MISS"
        print(f"  {guid} [{hit_str}, status={status}]")
    print()


def example_6_prevent_retesting():
    """Example 6: Prevent retesting same GUIDs"""
    print("=== Example 6: Prevent Retesting ===\n")

    db_path = "example_guids.db"

    # Load all previously tested GUIDs
    tested = load_tested_guids(db_path)
    print(f"Loaded {len(tested)} previously tested GUIDs")

    # Generate new GUID and check if already tested
    new_guid = generate_random_guid()

    if new_guid in tested:
        print(f"GUID {new_guid} already tested - skipping")
    else:
        print(f"GUID {new_guid} is NEW - can test it")
    print()


if __name__ == "__main__":
    print("\n" + "="*50)
    print("GUID Utils Module - Usage Examples")
    print("="*50 + "\n")

    example_1_generate_guids()
    example_2_track_guids()
    example_3_query_stats()
    example_4_get_hits()
    example_5_search_guids()
    example_6_prevent_retesting()

    print("="*50)
    print("Examples complete! Check example_guids.db")
    print("="*50 + "\n")

#!/usr/bin/env python3
"""
Partial GUID Search - Search for GUID fragments on the web

Searches for partial/fragmented GUIDs to find where they might be referenced,
truncated, or mentioned across the web. Useful for finding discussions or
contexts where full GUIDs aren't displayed.
"""

import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime
from typing import List, Dict, Any, Tuple

try:
    import requests
except ImportError:
    print("ERROR: Required packages not found. Install with:")
    print("  pip install requests")
    sys.exit(1)


def split_guid(guid: str) -> Dict[str, str]:
    """Split GUID into its component parts."""
    parts = guid.split('-')

    if len(parts) != 5:
        return None

    return {
        'full': guid,
        'section1': parts[0],  # 8 chars
        'section2': parts[1],  # 4 chars
        'section3': parts[2],  # 4 chars
        'section4': parts[3],  # 4 chars
        'section5': parts[4],  # 12 chars
        'first_half': f"{parts[0]}-{parts[1]}-{parts[2]}",
        'second_half': f"{parts[3]}-{parts[4]}",
        'first_three': f"{parts[0]}-{parts[1]}-{parts[2]}",
        'last_two': f"{parts[3]}-{parts[4]}",
        'prefix': parts[0][:8],
        'suffix': parts[4][-8:]
    }


def search_google_partial(query: str, api_key: str = None, cx: str = None, num: int = 10) -> List[Dict]:
    """Search Google for partial GUID."""
    if not api_key or not cx:
        return []

    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": api_key,
            "cx": cx,
            "q": query,
            "num": min(num, 10)
        }

        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        results = []
        for item in data.get("items", []):
            results.append({
                'url': item['link'],
                'title': item.get('title', ''),
                'snippet': item.get('snippet', ''),
                'source': 'google'
            })

        return results

    except Exception as e:
        print(f"[google] ERROR: {e}", file=sys.stderr)
        return []


def search_bing_partial(query: str, api_key: str = None, count: int = 10) -> List[Dict]:
    """Search Bing for partial GUID."""
    if not api_key:
        return []

    try:
        url = "https://api.bing.microsoft.com/v7.0/search"
        headers = {"Ocp-Apim-Subscription-Key": api_key}
        params = {"q": query, "count": min(count, 50)}

        r = requests.get(url, headers=headers, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        results = []
        for page in data.get("webPages", {}).get("value", []):
            results.append({
                'url': page['url'],
                'title': page.get('name', ''),
                'snippet': page.get('snippet', ''),
                'source': 'bing'
            })

        return results

    except Exception as e:
        print(f"[bing] ERROR: {e}", file=sys.stderr)
        return []


def search_github_partial(query: str, api_key: str = None, limit: int = 10) -> List[Dict]:
    """Search GitHub for partial GUID."""
    try:
        headers = {}
        if api_key:
            headers["Authorization"] = f"token {api_key}"

        url = "https://api.github.com/search/code"
        params = {"q": query, "per_page": min(limit, 100)}

        r = requests.get(url, headers=headers, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        results = []
        for item in data.get("items", []):
            results.append({
                'url': item['html_url'],
                'title': item.get('name', ''),
                'snippet': item.get('repository', {}).get('full_name', ''),
                'source': 'github'
            })

        return results

    except Exception as e:
        print(f"[github] ERROR: {e}", file=sys.stderr)
        return []


def init_partial_results_db(db_path: str = "partial_guid_results.db") -> sqlite3.Connection:
    """Initialize database for partial search results."""
    dir_path = os.path.dirname(db_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS partial_searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guid TEXT NOT NULL,
            fragment TEXT NOT NULL,
            fragment_type TEXT,
            url TEXT NOT NULL,
            title TEXT,
            snippet TEXT,
            source TEXT,
            found_at TEXT,
            UNIQUE(guid, fragment, url)
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_guid ON partial_searches(guid)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_fragment ON partial_searches(fragment)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_url ON partial_searches(url)")

    conn.commit()
    return conn


def save_partial_result(conn: sqlite3.Connection, guid: str, fragment: str,
                        fragment_type: str, result: Dict):
    """Save partial search result to database."""
    cursor = conn.cursor()
    found_at = datetime.utcnow().isoformat()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO partial_searches
            (guid, fragment, fragment_type, url, title, snippet, source, found_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (guid, fragment, fragment_type, result['url'], result['title'],
              result['snippet'], result['source'], found_at))
        conn.commit()
    except Exception as e:
        print(f"[db] ERROR saving result: {e}", file=sys.stderr)


def search_partial_guid(
    guid: str,
    strategies: List[str],
    providers: List[str],
    google_key: str = None,
    google_cx: str = None,
    bing_key: str = None,
    github_key: str = None,
    delay: float = 1.0
) -> Dict[str, List]:
    """Search for partial GUID using various fragment strategies."""

    parts = split_guid(guid)
    if not parts:
        print(f"[error] Invalid GUID format: {guid}")
        return {}

    all_results = {}

    # Define search strategies
    search_fragments = []

    if 'prefix' in strategies:
        search_fragments.append(('prefix', parts['prefix'], f"First 8 chars: {parts['prefix']}"))

    if 'suffix' in strategies:
        search_fragments.append(('suffix', parts['suffix'], f"Last 8 chars: {parts['suffix']}"))

    if 'first_section' in strategies:
        search_fragments.append(('first_section', parts['section1'], f"First section: {parts['section1']}"))

    if 'last_section' in strategies:
        search_fragments.append(('last_section', parts['section5'], f"Last section: {parts['section5']}"))

    if 'first_half' in strategies:
        search_fragments.append(('first_half', parts['first_half'], f"First half: {parts['first_half']}"))

    if 'second_half' in strategies:
        search_fragments.append(('second_half', parts['second_half'], f"Second half: {parts['second_half']}"))

    if 'first_three' in strategies:
        search_fragments.append(('first_three', parts['first_three'], f"First 3 sections: {parts['first_three']}"))

    # Search each fragment
    for fragment_type, fragment, description in search_fragments:
        print(f"[search] {description}")
        results = []

        if 'google' in providers:
            google_results = search_google_partial(fragment, google_key, google_cx)
            results.extend(google_results)
            time.sleep(delay)

        if 'bing' in providers:
            bing_results = search_bing_partial(fragment, bing_key)
            results.extend(bing_results)
            time.sleep(delay)

        if 'github' in providers:
            github_results = search_github_partial(fragment, github_key)
            results.extend(github_results)
            time.sleep(delay)

        all_results[fragment_type] = results
        print(f"  Found {len(results)} results")

    return all_results


def scan_partial_guids(
    guid_list: List[str],
    strategies: List[str],
    providers: List[str],
    db_path: str = "partial_guid_results.db",
    google_key: str = None,
    google_cx: str = None,
    bing_key: str = None,
    github_key: str = None,
    delay: float = 1.0
):
    """Scan multiple GUIDs for partial matches."""

    conn = init_partial_results_db(db_path)

    total_results = 0

    for i, guid in enumerate(guid_list, 1):
        print(f"\n[{i}/{len(guid_list)}] Searching partial GUID: {guid}")
        print("-" * 60)

        results = search_partial_guid(
            guid, strategies, providers,
            google_key, google_cx, bing_key, github_key, delay
        )

        # Save results
        for fragment_type, fragment_results in results.items():
            parts = split_guid(guid)
            fragment = parts.get(fragment_type, '')

            for result in fragment_results:
                save_partial_result(conn, guid, fragment, fragment_type, result)
                total_results += 1

        time.sleep(delay)

    conn.close()

    print(f"\n[scan] ===== SCAN COMPLETE =====")
    print(f"  GUIDs scanned: {len(guid_list)}")
    print(f"  Total results found: {total_results:,}")
    print(f"  Database: {db_path}")
    print()


def show_stats(db_path: str):
    """Show partial search statistics."""
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM partial_searches")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT guid) FROM partial_searches")
    unique_guids = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT url) FROM partial_searches")
    unique_urls = cursor.fetchone()[0]

    cursor.execute("SELECT fragment_type, COUNT(*) FROM partial_searches GROUP BY fragment_type")
    by_fragment = dict(cursor.fetchall())

    cursor.execute("SELECT source, COUNT(*) FROM partial_searches GROUP BY source")
    by_source = dict(cursor.fetchall())

    conn.close()

    print(f"\n===== PARTIAL GUID SEARCH STATISTICS =====")
    print(f"Database: {db_path}")
    print(f"Total results: {total:,}")
    print(f"Unique GUIDs: {unique_guids:,}")
    print(f"Unique URLs: {unique_urls:,}")

    if by_fragment:
        print(f"\nBy Fragment Type:")
        for ftype, count in sorted(by_fragment.items(), key=lambda x: x[1], reverse=True):
            print(f"  {ftype}: {count:,}")

    if by_source:
        print(f"\nBy Source:")
        for source, count in sorted(by_source.items()):
            print(f"  {source}: {count:,}")
    print()


def main():
    ap = argparse.ArgumentParser(description="Partial GUID Search - Find GUID fragments on the web")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Search command
    sp = sub.add_parser("search", help="Search for partial GUIDs")
    sp.add_argument("guids", nargs='+', help="One or more GUIDs to search")
    sp.add_argument("--strategies", default="prefix,suffix,first_half",
                    help="Comma-separated: prefix,suffix,first_section,last_section,first_half,second_half,first_three")
    sp.add_argument("--providers", default="google,bing,github", help="Comma-separated: google,bing,github")
    sp.add_argument("--db", default="partial_guid_results.db", help="Results database")
    sp.add_argument("--delay", type=float, default=1.0, help="Delay between searches (seconds)")

    # Stats command
    sp = sub.add_parser("stats", help="Show partial search statistics")
    sp.add_argument("--db", default="partial_guid_results.db", help="Results database")

    args = ap.parse_args()

    if args.cmd == "search":
        google_key = os.getenv("GOOGLE_CSE_KEY")
        google_cx = os.getenv("GOOGLE_CSE_CX")
        bing_key = os.getenv("BING_KEY")
        github_key = os.getenv("GITHUB_TOKEN")

        strategies = [s.strip() for s in args.strategies.split(",") if s.strip()]
        providers = [p.strip() for p in args.providers.split(",") if p.strip()]

        scan_partial_guids(
            args.guids, strategies, providers, args.db,
            google_key, google_cx, bing_key, github_key, args.delay
        )

    elif args.cmd == "stats":
        show_stats(args.db)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
GUID Web Finder - Search for GUID occurrences across the web

This tool takes GUIDs from various sources and searches the web to find
where they're being used, referenced, or mentioned. Results are stored in
a separate database with URL status tracking and optional content indexing.

Supported GUID sources:
- tested_guids.db (from brute-force scanner)
- generated_guids.db (from standalone generator)
- Text file (one GUID per line or URLs containing GUIDs)
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import time
from datetime import datetime
from typing import List, Dict, Any, Set
from urllib.parse import urlparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("ERROR: Required packages not found. Install with:")
    print("  pip install requests beautifulsoup4")
    sys.exit(1)

# Import GUID utilities
from guid_utils import load_tested_guids, get_hits_from_db


def load_generated_guids(db_path: str = "generated_guids.db", limit: int = None) -> List[str]:
    """Load GUIDs from the standalone generator database."""
    if not os.path.exists(db_path):
        print(f"[load] Database not found: {db_path}", file=sys.stderr)
        return []

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        query = "SELECT DISTINCT guid FROM generated_guids ORDER BY generated_at DESC"
        if limit:
            query += f" LIMIT {limit}"

        cursor.execute(query)
        guids = [row[0] for row in cursor.fetchall()]
        conn.close()

        print(f"[load] Loaded {len(guids):,} GUIDs from {db_path}")
        return guids

    except Exception as e:
        print(f"[load] ERROR loading generated GUIDs: {e}", file=sys.stderr)
        return []


def load_guids_from_file(file_path: str) -> List[str]:
    """Load GUIDs from a text file (one per line)."""
    if not os.path.exists(file_path):
        print(f"[load] File not found: {file_path}", file=sys.stderr)
        return []

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            guids = [line.strip() for line in f if line.strip()]

        # Extract GUIDs if they're URLs
        guid_pattern = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', re.IGNORECASE)
        extracted = []
        for item in guids:
            match = guid_pattern.search(item)
            if match:
                extracted.append(match.group(0).lower())
            elif guid_pattern.match(item):
                extracted.append(item.lower())

        print(f"[load] Loaded {len(extracted):,} GUIDs from {file_path}")
        return extracted

    except Exception as e:
        print(f"[load] ERROR loading file: {e}", file=sys.stderr)
        return []


# Database schema for GUID occurrences
def init_occurrence_database(db_path: str = "guid_occurrences.db") -> sqlite3.Connection:
    """Initialize database for tracking GUID occurrences on the web."""
    dir_path = os.path.dirname(db_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Main occurrences table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS guid_occurrences (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guid TEXT NOT NULL,
            url TEXT NOT NULL,
            source_type TEXT,
            found_via TEXT,
            discovered_at TEXT,
            UNIQUE(guid, url)
        )
    """)

    # URL status tracking
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS url_status (
            url TEXT PRIMARY KEY,
            status_code INTEGER,
            last_checked TEXT,
            is_accessible INTEGER,
            redirect_url TEXT,
            content_type TEXT,
            content_length INTEGER
        )
    """)

    # Optional: indexed content from found URLs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS url_content (
            url TEXT PRIMARY KEY,
            title TEXT,
            content TEXT,
            fetched_at TEXT,
            error TEXT
        )
    """)

    # Indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_guid ON guid_occurrences(guid)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_url ON guid_occurrences(url)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_source ON guid_occurrences(source_type)")

    conn.commit()
    return conn


def save_occurrence(conn: sqlite3.Connection, guid: str, url: str, source_type: str, found_via: str):
    """Save a GUID occurrence to database."""
    cursor = conn.cursor()
    discovered_at = datetime.utcnow().isoformat()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO guid_occurrences (guid, url, source_type, found_via, discovered_at)
            VALUES (?, ?, ?, ?, ?)
        """, (guid, url, source_type, found_via, discovered_at))
        conn.commit()
    except Exception as e:
        print(f"[db] ERROR saving occurrence: {e}", file=sys.stderr)


def update_url_status(conn: sqlite3.Connection, url: str, status_code: int,
                      redirect_url: str = None, content_type: str = None,
                      content_length: int = None):
    """Update URL status information."""
    cursor = conn.cursor()
    last_checked = datetime.utcnow().isoformat()
    is_accessible = 1 if 200 <= status_code < 400 else 0

    try:
        cursor.execute("""
            INSERT OR REPLACE INTO url_status
            (url, status_code, last_checked, is_accessible, redirect_url, content_type, content_length)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (url, status_code, last_checked, is_accessible, redirect_url, content_type, content_length))
        conn.commit()
    except Exception as e:
        print(f"[db] ERROR updating URL status: {e}", file=sys.stderr)


def save_url_content(conn: sqlite3.Connection, url: str, title: str, content: str, error: str = None):
    """Save indexed content from a URL."""
    cursor = conn.cursor()
    fetched_at = datetime.utcnow().isoformat()

    try:
        cursor.execute("""
            INSERT OR REPLACE INTO url_content (url, title, content, fetched_at, error)
            VALUES (?, ?, ?, ?, ?)
        """, (url, title, content, fetched_at, error))
        conn.commit()
    except Exception as e:
        print(f"[db] ERROR saving content: {e}", file=sys.stderr)


# Search engines
def search_google(guid: str, api_key: str = None, cx: str = None, num: int = 10) -> List[str]:
    """Search Google for GUID occurrences."""
    if not api_key or not cx:
        print(f"[google] Skipping (no API key/CX)", file=sys.stderr)
        return []

    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": api_key,
            "cx": cx,
            "q": guid,
            "num": min(num, 10)
        }

        r = requests.get(url, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        urls = []
        for item in data.get("items", []):
            urls.append(item["link"])

        print(f"[google] Found {len(urls)} URLs for {guid}")
        return urls

    except Exception as e:
        print(f"[google] ERROR: {e}", file=sys.stderr)
        return []


def search_bing(guid: str, api_key: str = None, count: int = 10) -> List[str]:
    """Search Bing for GUID occurrences."""
    if not api_key:
        print(f"[bing] Skipping (no API key)", file=sys.stderr)
        return []

    try:
        url = "https://api.bing.microsoft.com/v7.0/search"
        headers = {"Ocp-Apim-Subscription-Key": api_key}
        params = {"q": guid, "count": min(count, 50)}

        r = requests.get(url, headers=headers, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        urls = []
        for page in data.get("webPages", {}).get("value", []):
            urls.append(page["url"])

        print(f"[bing] Found {len(urls)} URLs for {guid}")
        return urls

    except Exception as e:
        print(f"[bing] ERROR: {e}", file=sys.stderr)
        return []


def search_github(guid: str, api_key: str = None, limit: int = 10) -> List[str]:
    """Search GitHub for GUID occurrences in code."""
    try:
        headers = {}
        if api_key:
            headers["Authorization"] = f"token {api_key}"

        url = "https://api.github.com/search/code"
        params = {"q": guid, "per_page": min(limit, 100)}

        r = requests.get(url, headers=headers, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()

        urls = []
        for item in data.get("items", []):
            urls.append(item["html_url"])

        print(f"[github] Found {len(urls)} URLs for {guid}")
        return urls

    except Exception as e:
        print(f"[github] ERROR: {e}", file=sys.stderr)
        return []


def check_url_status(url: str, timeout: int = 10) -> Dict[str, Any]:
    """Check URL status and get metadata."""
    try:
        resp = requests.head(url, allow_redirects=True, timeout=timeout)

        result = {
            "status_code": resp.status_code,
            "redirect_url": resp.url if resp.url != url else None,
            "content_type": resp.headers.get("Content-Type"),
            "content_length": int(resp.headers.get("Content-Length", 0)) if resp.headers.get("Content-Length") else None
        }

        return result

    except Exception as e:
        return {
            "status_code": 0,
            "redirect_url": None,
            "content_type": None,
            "content_length": None,
            "error": str(e)
        }


def fetch_and_index_url(url: str, timeout: int = 10) -> Dict[str, Any]:
    """Fetch URL content and extract text for indexing."""
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # Extract title
        title = soup.title.string.strip() if soup.title else ""

        # Extract text content
        for script in soup(["script", "style"]):
            script.decompose()

        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r'\s+', ' ', text)[:50000]  # Limit to 50KB

        return {
            "title": title,
            "content": text,
            "error": None
        }

    except Exception as e:
        return {
            "title": "",
            "content": "",
            "error": str(e)
        }


def find_guid_occurrences(
    guid: str,
    providers: List[str],
    google_key: str = None,
    google_cx: str = None,
    bing_key: str = None,
    github_key: str = None,
    limit: int = 10
) -> List[Dict[str, str]]:
    """Search for GUID across multiple providers."""

    all_results = []

    if "google" in providers:
        urls = search_google(guid, google_key, google_cx, limit)
        for url in urls:
            all_results.append({"url": url, "source": "google", "guid": guid})
        time.sleep(1)

    if "bing" in providers:
        urls = search_bing(guid, bing_key, limit)
        for url in urls:
            all_results.append({"url": url, "source": "bing", "guid": guid})
        time.sleep(1)

    if "github" in providers:
        urls = search_github(guid, github_key, limit)
        for url in urls:
            all_results.append({"url": url, "source": "github", "guid": guid})
        time.sleep(1)

    return all_results


def scan_guids(
    guid_db: str,
    occurrence_db: str,
    providers: List[str],
    google_key: str = None,
    google_cx: str = None,
    bing_key: str = None,
    github_key: str = None,
    check_status: bool = True,
    index_content: bool = False,
    limit_per_provider: int = 10,
    guid_limit: int = None,
    delay: float = 1.0,
    hits_only: bool = False,
    source_type: str = "tested"
):
    """Main scanning function."""

    # Load GUIDs to search for based on source type
    if source_type == "generated":
        print(f"[scan] Loading GUIDs from generator database: {guid_db}")
        guids = load_generated_guids(guid_db, guid_limit)
    elif source_type == "file":
        print(f"[scan] Loading GUIDs from file: {guid_db}")
        guids = load_guids_from_file(guid_db)
    else:  # "tested" (default)
        if hits_only:
            print(f"[scan] Loading discovered GUIDs (hits only) from {guid_db}")
            hits = get_hits_from_db(guid_db)
            guids = [guid for guid, _ in hits]
        else:
            print(f"[scan] Loading all tested GUIDs from {guid_db}")
            guids = list(load_tested_guids(guid_db))

    if guid_limit:
        guids = guids[:guid_limit]

    print(f"[scan] Scanning {len(guids)} GUIDs across providers: {', '.join(providers)}")
    print()

    # Initialize occurrence database
    conn = init_occurrence_database(occurrence_db)

    total_found = 0
    total_checked = 0

    for i, guid in enumerate(guids, 1):
        print(f"[{i}/{len(guids)}] Searching for GUID: {guid}")

        # Search across providers
        results = find_guid_occurrences(
            guid, providers, google_key, google_cx, bing_key, github_key, limit_per_provider
        )

        print(f"  Found {len(results)} URLs")

        # Process each result
        for result in results:
            url = result["url"]
            source = result["source"]

            # Save occurrence
            save_occurrence(conn, guid, url, "web", source)
            total_found += 1

            # Check URL status
            if check_status:
                status_info = check_url_status(url)
                update_url_status(
                    conn, url, status_info["status_code"],
                    status_info.get("redirect_url"),
                    status_info.get("content_type"),
                    status_info.get("content_length")
                )
                total_checked += 1

                status_code = status_info["status_code"]
                print(f"    [{status_code}] {url[:80]}...")

            # Index content
            if index_content and check_status and 200 <= status_info["status_code"] < 300:
                content_info = fetch_and_index_url(url)
                save_url_content(conn, url, content_info["title"], content_info["content"], content_info.get("error"))
                print(f"      Indexed: {content_info['title'][:60]}...")

            time.sleep(0.5)

        print()
        time.sleep(delay)

    conn.close()

    print(f"\n===== SCAN COMPLETE =====")
    print(f"GUIDs scanned: {len(guids)}")
    print(f"URLs found: {total_found}")
    print(f"URLs checked: {total_checked}")
    print(f"Database: {occurrence_db}")
    print()


def show_stats(db_path: str):
    """Show database statistics."""
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Total occurrences
    cursor.execute("SELECT COUNT(*) FROM guid_occurrences")
    total_occurrences = cursor.fetchone()[0]

    # Unique GUIDs
    cursor.execute("SELECT COUNT(DISTINCT guid) FROM guid_occurrences")
    unique_guids = cursor.fetchone()[0]

    # Unique URLs
    cursor.execute("SELECT COUNT(DISTINCT url) FROM guid_occurrences")
    unique_urls = cursor.fetchone()[0]

    # By source
    cursor.execute("SELECT found_via, COUNT(*) FROM guid_occurrences GROUP BY found_via")
    by_source = dict(cursor.fetchall())

    # URL status summary
    cursor.execute("SELECT COUNT(*) FROM url_status WHERE is_accessible = 1")
    accessible = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM url_status WHERE is_accessible = 0")
    inaccessible = cursor.fetchone()[0]

    # Indexed content
    cursor.execute("SELECT COUNT(*) FROM url_content WHERE content IS NOT NULL AND content != ''")
    indexed = cursor.fetchone()[0]

    conn.close()

    print(f"\n===== GUID OCCURRENCE DATABASE STATS =====")
    print(f"Database: {db_path}")
    print(f"\nOccurrences:")
    print(f"  Total occurrences: {total_occurrences:,}")
    print(f"  Unique GUIDs: {unique_guids:,}")
    print(f"  Unique URLs: {unique_urls:,}")

    if by_source:
        print(f"\nBy Source:")
        for source, count in sorted(by_source.items(), key=lambda x: x[1], reverse=True):
            print(f"  {source}: {count:,}")

    print(f"\nURL Status:")
    print(f"  Accessible (2xx-3xx): {accessible:,}")
    print(f"  Inaccessible: {inaccessible:,}")

    print(f"\nIndexed Content:")
    print(f"  URLs with content: {indexed:,}")
    print()


def main():
    ap = argparse.ArgumentParser(description="GUID Web Finder - Search for GUID occurrences across the web")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Scan command
    sp = sub.add_parser("scan", help="Scan for GUID occurrences on the web")
    sp.add_argument("--guid-db", default="tested_guids.db", help="Source GUID database or file")
    sp.add_argument("--source-type", choices=["tested", "generated", "file"], default="tested",
                    help="GUID source: 'tested' (tested_guids.db), 'generated' (generated_guids.db), or 'file' (text file)")
    sp.add_argument("--occurrence-db", default="guid_occurrences.db", help="Output occurrence database")
    sp.add_argument("--providers", default="google,bing,github", help="Comma-separated: google,bing,github")
    sp.add_argument("--limit-per-provider", type=int, default=10, help="Results per provider per GUID")
    sp.add_argument("--guid-limit", type=int, help="Max GUIDs to scan (default: all)")
    sp.add_argument("--hits-only", action="store_true", help="Only scan discovered GUIDs (hits) - only for source-type=tested")
    sp.add_argument("--check-status", action="store_true", default=True, help="Check URL status codes")
    sp.add_argument("--index-content", action="store_true", help="Index URL content")
    sp.add_argument("--delay", type=float, default=1.0, help="Delay between GUIDs (seconds)")

    # Stats command
    sp = sub.add_parser("stats", help="Show occurrence database statistics")
    sp.add_argument("--db", default="guid_occurrences.db", help="Occurrence database")

    args = ap.parse_args()

    if args.cmd == "scan":
        google_key = os.getenv("GOOGLE_CSE_KEY")
        google_cx = os.getenv("GOOGLE_CSE_CX")
        bing_key = os.getenv("BING_KEY")
        github_key = os.getenv("GITHUB_TOKEN")

        providers = [p.strip() for p in args.providers.split(",") if p.strip()]

        scan_guids(
            guid_db=args.guid_db,
            occurrence_db=args.occurrence_db,
            providers=providers,
            google_key=google_key,
            google_cx=google_cx,
            bing_key=bing_key,
            github_key=github_key,
            check_status=args.check_status,
            index_content=args.index_content,
            limit_per_provider=args.limit_per_provider,
            guid_limit=args.guid_limit,
            delay=args.delay,
            hits_only=args.hits_only,
            source_type=args.source_type
        )

    elif args.cmd == "stats":
        show_stats(args.db)


if __name__ == "__main__":
    main()

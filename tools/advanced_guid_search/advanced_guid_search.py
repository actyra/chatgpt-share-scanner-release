#!/usr/bin/env python3
"""
Advanced GUID Search - Use advanced search operators to find GUIDs

Leverages search engine operators like wildcards, exclusions, proximity searches,
and more to find GUID patterns and occurrences across the web.
"""

import argparse
import json
import os
import sqlite3
import sys
import time
from datetime import datetime
from typing import List, Dict, Any

try:
    import requests
except ImportError:
    print("ERROR: pip install requests")
    sys.exit(1)


class AdvancedSearchBuilder:
    """Build advanced search queries using various operators."""

    @staticmethod
    def exact_phrase(phrase: str) -> str:
        """Exact phrase match: "phrase" """
        return f'"{phrase}"'

    @staticmethod
    def wildcard_suffix(prefix: str) -> str:
        """Wildcard after prefix: prefix* """
        return f"{prefix}*"

    @staticmethod
    def wildcard_middle(start: str, end: str) -> str:
        """Wildcard in middle: start * end """
        return f"{start} * {end}"

    @staticmethod
    def exclude_term(include: str, exclude: str) -> str:
        """Exclude term: term -excluded """
        return f"{include} -{exclude}"

    @staticmethod
    def or_terms(*terms) -> str:
        """OR operator: term1 OR term2 OR term3 """
        return " OR ".join(terms)

    @staticmethod
    def and_terms(*terms) -> str:
        """AND operator: term1 AND term2 """
        return " AND ".join(terms)

    @staticmethod
    def site_specific(query: str, domain: str) -> str:
        """Site-specific: query site:domain """
        return f"{query} site:{domain}"

    @staticmethod
    def in_url(term: str) -> str:
        """In URL: inurl:term """
        return f"inurl:{term}"

    @staticmethod
    def in_title(term: str) -> str:
        """In title: intitle:term """
        return f"intitle:{term}"

    @staticmethod
    def file_type(query: str, ftype: str) -> str:
        """File type: query filetype:pdf """
        return f"{query} filetype:{ftype}"

    @staticmethod
    def proximity_google(term1: str, term2: str, distance: int = 5) -> str:
        """Proximity search (Google): term1 AROUND(5) term2 """
        return f"{term1} AROUND({distance}) {term2}"

    @staticmethod
    def near_bing(term1: str, term2: str, distance: int = 5) -> str:
        """Near search (Bing): term1 NEAR:{distance} term2 """
        return f"{term1} NEAR:{distance} {term2}"

    @staticmethod
    def number_range(start: int, end: int) -> str:
        """Number range: start..end """
        return f"{start}..{end}"

    @staticmethod
    def related_site(domain: str) -> str:
        """Related sites: related:domain """
        return f"related:{domain}"

    @staticmethod
    def cache_version(url: str) -> str:
        """Cached version: cache:url """
        return f"cache:{url}"


def generate_partial_pattern_queries(partial_pattern: str) -> List[Dict[str, str]]:
    """
    Generate queries from partial GUID patterns.

    Supports patterns like:
    - 09b018fe-6f20-80a5-****-**********
    - 09b018fe-****-****-****-**********
    - ********-****-****-****-900a352f6cfc
    """

    sb = AdvancedSearchBuilder()
    queries = []

    # Parse pattern
    parts = partial_pattern.split('-')
    if len(parts) != 5:
        return []

    known_parts = []
    wildcard_positions = []

    for i, part in enumerate(parts):
        if '*' in part or '?' in part:
            wildcard_positions.append(i)
        else:
            known_parts.append((i, part))

    # Build queries based on known parts
    if len(known_parts) == 0:
        # All wildcards - search for GUID pattern
        queries.append({
            'type': 'guid_pattern',
            'query': '"????????-????-????-????-????????????"',
            'description': 'Generic GUID pattern'
        })
        return queries

    # Exact known parts
    for idx, part in known_parts:
        queries.append({
            'type': f'section_{idx}_exact',
            'query': sb.exact_phrase(part),
            'description': f'Section {idx}: {part}'
        })

    # Known parts with GUID context
    for idx, part in known_parts:
        queries.append({
            'type': f'section_{idx}_guid_context',
            'query': sb.and_terms(sb.exact_phrase(part), "GUID"),
            'description': f'Section {idx} with GUID context'
        })

        queries.append({
            'type': f'section_{idx}_share_context',
            'query': sb.and_terms(sb.exact_phrase(part), "share"),
            'description': f'Section {idx} with share context'
        })

    # Partial pattern with wildcards (where supported)
    # Google supports * wildcard
    if len(known_parts) >= 2:
        # Build pattern like "known1 * * * known2"
        pattern_parts = []
        for i in range(5):
            found = next((part for idx, part in known_parts if idx == i), None)
            if found:
                pattern_parts.append(found)
            else:
                pattern_parts.append('*')

        pattern = ' '.join(pattern_parts)
        queries.append({
            'type': 'wildcard_pattern',
            'query': pattern,
            'description': f'Pattern with wildcards: {pattern}'
        })

    # Proximity searches for known parts
    if len(known_parts) >= 2:
        for i in range(len(known_parts) - 1):
            part1_idx, part1 = known_parts[i]
            part2_idx, part2 = known_parts[i + 1]

            queries.append({
                'type': f'proximity_{part1_idx}_{part2_idx}',
                'query': sb.proximity_google(part1, part2, 15),
                'description': f'Sections {part1_idx} and {part2_idx} in proximity'
            })

    # Hyphenated format indicators
    if len(known_parts) > 0:
        first_idx, first_part = known_parts[0]
        queries.append({
            'type': 'hyphenated_format',
            'query': f'"{first_part}-" OR "-{first_part}"',
            'description': f'Hyphenated format with section {first_idx}'
        })

    return queries


def generate_guid_search_queries(guid: str) -> List[Dict[str, str]]:
    """Generate advanced search queries for a GUID."""

    parts = guid.split('-')
    if len(parts) != 5:
        return []

    sb = AdvancedSearchBuilder()
    queries = []

    # 1. Exact GUID match
    queries.append({
        'type': 'exact',
        'query': sb.exact_phrase(guid),
        'description': 'Exact GUID match'
    })

    # 2. GUID with wildcards in middle sections
    queries.append({
        'type': 'wildcard_middle',
        'query': f"{parts[0]} * * * {parts[4]}",
        'description': 'First and last sections with wildcards'
    })

    # 3. Partial GUID with OR combinations
    queries.append({
        'type': 'or_sections',
        'query': sb.or_terms(parts[0], parts[4]),
        'description': 'First OR last section'
    })

    # 4. GUID sections in proximity
    queries.append({
        'type': 'proximity',
        'query': sb.proximity_google(parts[0], parts[4], 10),
        'description': 'First and last sections near each other (Google)'
    })

    # 5. GUID in specific contexts
    queries.append({
        'type': 'context_share',
        'query': sb.and_terms(sb.exact_phrase(guid), "share"),
        'description': 'GUID with "share" context'
    })

    queries.append({
        'type': 'context_chatgpt',
        'query': sb.and_terms(sb.exact_phrase(guid), "chatgpt"),
        'description': 'GUID with "chatgpt" context'
    })

    # 6. GUID in URLs
    queries.append({
        'type': 'in_url',
        'query': sb.in_url(guid),
        'description': 'GUID in URL'
    })

    # 7. GUID excluding certain sites
    queries.append({
        'type': 'exclude_chatgpt',
        'query': sb.exclude_term(sb.exact_phrase(guid), "site:chatgpt.com"),
        'description': 'GUID excluding chatgpt.com'
    })

    # 8. GUID in specific file types
    for ftype in ['pdf', 'doc', 'txt', 'json']:
        queries.append({
            'type': f'filetype_{ftype}',
            'query': sb.file_type(sb.exact_phrase(guid), ftype),
            'description': f'GUID in {ftype.upper()} files'
        })

    # 9. GUID on social/code platforms
    for site in ['github.com', 'stackoverflow.com', 'reddit.com', 'twitter.com', 'linkedin.com']:
        queries.append({
            'type': f'site_{site.split(".")[0]}',
            'query': sb.site_specific(sb.exact_phrase(guid), site),
            'description': f'GUID on {site}'
        })

    # 10. Partial GUID patterns
    queries.append({
        'type': 'prefix_wildcard',
        'query': sb.wildcard_suffix(parts[0]),
        'description': 'First section with wildcard'
    })

    # 11. GUID sections with context
    queries.append({
        'type': 'sections_api',
        'query': sb.and_terms(parts[0], parts[4], "api"),
        'description': 'GUID sections with "api"'
    })

    # 12. Hyphenated GUID pattern search
    queries.append({
        'type': 'pattern_match',
        'query': f'"{parts[0]}-" OR "{parts[4]}"',
        'description': 'Hyphenated pattern matching'
    })

    # 13. GUID in title
    queries.append({
        'type': 'in_title',
        'query': sb.in_title(parts[0]),
        'description': 'First section in page title'
    })

    # 14. Related searches
    queries.append({
        'type': 'chatgpt_related',
        'query': sb.and_terms(sb.exact_phrase(parts[0]), sb.related_site("chatgpt.com")),
        'description': 'Related to ChatGPT'
    })

    return queries


def search_google_advanced(query: str, api_key: str = None, cx: str = None) -> List[Dict]:
    """Execute advanced Google search."""
    if not api_key or not cx:
        return []

    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {"key": api_key, "cx": cx, "q": query, "num": 10}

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


def search_bing_advanced(query: str, api_key: str = None) -> List[Dict]:
    """Execute advanced Bing search."""
    if not api_key:
        return []

    try:
        url = "https://api.bing.microsoft.com/v7.0/search"
        headers = {"Ocp-Apim-Subscription-Key": api_key}
        params = {"q": query, "count": 10}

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


def init_advanced_results_db(db_path: str = "advanced_search_results.db") -> sqlite3.Connection:
    """Initialize database for advanced search results."""
    dir_path = os.path.dirname(db_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS advanced_searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guid TEXT NOT NULL,
            query_type TEXT,
            query TEXT,
            url TEXT NOT NULL,
            title TEXT,
            snippet TEXT,
            source TEXT,
            found_at TEXT,
            UNIQUE(guid, query_type, url)
        )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_guid ON advanced_searches(guid)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_type ON advanced_searches(query_type)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_url ON advanced_searches(url)")

    conn.commit()
    return conn


def save_advanced_result(conn: sqlite3.Connection, guid: str, query_obj: Dict, result: Dict):
    """Save advanced search result."""
    cursor = conn.cursor()
    found_at = datetime.utcnow().isoformat()

    try:
        cursor.execute("""
            INSERT OR IGNORE INTO advanced_searches
            (guid, query_type, query, url, title, snippet, source, found_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (guid, query_obj['type'], query_obj['query'], result['url'],
              result['title'], result['snippet'], result['source'], found_at))
        conn.commit()
    except Exception as e:
        print(f"[db] ERROR: {e}", file=sys.stderr)


def scan_guid_advanced(
    guid: str,
    query_types: List[str],
    providers: List[str],
    google_key: str = None,
    google_cx: str = None,
    bing_key: str = None,
    db_path: str = "advanced_search_results.db",
    delay: float = 2.0,
    is_pattern: bool = False
):
    """Scan GUID using advanced search techniques."""

    # Check if this is a partial pattern or full GUID
    if is_pattern or '*' in guid or '?' in guid:
        print(f"[scan] Detected partial GUID pattern: {guid}")
        queries = generate_partial_pattern_queries(guid)
    else:
        queries = generate_guid_search_queries(guid)

    # Filter by requested types
    if query_types and 'all' not in query_types:
        queries = [q for q in queries if q['type'] in query_types]

    conn = init_advanced_results_db(db_path)
    total_results = 0

    print(f"[scan] GUID: {guid}")
    print(f"[scan] Executing {len(queries)} advanced search queries")
    print()

    for i, query_obj in enumerate(queries, 1):
        print(f"[{i}/{len(queries)}] {query_obj['description']}")
        print(f"  Query: {query_obj['query']}")

        results = []

        if 'google' in providers:
            google_results = search_google_advanced(query_obj['query'], google_key, google_cx)
            results.extend(google_results)
            time.sleep(delay)

        if 'bing' in providers:
            bing_results = search_bing_advanced(query_obj['query'], bing_key)
            results.extend(bing_results)
            time.sleep(delay)

        print(f"  Found: {len(results)} results")

        for result in results:
            save_advanced_result(conn, guid, query_obj, result)
            total_results += 1

        print()

    conn.close()

    print(f"[scan] ===== COMPLETE =====")
    print(f"  Total results: {total_results:,}")
    print(f"  Database: {db_path}")
    print()


def show_stats(db_path: str):
    """Show advanced search statistics."""
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM advanced_searches")
    total = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT guid) FROM advanced_searches")
    unique_guids = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT url) FROM advanced_searches")
    unique_urls = cursor.fetchone()[0]

    cursor.execute("SELECT query_type, COUNT(*) FROM advanced_searches GROUP BY query_type")
    by_type = dict(cursor.fetchall())

    cursor.execute("SELECT source, COUNT(*) FROM advanced_searches GROUP BY source")
    by_source = dict(cursor.fetchall())

    conn.close()

    print(f"\n===== ADVANCED SEARCH STATISTICS =====")
    print(f"Database: {db_path}")
    print(f"Total results: {total:,}")
    print(f"Unique GUIDs: {unique_guids:,}")
    print(f"Unique URLs: {unique_urls:,}")

    if by_type:
        print(f"\nBy Query Type:")
        for qtype, count in sorted(by_type.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {qtype}: {count:,}")

    if by_source:
        print(f"\nBy Source:")
        for source, count in sorted(by_source.items()):
            print(f"  {source}: {count:,}")
    print()


def main():
    ap = argparse.ArgumentParser(description="Advanced GUID Search - Use search operators to find GUIDs")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # Search command
    sp = sub.add_parser("search", help="Advanced search for GUID or partial pattern")
    sp.add_argument("guid", help="GUID or pattern (e.g. 09b018fe-6f20-80a5-****-**********)")
    sp.add_argument("--pattern", action="store_true", help="Treat input as partial pattern with wildcards")
    sp.add_argument("--types", default="all",
                    help="Query types (comma-separated or 'all'): exact,wildcard_middle,proximity,in_url,filetype_pdf,site_github,etc")
    sp.add_argument("--providers", default="google,bing", help="Comma-separated: google,bing")
    sp.add_argument("--db", default="advanced_search_results.db", help="Results database")
    sp.add_argument("--delay", type=float, default=2.0, help="Delay between searches")

    # Stats command
    sp = sub.add_parser("stats", help="Show statistics")
    sp.add_argument("--db", default="advanced_search_results.db", help="Results database")

    # List queries command
    sp = sub.add_parser("list-queries", help="List all generated queries for a GUID or pattern")
    sp.add_argument("guid", help="GUID or pattern to generate queries for")
    sp.add_argument("--pattern", action="store_true", help="Treat input as partial pattern with wildcards")

    args = ap.parse_args()

    if args.cmd == "search":
        google_key = os.getenv("GOOGLE_CSE_KEY")
        google_cx = os.getenv("GOOGLE_CSE_CX")
        bing_key = os.getenv("BING_KEY")

        query_types = [t.strip() for t in args.types.split(",") if t.strip()]
        providers = [p.strip() for p in args.providers.split(",") if p.strip()]

        scan_guid_advanced(
            args.guid, query_types, providers,
            google_key, google_cx, bing_key, args.db, args.delay,
            is_pattern=args.pattern
        )

    elif args.cmd == "stats":
        show_stats(args.db)

    elif args.cmd == "list-queries":
        # Auto-detect if it's a pattern or use flag
        is_pattern = args.pattern or '*' in args.guid or '?' in args.guid

        if is_pattern:
            print(f"[pattern] Detected partial GUID pattern")
            queries = generate_partial_pattern_queries(args.guid)
        else:
            queries = generate_guid_search_queries(args.guid)

        print(f"\n===== GENERATED QUERIES FOR {args.guid} =====\n")
        for i, q in enumerate(queries, 1):
            print(f"{i}. {q['description']}")
            print(f"   Type: {q['type']}")
            print(f"   Query: {q['query']}")
            print()


if __name__ == "__main__":
    main()

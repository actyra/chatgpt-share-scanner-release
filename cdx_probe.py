import argparse
import io
import json
import os
import random
import re
import sqlite3
import sys
import time
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional

# Import GUID utilities
from guid_utils import (
    generate_random_guid,
    generate_random_guid_simple,
    generate_uuid8_guid,
    init_guid_database,
    save_tested_guid,
    load_tested_guids,
    get_guid_stats,
    get_hits_from_db,
    search_guid
)

# Fix Windows console encoding issues
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')



try:

    import requests

except ImportError:

    print("Missing dependency: requests. Install with: pip install -r requirements.txt", file=sys.stderr)

    sys.exit(1)



CDX_URL = "https://web.archive.org/cdx/search/cdx"

WAYBACK_SNAPSHOT = "https://web.archive.org/web/{timestamp}/{original}"



SEED_GUIDS = [

    "68e231cc-7f48-8003-8231-96ced16926f9",

    "680b42e5-09b0-8007-b1ba-9425db0caed8",

    "67d2f25f-461c-8001-9b98-7fb37699e135",

    "671ec533-9a24-800e-8873-f5a3782fa294",

    "678fae87-726c-800d-9406-961063ecc5cf",

    "676acefa-8994-8004-a437-fff784b521ed",

    "6738a2fd-1468-800c-b29c-917254e18390",

    "6761d708-ed04-800b-98f4-e17c16cf80b8",

    "6739809a-cc04-800e-a34b-2334927c933c",

    "67e13881-4300-8006-bd0a-678c913d6060",

    "67ac9301-cdd0-800d-821b-a2b1ccba1350",

]



GUID_RE = re.compile(r'\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b')

SHARE_URL_RE = re.compile(r'https?://(?:chatgpt\.com|chat\.openai\.com)/share/[0-9a-fA-F\-]{36}')



def save_text(path: str, content: str):
    """Save text to file, creating parent directories if needed."""
    dir_path = os.path.dirname(path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)



def read_lines(path: str) -> List[str]:
    """Read lines from file."""
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]



def save_json(path: str, data: Any):
    """Save JSON to file, creating parent directories if needed."""
    dir_path = os.path.dirname(path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)



# -------------------- Discovery Providers --------------------



def discover_serpapi(query: str, api_key: str, num: int = 50) -> List[str]:

    """SerpAPI Google results"""

    if not api_key:

        return []

    print("[discover][serpapi] query:", query)

    url = "https://serpapi.com/search.json"

    params = {"q": query, "num": min(num, 100), "api_key": api_key}

    r = requests.get(url, params=params, timeout=30)

    r.raise_for_status()

    data = r.json()

    urls = []

    for res in data.get("organic_results", []):

        link = res.get("link")

        if link:

            urls.append(link)

        for k in ("snippet", "title"):

            txt = res.get(k) or ""

            urls += SHARE_URL_RE.findall(txt)

    print(f"[discover][serpapi] got {len(urls)} urls")

    return urls



def discover_bing(query: str, api_key: str, count: int = 50) -> List[str]:

    """Bing Web Search API"""

    if not api_key:

        return []

    print("[discover][bing] query:", query)

    url = "https://api.bing.microsoft.com/v7.0/search"

    headers = {"Ocp-Apim-Subscription-Key": api_key}

    params = {"q": query, "count": min(count, 50)}

    r = requests.get(url, headers=headers, params=params, timeout=30)

    r.raise_for_status()

    data = r.json()

    urls = []

    web = data.get("webPages", {})

    items = web.get("value", []) if isinstance(web, dict) else []

    for it in items:

        link = it.get("url")

        if link:

            urls.append(link)

        for k in ("snippet", "name"):

            txt = it.get(k) or ""

            urls += SHARE_URL_RE.findall(txt)

    print(f"[discover][bing] got {len(urls)} urls")

    return urls



def discover_google_cse(query: str, api_key: str, cx: str, num: int = 10) -> List[str]:

    """Google Custom Search JSON API"""

    if not api_key or not cx:

        return []

    print("[discover][google] query:", query)

    urls = []

    start = 1

    while len(urls) < num and start <= 91:

        params = {"key": api_key, "cx": cx, "q": query, "start": start}

        r = requests.get("https://www.googleapis.com/customsearch/v1", params=params, timeout=30)

        r.raise_for_status()

        data = r.json()

        items = data.get("items") or []

        for it in items:

            link = it.get("link")

            if link:

                urls.append(link)

            for k in ("snippet", "title"):

                txt = it.get(k) or ""

                urls += SHARE_URL_RE.findall(txt)

        if not items:

            break

        start += 10

        time.sleep(0.3)

    print(f"[discover][google] got {len(urls)} urls")

    return urls



def discover_brave(query: str, api_key: str, count: int = 50) -> List[str]:

    """Brave Search API"""

    if not api_key:

        return []

    print("[discover][brave] query:", query)

    url = "https://api.search.brave.com/res/v1/web/search"

    headers = {"X-Subscription-Token": api_key}

    params = {"q": query, "count": min(count, 50)}

    r = requests.get(url, headers=headers, params=params, timeout=30)

    r.raise_for_status()

    data = r.json()

    urls = []

    for it in data.get("web", {}).get("results", []):

        link = it.get("url")

        if link:

            urls.append(link)

        for k in ("title", "description"):

            txt = it.get(k) or ""

            urls += SHARE_URL_RE.findall(txt)

    print(f"[discover][brave] got {len(urls)} urls")

    return urls



def discover_duckduckgo_html(query: str, num: int = 50) -> List[str]:

    """Best-effort HTML fetch for DuckDuckGo (non-API)."""

    print("[discover][duck] query:", query)

    urls = []

    try:

        r = requests.get("https://html.duckduckgo.com/html/", params={"q": query}, timeout=30, headers={"User-Agent":"Mozilla/5.0"})

        r.raise_for_status()

        html = r.text

        urls += SHARE_URL_RE.findall(html)

        for m in re.finditer(r'href="([^"]+)"', html):

            href = m.group(1)

            if href.startswith("http"):

                urls.append(href)

    except Exception as e:

        print("[discover][duck] ERROR:", e, file=sys.stderr)

    print(f"[discover][duck] got {len(urls)} urls (may include non-share URLs)")

    return urls



def discover_cdx_direct(year_from: int = 2023, year_to: int = 2025, limit: int = 10000) -> List[str]:
    """Direct CDX API scanning for archived share URLs (no search API needed)."""
    print(f"[discover][cdx] Scanning Wayback CDX from {year_from} to {year_to}, limit={limit}")

    urls = []
    domains = ["chatgpt.com/share/", "chat.openai.com/share/"]

    for domain in domains:
        try:
            params = {
                "url": domain,
                "matchType": "prefix",
                "output": "json",
                "fl": "original,timestamp",
                "from": str(year_from),
                "to": str(year_to),
                "limit": str(limit),
                "collapse": "urlkey"  # Deduplicate by URL
            }

            r = requests.get(CDX_URL, params=params, timeout=90)
            r.raise_for_status()

            data = r.json() if r.text.strip() else []

            count_before = len(urls)
            if data and len(data) > 1:  # Skip header row
                for row in data[1:]:
                    try:
                        original_url = row[0]
                        # Filter for actual GUID patterns, ignore placeholders and CSS variables
                        if GUID_RE.search(original_url) and SHARE_URL_RE.search(original_url):
                            # Normalize URL (remove query params for deduplication)
                            clean_url = original_url.split('?')[0]
                            urls.append(clean_url)
                    except (IndexError, TypeError):
                        continue

            found = len(urls) - count_before
            print(f"[discover][cdx] Found {found} URLs from {domain}")
            time.sleep(1)  # Be respectful to CDX API

        except Exception as e:
            print(f"[discover][cdx] ERROR for {domain}: {e}", file=sys.stderr)

    # Deduplicate
    urls = list(set(urls))
    print(f"[discover][cdx] Total: {len(urls)} unique share URLs")
    return urls



def discover_commoncrawl(query: str = "chatgpt.com/share", limit: int = 100) -> List[str]:
    """Search Common Crawl index for share URLs.

    Note: Common Crawl may have limited coverage of ChatGPT share URLs.
    CDX (Wayback) is generally more reliable for this use case.
    """
    print(f"[discover][commoncrawl] Searching for: {query}")
    print(f"[discover][commoncrawl] Note: CC may have limited ChatGPT share coverage. CDX recommended.")

    urls = []

    try:
        # Get latest Common Crawl index
        index_url = "https://index.commoncrawl.org/collinfo.json"
        r = requests.get(index_url, timeout=30)
        r.raise_for_status()
        indexes = r.json()

        if not indexes:
            print("[discover][commoncrawl] No indexes found")
            return urls

        # Try multiple recent indexes
        for idx_info in indexes[:3]:  # Try 3 most recent
            latest_index = idx_info['cdx-api']
            print(f"[discover][commoncrawl] Trying index: {idx_info['id']}")

            # Query the index with URL prefix
            params = {
                "url": f"{query}/*",
                "output": "json",
                "limit": limit
            }

            try:
                r = requests.get(latest_index, params=params, timeout=60)
                r.raise_for_status()

                # Parse NDJSON response
                for line in r.text.strip().split('\n'):
                    if not line:
                        continue
                    try:
                        record = json.loads(line)
                        url = record.get('url', '')
                        if GUID_RE.search(url) and SHARE_URL_RE.search(url):
                            urls.append(url)
                    except json.JSONDecodeError:
                        continue

                if urls:
                    break  # Stop if we found results

            except Exception as e:
                print(f"[discover][commoncrawl] Skipping index {idx_info['id']}: {e}", file=sys.stderr)
                continue

        urls = list(set(urls))
        print(f"[discover][commoncrawl] Found {len(urls)} unique share URLs")

    except Exception as e:
        print(f"[discover][commoncrawl] ERROR: {e}", file=sys.stderr)

    return urls



def discover_reddit(query: str, limit: int = 100, api_key: str = None) -> List[str]:
    """Search Reddit for ChatGPT share links."""
    print(f"[discover][reddit] Searching for: {query}")

    urls = []

    try:
        # Using Pushshift API (free, no key needed, but may be rate limited)
        # Alternative: Official Reddit API requires OAuth

        pushshift_url = "https://api.pushshift.io/reddit/search/submission"
        params = {
            "q": query,
            "size": min(limit, 100),
            "sort": "desc",
            "sort_type": "created_utc"
        }

        r = requests.get(pushshift_url, params=params, timeout=30)
        r.raise_for_status()

        data = r.json()
        for post in data.get('data', []):
            # Check title, selftext, and url
            for field in ['title', 'selftext', 'url']:
                text = post.get(field, '')
                urls += SHARE_URL_RE.findall(str(text))

        print(f"[discover][reddit] Found {len(urls)} share URLs")

    except Exception as e:
        print(f"[discover][reddit] ERROR: {e}", file=sys.stderr)
        print("[discover][reddit] Note: Pushshift API may be unreliable. Consider using official Reddit API.", file=sys.stderr)

    return urls



def discover_github(query: str = "chatgpt.com/share", api_key: str = None, limit: int = 100) -> List[str]:
    """Search GitHub code for embedded ChatGPT share links."""
    print(f"[discover][github] Searching code for: {query}")

    urls = []

    try:
        # GitHub Code Search API
        search_url = "https://api.github.com/search/code"
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "ChatGPT-Share-Scanner"
        }

        if api_key:
            headers["Authorization"] = f"token {api_key}"

        params = {
            "q": query,
            "per_page": min(limit, 100)
        }

        r = requests.get(search_url, headers=headers, params=params, timeout=30)
        r.raise_for_status()

        data = r.json()

        for item in data.get('items', []):
            # Get the file content
            try:
                content_url = item.get('url')
                if content_url:
                    cr = requests.get(content_url, headers=headers, timeout=20)
                    cr.raise_for_status()

                    content_data = cr.json()
                    content = content_data.get('content', '')

                    # Content is base64 encoded
                    import base64
                    try:
                        decoded = base64.b64decode(content).decode('utf-8', errors='ignore')
                        urls += SHARE_URL_RE.findall(decoded)
                    except Exception:
                        pass

                    time.sleep(0.5)  # Rate limiting

            except Exception as e:
                print(f"[discover][github] ERROR fetching file: {e}", file=sys.stderr)
                continue

        print(f"[discover][github] Found {len(urls)} share URLs")

        if not api_key:
            print("[discover][github] Note: Unauthenticated requests are rate-limited. Use GITHUB_TOKEN for better limits.", file=sys.stderr)

    except Exception as e:
        print(f"[discover][github] ERROR: {e}", file=sys.stderr)

    return urls



def discover_sitemap(domain: str = "chatgpt.com", pattern: str = "/share/") -> List[str]:
    """Parse sitemaps to discover share URLs."""
    print(f"[discover][sitemap] Parsing sitemap for: {domain}")

    urls = []
    sitemap_urls = [
        f"https://{domain}/sitemap.xml",
        f"https://{domain}/sitemap_index.xml",
        f"https://{domain}/robots.txt"  # Check robots.txt for sitemap references
    ]

    try:
        sess = requests.Session()
        sess.headers.update({"User-Agent": "Mozilla/5.0"})

        # First try to find sitemap from robots.txt
        try:
            r = sess.get(f"https://{domain}/robots.txt", timeout=20)
            if r.status_code == 200:
                for line in r.text.split('\n'):
                    if line.lower().startswith('sitemap:'):
                        sitemap_url = line.split(':', 1)[1].strip()
                        if sitemap_url not in sitemap_urls:
                            sitemap_urls.append(sitemap_url)
        except Exception:
            pass

        # Parse each sitemap
        for sitemap_url in sitemap_urls:
            try:
                r = sess.get(sitemap_url, timeout=30)
                if r.status_code != 200:
                    continue

                content = r.text

                # Extract URLs from XML
                # Look for <loc> tags
                for match in re.finditer(r'<loc>([^<]+)</loc>', content):
                    url = match.group(1).strip()

                    # Check if it's a share URL
                    if SHARE_URL_RE.search(url):
                        urls.append(url)

                    # If it's another sitemap, could recursively parse it
                    elif url.endswith('.xml') and 'sitemap' in url.lower():
                        print(f"[discover][sitemap] Found nested sitemap: {url}")

                time.sleep(0.3)

            except Exception as e:
                print(f"[discover][sitemap] ERROR parsing {sitemap_url}: {e}", file=sys.stderr)
                continue

        print(f"[discover][sitemap] Found {len(urls)} share URLs")

    except Exception as e:
        print(f"[discover][sitemap] ERROR: {e}", file=sys.stderr)

    return urls



def normalize_and_filter_share_urls(urls: List[str]) -> List[str]:

    out = []

    for u in urls:

        if not u:

            continue

        # decode simple redirect patterns

        u = re.sub(r'^https?://r\.search\.yahoo\.com/.*?RU=(https?%3A%2F%2F.*?)&.*', lambda m: requests.utils.unquote(m.group(1)), u)

        m = SHARE_URL_RE.search(u)

        if m:

            out.append(m.group(0))

    return sorted(set(out))



def extract_guids_from_urls(urls: List[str]) -> List[str]:

    guids = []

    for u in urls:

        m = GUID_RE.search(u)

        if m:

            guids.append(m.group(0))

    return sorted(set(guids))



# -------------------- CDX + HEAD + FETCH + GREP --------------------



def cdx_query(domains: List[str], year_from: int, year_to: int, limit: int, status_filter: str, collapse: str) -> List[List[str]]:

    rows: List[List[str]] = []

    for domain in domains:

        params = {

            "url": f"{domain}",

            "matchType": "prefix",

            "output": "json",

            "fl": "original,timestamp,statuscode,mimetype",

            "from": str(year_from),

            "to": str(year_to),

            "limit": str(limit),

        }

        if status_filter:

            params["filter"] = status_filter

        if collapse:

            params["collapse"] = collapse

        print(f"[cdx-list] Querying CDX for: {domain} {year_from}-{year_to} limit={limit} filter={status_filter} collapse={collapse}")

        r = requests.get(CDX_URL, params=params, timeout=30)

        r.raise_for_status()

        try:

            data = r.json()

        except Exception as e:

            print(f"[cdx-list] Warning: non-JSON response for {domain}: {e}", file=sys.stderr)

            data = []

        if data:

            print(f"[cdx-list] Returned {len(data)-1} captures")

            rows.extend(data)

    return rows



def build_snapshots(cdx_rows: List[List[str]]) -> List[str]:

    if not cdx_rows:

        return []

    snapshots = []

    header = cdx_rows[0]

    idx_original = header.index("original") if "original" in header else 0

    idx_timestamp = header.index("timestamp") if "timestamp" in header else 1

    for row in cdx_rows[1:]:

        try:

            original = row[idx_original]

            ts = row[idx_timestamp]

            snapshots.append(WAYBACK_SNAPSHOT.format(timestamp=ts, original=original))

        except Exception:

            continue

    return snapshots



def head_check(ids: List[str], host="https://chatgpt.com") -> Dict[str, Dict[str, Any]]:

    results = {}

    sess = requests.Session()

    for gid in ids:

        url = f"{host}/share/{gid}"

        try:

            resp = sess.get(url, allow_redirects=False, timeout=20)

            status = resp.status_code

            loc = resp.headers.get("location") or resp.headers.get("Location")

            results[gid] = {"url": url, "status": status, "location": loc}

            print(f"[head-check] {status} {url} -> {loc or ''}")

            time.sleep(0.2)

        except Exception as e:

            results[gid] = {"url": url, "error": str(e)}

            print(f"[head-check] ERROR {url}: {e}", file=sys.stderr)

    return results



def fetch_urls(urls: List[str], out_dir: str, delay: float = 0.4):

    os.makedirs(out_dir, exist_ok=True)

    sess = requests.Session()

    for i, url in enumerate(urls, 1):

        fname = re.sub(r'[^A-Za-z0-9_.-]+', '_', url) + ".html"

        path = os.path.join(out_dir, fname)

        if os.path.exists(path):

            print(f"[fetch] exists {path}")

            continue

        try:

            r = sess.get(url, timeout=30)

            with open(path, "wb") as f:

                f.write(r.content)

            print(f"[fetch] {i}/{len(urls)} -> {path} [{len(r.content)} bytes]")

        except Exception as e:

            print(f"[fetch] ERROR {url}: {e}", file=sys.stderr)

        time.sleep(delay)



def grep_dir(directory: str, keywords: List[str]):

    pat = re.compile("|".join(re.escape(k) for k in keywords), re.IGNORECASE) if keywords else None

    hits = 0

    for root, _, files in os.walk(directory):

        for fn in files:

            if not fn.lower().endswith((".html", ".htm", ".txt", ".json")):

                continue

            path = os.path.join(root, fn)

            try:

                with open(path, "r", encoding="utf-8", errors="ignore") as f:

                    for ln, line in enumerate(f, 1):

                        if not pat or pat.search(line):

                            snippet = line.strip()

                            print(f"[grep] {path}:{ln}: {snippet[:180]}")

                            hits += 1

            except Exception as e:

                print(f"[grep] ERROR {path}: {e}", file=sys.stderr)

    print(f"[grep] Done. Total matches: {hits}")



# -------------------- GUID BRUTE-FORCE --------------------
# Note: GUID generation and database functions are imported from guid_utils.py



def brute_force_guids(
    attempts: int,
    delay: float = 0.3,
    output_file: str = "discovered_shares.txt",
    stats_file: str = "brute_force_stats.json",
    resume: bool = False,
    pattern: str = "random",
    guid_db: str = "tested_guids.db"
) -> Dict[str, Any]:
    """
    Brute-force discovery by testing synthetic GUID-formatted strings.

    Generates random GUID-formatted test patterns and checks if they correspond
    to actual ChatGPT share URLs. These are NOT real GUIDs - they're random
    strings in GUID format used for testing.

    Args:
        attempts: Number of synthetic GUID patterns to test
        delay: Delay between requests (seconds)
        output_file: File to save discovered shares
        stats_file: File to save statistics
        resume: Resume from previous stats file
        pattern: 'random' (fully random hex) or 'uuid4' (UUID v4 compliant format)
        guid_db: Database file to track all tested GUID patterns

    Returns:
        Dictionary with statistics
    """

    stats = {
        "total_attempts": 0,
        "hits": 0,
        "misses": 0,
        "deleted": 0,
        "errors": 0,
        "hit_rate": 0.0,
        "discovered_guids": [],
        "start_time": datetime.utcnow().isoformat(),
        "last_updated": None
    }

    # Resume from previous run if requested
    if resume and os.path.exists(stats_file):
        try:
            with open(stats_file, "r", encoding="utf-8") as f:
                stats = json.load(f)
            print(f"[brute-force] Resuming from {stats['total_attempts']} previous attempts")
            print(f"[brute-force] Previous stats: {stats['hits']} hits, {stats['misses']} misses")
        except Exception as e:
            print(f"[brute-force] Could not load stats file: {e}", file=sys.stderr)

    # Initialize database for tracking tested GUIDs
    db_conn = init_guid_database(guid_db)

    # Load all previously tested GUIDs from database to avoid retesting
    tested_guids = load_tested_guids(guid_db)
    print(f"[brute-force] Loaded {len(tested_guids):,} previously tested GUIDs from database")

    # Also load existing discoveries
    if os.path.exists(output_file):
        discovered = set(read_lines(output_file))
        print(f"[brute-force] Loaded {len(discovered)} existing discoveries from file")

    sess = requests.Session()
    discovered_this_run = []

    print(f"[brute-force] Starting brute-force with {attempts} attempts")
    print(f"[brute-force] Pattern: {pattern}")
    print(f"[brute-force] Delay: {delay}s between requests")
    print(f"[brute-force] Database: {guid_db}")
    print()

    try:
        for i in range(attempts):
            # Generate synthetic GUID based on pattern
            if pattern == "uuid4":
                guid = generate_random_guid()
            elif pattern == "uuid8":
                guid = generate_uuid8_guid()
            else:  # random
                guid = generate_random_guid_simple()

            # Skip if already tested (in database)
            if guid in tested_guids:
                continue

            url = f"https://chatgpt.com/share/{guid}"

            try:
                # GET request to check content (not just status)
                resp = sess.get(url, allow_redirects=False, timeout=10)
                status = resp.status_code

                stats["total_attempts"] += 1

                # Check if share is actually accessible (not deleted/private)
                is_deleted = "Can&#x27;t load shared conversation" in resp.text or "Can't load shared conversation" in resp.text

                # Save to database - all tested GUIDs
                save_tested_guid(db_conn, guid, status, pattern)
                tested_guids.add(guid)

                if status == 200 and not is_deleted:
                    # HIT! Found an ACCESSIBLE share
                    stats["hits"] += 1
                    stats["discovered_guids"].append(guid)
                    discovered_this_run.append(guid)

                    print(f"[brute-force] ✓✓✓ HIT #{stats['hits']} ✓✓✓ - {url} (attempt {stats['total_attempts']}) [ACCESSIBLE]")

                    # Append to output file immediately
                    with open(output_file, "a", encoding="utf-8") as f:
                        f.write(f"https://chatgpt.com/share/{guid}\n")

                elif status == 200 and is_deleted:
                    # Valid URL but content deleted/private
                    stats["deleted"] += 1
                    print(f"[brute-force] Found URL (deleted/private): {url} (attempt {stats['total_attempts']})", flush=True)

                elif status == 404:
                    stats["misses"] += 1
                    # Show progress every 10 attempts instead of 100
                    if stats["total_attempts"] % 10 == 0:
                        rate = stats['hits']/stats['total_attempts']*100 if stats['total_attempts'] > 0 else 0
                        print(f"[brute-force] {stats['total_attempts']:,} attempts | Hits: {stats['hits']} | Misses: {stats['misses']:,} | Rate: {rate:.6f}%", flush=True)
                else:
                    # Other status codes (302, 403, etc.)
                    stats["misses"] += 1
                    print(f"[brute-force] Status {status} for {guid}")

                time.sleep(delay)

            except Exception as e:
                stats["errors"] += 1
                if stats["errors"] % 10 == 0:
                    print(f"[brute-force] ERROR: {e}", file=sys.stderr)
                time.sleep(delay)

            # Save stats periodically
            if stats["total_attempts"] % 50 == 0:
                stats["last_updated"] = datetime.utcnow().isoformat()
                stats["hit_rate"] = stats["hits"] / stats["total_attempts"] if stats["total_attempts"] > 0 else 0
                save_json(stats_file, stats)

    except KeyboardInterrupt:
        print("\n[brute-force] Interrupted by user")

    # Close database connection
    db_conn.close()

    # Final stats
    stats["last_updated"] = datetime.utcnow().isoformat()
    stats["hit_rate"] = stats["hits"] / stats["total_attempts"] if stats["total_attempts"] > 0 else 0
    save_json(stats_file, stats)

    print(f"\n[brute-force] ===== FINAL STATISTICS =====")
    print(f"  Total attempts: {stats['total_attempts']:,}")
    print(f"  Accessible shares (200 + content): {stats['hits']:,}")
    print(f"  Deleted/Private (200 + no content): {stats.get('deleted', 0):,}")
    print(f"  Misses (404): {stats['misses']:,}")
    print(f"  Errors: {stats['errors']:,}")
    print(f"  Accessible hit rate: {stats['hit_rate']*100:.6f}%")
    print(f"  Discovered this run: {len(discovered_this_run)}")
    print(f"  Saved to: {output_file}")
    print(f"  Stats saved to: {stats_file}")
    print(f"  Database: {guid_db} ({len(tested_guids):,} total tested GUIDs)")

    return stats



# -------------------- SEARCH ENGINE --------------------



def init_database(db_path: str) -> sqlite3.Connection:
    """Initialize SQLite database with FTS5 for full-text search."""
    # Create parent directory if needed
    dir_path = os.path.dirname(db_path)
    if dir_path:
        os.makedirs(dir_path, exist_ok=True)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Create tables
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS shares (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE NOT NULL,
            guid TEXT,
            status INTEGER,
            fetched_at TEXT,
            content_length INTEGER,
            title TEXT,
            content TEXT,
            error TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_guid ON shares(guid);
        CREATE INDEX IF NOT EXISTS idx_status ON shares(status);
        CREATE INDEX IF NOT EXISTS idx_fetched ON shares(fetched_at);

        -- Full-text search table
        CREATE VIRTUAL TABLE IF NOT EXISTS shares_fts USING fts5(
            url,
            guid,
            title,
            content,
            content='shares',
            content_rowid='id'
        );

        -- Triggers to keep FTS in sync
        CREATE TRIGGER IF NOT EXISTS shares_ai AFTER INSERT ON shares BEGIN
            INSERT INTO shares_fts(rowid, url, guid, title, content)
            VALUES (new.id, new.url, new.guid, new.title, new.content);
        END;

        CREATE TRIGGER IF NOT EXISTS shares_au AFTER UPDATE ON shares BEGIN
            UPDATE shares_fts SET url = new.url, guid = new.guid, title = new.title, content = new.content
            WHERE rowid = new.id;
        END;

        CREATE TRIGGER IF NOT EXISTS shares_ad AFTER DELETE ON shares BEGIN
            DELETE FROM shares_fts WHERE rowid = old.id;
        END;
    """)

    conn.commit()
    return conn



def extract_content_from_html(html: str, url: str) -> Dict[str, Any]:
    """Extract conversation content from ChatGPT share page HTML."""
    result = {
        "title": "",
        "content": "",
        "messages": []
    }

    try:
        # Try to extract title
        title_match = re.search(r'<title>([^<]+)</title>', html, re.IGNORECASE)
        if title_match:
            result["title"] = title_match.group(1).strip()

        # Try to find JSON data in script tags (ChatGPT often embeds data this way)
        script_pattern = r'<script[^>]*>.*?</script>'
        scripts = re.findall(script_pattern, html, re.DOTALL | re.IGNORECASE)

        for script in scripts:
            # Look for JSON data
            if 'serverResponse' in script or 'props' in script:
                try:
                    # Try to extract JSON
                    json_match = re.search(r'({["\'].*["\']:\s*[{\[].*})', script)
                    if json_match:
                        data = json.loads(json_match.group(1))
                        # This is a simplified extraction - actual structure may vary
                        if isinstance(data, dict):
                            result["content"] += json.dumps(data, indent=2)
                except:
                    pass

        # Extract visible text content (fallback)
        # Remove script and style tags
        text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', text)
        # Clean up whitespace
        text = re.sub(r'\s+', ' ', text).strip()

        if not result["content"]:
            result["content"] = text

        # Extract apparent message-like structures
        message_patterns = [
            r'(?:user|assistant|system):\s*([^\n]+)',
            r'"content":\s*"([^"]+)"',
        ]

        for pattern in message_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            result["messages"].extend(matches)

    except Exception as e:
        print(f"[extract] ERROR parsing {url}: {e}", file=sys.stderr)

    return result



def index_urls(db_path: str, urls: List[str], delay: float = 0.5, max_urls: int = None):
    """Fetch and index URLs into the database."""
    conn = init_database(db_path)
    sess = requests.Session()

    if max_urls:
        urls = urls[:max_urls]

    indexed = 0
    skipped = 0
    errors = 0

    for i, url in enumerate(urls, 1):
        # Check if already indexed
        cursor = conn.execute("SELECT id FROM shares WHERE url = ?", (url,))
        if cursor.fetchone():
            skipped += 1
            print(f"[index] {i}/{len(urls)} SKIP {url} (already indexed)")
            continue

        try:
            print(f"[index] {i}/{len(urls)} Fetching {url}")

            r = sess.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})

            # Extract GUID from URL
            guid_match = GUID_RE.search(url)
            guid = guid_match.group(0) if guid_match else None

            # Extract content
            extracted = extract_content_from_html(r.text, url)

            # Insert into database
            conn.execute("""
                INSERT INTO shares (url, guid, status, fetched_at, content_length, title, content)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                url,
                guid,
                r.status_code,
                datetime.utcnow().isoformat(),
                len(r.text),
                extracted["title"],
                extracted["content"][:50000]  # Limit content size
            ))

            conn.commit()
            indexed += 1

            time.sleep(delay)

        except Exception as e:
            errors += 1
            print(f"[index] ERROR {url}: {e}", file=sys.stderr)

            # Record error
            try:
                conn.execute("""
                    INSERT INTO shares (url, guid, status, fetched_at, error)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    url,
                    guid if 'guid' in locals() else None,
                    0,
                    datetime.utcnow().isoformat(),
                    str(e)[:500]
                ))
                conn.commit()
            except:
                pass

    conn.close()

    print(f"\n[index] Summary:")
    print(f"  Indexed: {indexed}")
    print(f"  Skipped: {skipped}")
    print(f"  Errors: {errors}")
    print(f"  Total: {len(urls)}")



def search_database(db_path: str, query: str, limit: int = 50) -> List[Dict]:
    """Search the indexed database."""
    if not os.path.exists(db_path):
        print(f"[search] ERROR: Database not found at {db_path}")
        return []

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    results = []

    try:
        # FTS5 search
        cursor = conn.execute("""
            SELECT
                s.url,
                s.guid,
                s.title,
                s.status,
                s.fetched_at,
                snippet(shares_fts, 3, '<mark>', '</mark>', '...', 32) as snippet
            FROM shares_fts
            JOIN shares s ON shares_fts.rowid = s.id
            WHERE shares_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """, (query, limit))

        results = [dict(row) for row in cursor.fetchall()]

    except Exception as e:
        print(f"[search] ERROR: {e}", file=sys.stderr)
        print(f"[search] Trying simple LIKE search instead...")

        # Fallback to LIKE search
        try:
            cursor = conn.execute("""
                SELECT url, guid, title, status, fetched_at
                FROM shares
                WHERE title LIKE ? OR url LIKE ?
                LIMIT ?
            """, (f"%{query}%", f"%{query}%", limit))

            results = [dict(row) for row in cursor.fetchall()]
        except Exception as e2:
            print(f"[search] ERROR: {e2}", file=sys.stderr)

    conn.close()
    return results



def database_stats(db_path: str):
    """Show database statistics."""
    if not os.path.exists(db_path):
        print(f"[stats] ERROR: Database not found at {db_path}")
        return

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # Total shares
    total = conn.execute("SELECT COUNT(*) as count FROM shares").fetchone()["count"]

    # By status
    status_counts = conn.execute("""
        SELECT status, COUNT(*) as count
        FROM shares
        GROUP BY status
        ORDER BY count DESC
    """).fetchall()

    # Date range
    date_range = conn.execute("""
        SELECT MIN(fetched_at) as first, MAX(fetched_at) as last
        FROM shares
        WHERE fetched_at IS NOT NULL
    """).fetchone()

    # Database size
    db_size = os.path.getsize(db_path) / (1024 * 1024)  # MB

    print(f"\n[stats] Database Statistics ({db_path})")
    print(f"  Total indexed: {total:,}")
    print(f"  Database size: {db_size:.2f} MB")

    if date_range["first"]:
        print(f"  Date range: {date_range['first'][:10]} to {date_range['last'][:10]}")

    print(f"\n  Status breakdown:")
    for row in status_counts:
        status = row["status"]
        count = row["count"]
        status_desc = "Success" if status == 200 else "Not Found" if status == 404 else "Error" if status == 0 else f"HTTP {status}"
        print(f"    {status_desc}: {count:,}")

    conn.close()



def main():
    ap = argparse.ArgumentParser(description="ChatGPT Share Scanner v2 (Discovery + CDX + Headers + Snapshot Grep)")

    sub = ap.add_subparsers(dest="cmd", required=True)



    sp = sub.add_parser("discover", help="Discover share URLs via web search providers")

    sp.add_argument("--query", required=False, help="Search query, e.g. 'site:chatgpt.com/share proposal'")

    sp.add_argument("--providers", default="all", help="Comma list from: serpapi,bing,google,brave,duck,cdx,commoncrawl,reddit,github,sitemap OR 'all' for everything")

    sp.add_argument("--limit", type=int, default=100, help="Result target per provider (where supported)")

    sp.add_argument("--year-from", type=int, default=2023, help="Year range start for CDX/archive methods")

    sp.add_argument("--year-to", type=int, default=2025, help="Year range end for CDX/archive methods")

    sp.add_argument("--out", default="found_urls.txt")

    sp.add_argument("--no-duck", action="store_true", help="Disable DuckDuckGo scraping fallback")



    sp = sub.add_parser("extract-guids", help="Extract GUIDs from a list of URLs/text")

    sp.add_argument("--urls", required=True, help="Text file with one URL or line per entry (raw SERP output ok)")

    sp.add_argument("--out", default="guids.txt")



    sp = sub.add_parser("seed", help="Write seed GUIDs to a file")

    sp.add_argument("--out", default="seed_ids.txt")



    sp = sub.add_parser("head-check", help="HEAD/GET-headers for share GUIDs (existence test)")

    sp.add_argument("--ids", help="File with one GUID per line; if omitted, uses seed set")

    sp.add_argument("--host", default="https://chatgpt.com")

    sp.add_argument("--out", default="head_results.json")



    sp = sub.add_parser("cdx-list", help="List archived share URLs via CDX")

    sp.add_argument("--from", dest="year_from", type=int, default=2025)

    sp.add_argument("--to", dest="year_to", type=int, default=2025)

    sp.add_argument("--limit", type=int, default=2000)

    sp.add_argument("--collapse", default="original")

    sp.add_argument("--status", default="statuscode:200")

    sp.add_argument("--out", default="cdx.json")



    sp = sub.add_parser("build-snapshots", help="Build snapshot URLs from CDX JSON")

    sp.add_argument("--cdx", required=True, help="CDX JSON file from cdx-list")

    sp.add_argument("--out", default="snapshots.txt")



    sp = sub.add_parser("fetch", help="Fetch snapshot URLs to a folder")

    sp.add_argument("--urls", required=True, help="Text file with snapshot URLs (one per line)")

    sp.add_argument("--dir", dest="out_dir", default="downloaded")

    sp.add_argument("--delay", type=float, default=0.4)



    sp = sub.add_parser("grep", help="Grep downloaded files for keywords")

    sp.add_argument("--dir", dest="in_dir", default="downloaded")

    sp.add_argument("--keywords", required=False, default="", help="Comma-separated keywords")



    sp = sub.add_parser("index", help="Index URLs into searchable database")

    sp.add_argument("--urls", required=True, help="Text file with URLs (one per line)")

    sp.add_argument("--db", default="chatgpt_shares.db", help="Database file path")

    sp.add_argument("--delay", type=float, default=0.5, help="Delay between requests (seconds)")

    sp.add_argument("--limit", type=int, help="Maximum number of URLs to index")



    sp = sub.add_parser("search", help="Search indexed database for keywords")

    sp.add_argument("--query", required=True, help="Search query (FTS5 syntax supported)")

    sp.add_argument("--db", default="chatgpt_shares.db", help="Database file path")

    sp.add_argument("--limit", type=int, default=50, help="Maximum results to return")

    sp.add_argument("--json", action="store_true", help="Output as JSON")



    sp = sub.add_parser("stats", help="Show database statistics")

    sp.add_argument("--db", default="chatgpt_shares.db", help="Database file path")



    sp = sub.add_parser("brute-force", help="Brute-force discover shares by testing random GUIDs")

    sp.add_argument("--attempts", type=int, default=1000, help="Number of random GUIDs to test")

    sp.add_argument("--delay", type=float, default=0.3, help="Delay between requests (seconds)")

    sp.add_argument("--pattern", choices=["random", "uuid4", "uuid8"], default="random", help="GUID pattern: 'random', 'uuid4', or 'uuid8' (ChatGPT pattern)")

    sp.add_argument("--out", default="discovered_shares.txt", help="Output file for discovered shares")

    sp.add_argument("--stats", default="brute_force_stats.json", help="Statistics file")

    sp.add_argument("--resume", action="store_true", help="Resume from previous run")

    sp.add_argument("--guid-db", default="tested_guids.db", help="Database file for tracking all tested GUIDs")



    sp = sub.add_parser("guid-stats", help="Show statistics from tested GUIDs database")

    sp.add_argument("--db", default="tested_guids.db", help="GUID database file path")

    sp.add_argument("--json", action="store_true", help="Output as JSON")



    sp = sub.add_parser("discover-pipeline", help="Discover → extract → head-check → cdx → build → fetch → grep")

    sp.add_argument("--query", required=False, help="Search query (optional, defaults to 'chatgpt.com/share')")

    sp.add_argument("--providers", default="all", help="Comma list from: serpapi,bing,google,brave,duck,cdx,commoncrawl,reddit,github,sitemap OR 'all'")

    sp.add_argument("--limit", type=int, default=100)

    sp.add_argument("--from", dest="year_from", type=int, default=2025)

    sp.add_argument("--to", dest="year_to", type=int, default=2025)

    sp.add_argument("--cdx-limit", type=int, default=2000)

    sp.add_argument("--fetch-limit", type=int, default=50)

    sp.add_argument("--delay", type=float, default=0.4)

    sp.add_argument("--keywords", default="proposal")

    sp.add_argument("--out-dir", dest="out_dir", default="downloaded")



    args = ap.parse_args()



    serpapi_key = os.getenv("SERPAPI_KEY")

    bing_key = os.getenv("BING_KEY")

    google_key = os.getenv("GOOGLE_CSE_KEY")

    google_cx  = os.getenv("GOOGLE_CSE_CX")

    brave_key  = os.getenv("BRAVE_KEY")

    reddit_key = os.getenv("REDDIT_KEY")

    github_key = os.getenv("GITHUB_TOKEN")



    if args.cmd == "discover":

        provider_list = args.providers.strip()

        if provider_list == "all":

            providers = ["serpapi", "bing", "google", "brave", "duck", "cdx", "commoncrawl", "reddit", "github", "sitemap"]

        else:

            providers = [p.strip() for p in provider_list.split(",") if p.strip()]



        urls = []

        query = args.query or "chatgpt.com/share"



        # Traditional search APIs

        if "serpapi" in providers:

            urls += discover_serpapi(query, serpapi_key, num=args.limit)

        if "bing" in providers:

            urls += discover_bing(query, bing_key, count=args.limit)

        if "google" in providers:

            urls += discover_google_cse(query, google_key, google_cx, num=args.limit)

        if "brave" in providers:

            urls += discover_brave(query, brave_key, count=args.limit)

        if "duck" in providers and not args.no_duck:

            urls += discover_duckduckgo_html(query, num=args.limit)



        # New discovery methods

        if "cdx" in providers:

            urls += discover_cdx_direct(year_from=args.year_from, year_to=args.year_to, limit=args.limit * 10)

        if "commoncrawl" in providers:

            urls += discover_commoncrawl(query=query, limit=args.limit)

        if "reddit" in providers:

            urls += discover_reddit(query=query, limit=args.limit, api_key=reddit_key)

        if "github" in providers:

            urls += discover_github(query=query, api_key=github_key, limit=args.limit)

        if "sitemap" in providers:

            urls += discover_sitemap(domain="chatgpt.com")

            urls += discover_sitemap(domain="chat.openai.com")



        normalized = normalize_and_filter_share_urls(urls)

        save_text(args.out, "\n".join(normalized))

        print(f"[discover] Saved {len(normalized)} normalized share URLs to {args.out}")



    elif args.cmd == "extract-guids":

        raw = read_lines(args.urls)

        urls = []

        for line in raw:

            urls += SHARE_URL_RE.findall(line)

            urls += re.findall(r'https?://[^\s]+', line)

        normalized = normalize_and_filter_share_urls(urls)

        guids = extract_guids_from_urls(normalized)

        save_text(args.out, "\n".join(guids))

        print(f"[extract-guids] Extracted {len(guids)} GUIDs -> {args.out}")



    elif args.cmd == "seed":

        save_text(args.out, "\n".join(SEED_GUIDS))

        print(f"[seed] Wrote {len(SEED_GUIDS)} GUIDs to {args.out}")



    elif args.cmd == "head-check":

        if args.ids and os.path.exists(args.ids):

            ids = read_lines(args.ids)

        else:

            ids = SEED_GUIDS

            print("[head-check] Using built-in seed GUIDs")

        results = head_check(ids, host=args.host)

        save_json(args.out, results)

        print(f"[head-check] Saved results to {args.out}")



    elif args.cmd == "cdx-list":

        domains = ["chatgpt.com/share/*", "chat.openai.com/share/*"]

        rows = cdx_query(domains, args.year_from, args.year_to, args.limit, args.status, args.collapse)

        save_json(args.out, rows)

        print(f"[cdx-list] Wrote {len(rows)-1 if rows else 0} captures to {args.out}")



    elif args.cmd == "build-snapshots":

        with open(args.cdx, "r", encoding="utf-8") as f:

            data = json.load(f)

        snaps = build_snapshots(data)

        save_text(args.out, "\n".join(snaps))

        print(f"[build-snapshots] Wrote {len(snaps)} snapshot URLs to {args.out}")



    elif args.cmd == "fetch":

        urls = read_lines(args.urls)

        fetch_urls(urls, args.out_dir, delay=args.delay)



    elif args.cmd == "grep":

        keywords = [k.strip() for k in (args.keywords or "").split(",") if k.strip()]

        grep_dir(args.in_dir, keywords)



    elif args.cmd == "index":

        urls = read_lines(args.urls)

        print(f"[index] Loading {len(urls)} URLs from {args.urls}")

        index_urls(args.db, urls, delay=args.delay, max_urls=args.limit)



    elif args.cmd == "search":

        results = search_database(args.db, args.query, limit=args.limit)

        if args.json:

            print(json.dumps(results, indent=2, ensure_ascii=False))

        else:

            print(f"\n[search] Found {len(results)} results for: {args.query}\n")

            for i, row in enumerate(results, 1):

                print(f"{i}. {row['title'] or '(no title)'}")

                print(f"   URL: {row['url']}")

                if 'snippet' in row and row['snippet']:

                    print(f"   Match: {row['snippet']}")

                print(f"   Status: {row['status']} | Fetched: {row['fetched_at'][:10] if row['fetched_at'] else 'N/A'}")

                print()



    elif args.cmd == "stats":

        database_stats(args.db)



    elif args.cmd == "brute-force":

        brute_force_guids(
            attempts=args.attempts,
            delay=args.delay,
            output_file=args.out,
            stats_file=args.stats,
            resume=args.resume,
            pattern=args.pattern,
            guid_db=args.guid_db
        )



    elif args.cmd == "guid-stats":

        stats = get_guid_stats(args.db)

        if args.json:
            print(json.dumps(stats, indent=2))
        else:
            print(f"\n===== GUID DATABASE STATISTICS =====")
            print(f"Database: {args.db}")
            print(f"Total GUIDs tested: {stats['total']:,}")
            print(f"Hits (200): {stats['hits']:,}")
            print(f"Misses (404+): {stats['misses']:,}")
            print(f"Hit rate: {stats['hit_rate']*100:.6f}%")
            if stats['first_test']:
                print(f"First test: {stats['first_test']}")
            if stats['last_test']:
                print(f"Last test: {stats['last_test']}")
            print()

            # Show recent hits
            hits = get_hits_from_db(args.db)
            if hits:
                print(f"===== DISCOVERED SHARES ({len(hits)} total) =====")
                for guid, tested_at in hits[:10]:
                    print(f"https://chatgpt.com/share/{guid} (found: {tested_at[:19]})")
                if len(hits) > 10:
                    print(f"... and {len(hits) - 10} more")
                print()



    elif args.cmd == "discover-pipeline":

        provider_list = args.providers.strip()

        if provider_list == "all":

            providers = ["serpapi", "bing", "google", "brave", "duck", "cdx", "commoncrawl", "reddit", "github", "sitemap"]

        else:

            providers = [p.strip() for p in provider_list.split(",") if p.strip()]



        urls = []

        query = args.query or "chatgpt.com/share"



        # Traditional search APIs

        if "serpapi" in providers:

            urls += discover_serpapi(query, serpapi_key, num=args.limit)

        if "bing" in providers:

            urls += discover_bing(query, bing_key, count=args.limit)

        if "google" in providers:

            urls += discover_google_cse(query, google_key, google_cx, num=args.limit)

        if "brave" in providers:

            urls += discover_brave(query, brave_key, count=args.limit)

        if "duck" in providers:

            urls += discover_duckduckgo_html(query, num=args.limit)



        # New discovery methods

        if "cdx" in providers:

            urls += discover_cdx_direct(year_from=args.year_from, year_to=args.year_to, limit=args.cdx_limit)

        if "commoncrawl" in providers:

            urls += discover_commoncrawl(query=query, limit=args.limit)

        if "reddit" in providers:

            urls += discover_reddit(query=query, limit=args.limit, api_key=reddit_key)

        if "github" in providers:

            urls += discover_github(query=query, api_key=github_key, limit=args.limit)

        if "sitemap" in providers:

            urls += discover_sitemap(domain="chatgpt.com")

            urls += discover_sitemap(domain="chat.openai.com")



        normalized = normalize_and_filter_share_urls(urls)

        print(f"[pipeline] discovered {len(normalized)} share URLs")



        guids = extract_guids_from_urls(normalized)

        print(f"[pipeline] extracted {len(guids)} GUIDs")



        hc = head_check(guids)

        save_json("head_results.json", hc)

        print("[pipeline] saved head_results.json")



        domains = ["chatgpt.com/share/*", "chat.openai.com/share/*"]

        rows = cdx_query(domains, args.year_from, args.year_to, args.cdx_limit, "statuscode:200", "original")

        save_json("cdx.json", rows)

        print("[pipeline] saved cdx.json")



        snaps = build_snapshots(rows)[:args.fetch_limit]

        save_text("snapshots.txt", "\n".join(snaps))

        print(f"[pipeline] wrote {len(snaps)} snapshots to snapshots.txt")



        fetch_urls(snaps, args.out_dir, delay=args.delay)

        grep_dir(args.out_dir, [k.strip() for k in args.keywords.split(",") if k.strip()])



    else:

        print("Unknown command", file=sys.stderr)

        sys.exit(2)



if __name__ == "__main__":

    main()

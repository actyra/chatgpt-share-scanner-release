# ChatGPT Share Scanner v2 (Discovery + CDX + Headers + Snapshot Grep)



This version adds **comprehensive web discovery** using multiple methods:
- **Search APIs**: SerpAPI, Bing, Google CSE, Brave, DuckDuckGo
- **Archive APIs**: Direct CDX scanning, Common Crawl index
- **Code/Social**: GitHub code search, Reddit API
- **Sitemap parsing**: Automated sitemap discovery

Then runs the full pipeline: GUID extraction → head-check → CDX → snapshots → fetch → grep



## Setup



```bash

python -m venv venv

source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
```


# set any API keys you have (choose 1+ providers)

export SERPAPI_KEY=...            # SerpAPI key

export BING_KEY=...               # Azure Bing Web Search key

export GOOGLE_CSE_KEY=...         # Google Custom Search API key

export GOOGLE_CSE_CX=...          # CSE engine id

export BRAVE_KEY=...              # Brave Search API key

ChatGPT Share Scanner v2 (Discovery + CDX + Headers + Snapshot Grep)



NEW IN V2

---------

**DISCOVERY METHODS** (choose one or use --providers all):

**Search APIs** (require API keys):
  * SerpAPI (Google results)
  * Bing Web Search (Azure Cognitive Services)
  * Google Custom Search (Programmable Search Engine / CSE)
  * Brave Search API
  * DuckDuckGo HTML scraping (no key) -- best-effort, can be brittle

**Archive/Index APIs** (FREE - no keys needed):
  * **Direct CDX scanning** - Queries Wayback Machine index directly for archived share URLs
  * **Common Crawl** - Searches Common Crawl's index of billions of web pages

**Code/Social Discovery**:
  * **GitHub Code Search** - Finds share links embedded in code repositories (needs GITHUB_TOKEN)
  * **Reddit Search** - Finds share links mentioned in Reddit posts (uses Pushshift API)

**Other Methods**:
  * **Sitemap parsing** - Automatically discovers and parses sitemaps

**FEATURES**:
- Extracts chatgpt.com/share/<GUID> and chat.openai.com/share/<GUID> from all sources
- Full pipeline: discover → head-check → (optional) cdx-list/build/fetch → grep
- Use `--providers all` for comprehensive "kitchen sink" scanning
- Control providers via CLI flags or environment variables



ENV VARS (alternatively pass via CLI)

-------------------------------------

SERPAPI_KEY            : SerpAPI key (for Google results)

BING_KEY               : Azure Bing Web Search key

GOOGLE_CSE_KEY         : Google CSE key

GOOGLE_CSE_CX          : Google CSE engine ID (cx parameter)

BRAVE_KEY              : Brave Search API key

GITHUB_TOKEN           : GitHub personal access token (for code search)

REDDIT_KEY             : Reddit API key (optional, Pushshift used by default)



USAGE EXAMPLES

--------------

# 0) BRUTE-FORCE - Test random GUIDs (long-term, background discovery):

python cdx_probe.py brute-force --attempts 10000 --delay 0.3 --out brute_discoveries.txt



# 1) THE KITCHEN SINK - Use ALL discovery methods at once:

python cdx_probe.py discover --providers all --limit 100 --year-from 2023 --year-to 2025 --out found_urls.txt



# 2) Direct CDX scanning (NO API KEYS NEEDED - fastest free method):

python cdx_probe.py discover --providers cdx --year-from 2024 --year-to 2025 --limit 5000 --out found_urls.txt



# 3) Common Crawl index search (NO API KEYS NEEDED):

python cdx_probe.py discover --providers commoncrawl --limit 500 --out found_urls.txt



# 4) GitHub code search for embedded share links:

export GITHUB_TOKEN=your_token_here

python cdx_probe.py discover --query 'chatgpt.com/share' --providers github --limit 100 --out found_urls.txt



# 5) Search APIs only (requires API keys):

python cdx_probe.py discover --query 'site:chatgpt.com/share proposal' --providers serpapi,bing,google,brave --out found_urls.txt



# 2) Extract GUIDs from those URLs and head-check (302 vs 404):

python cdx_probe.py extract-guids --urls found_urls.txt --out guids.txt

python cdx_probe.py head-check --ids guids.txt --out head_results.json



# 3) CDX list + build snapshots (Wayback) for 2025:

python cdx_probe.py cdx-list --from 2025 --to 2025 --limit 2000 --out cdx_2025.json

python cdx_probe.py build-snapshots --cdx cdx_2025.json --out snapshots.txt



# 4) Fetch snapshots and grep for keywords:

python cdx_probe.py fetch --urls snapshots.txt --dir downloaded --delay 0.5

python cdx_probe.py grep --dir downloaded --keywords "proposal,business proposal,grant proposal"



# 6) ONE-BUTTON PIPELINE - Kitchen sink discovery + full analysis:

python cdx_probe.py discover-pipeline --providers all --from 2023 --to 2025 --keywords 'proposal,business,grant' --limit 100 --cdx-limit 5000 --fetch-limit 50



# 7) Targeted pipeline with specific search query:

python cdx_probe.py discover-pipeline --query 'site:chatgpt.com/share marketing' --providers serpapi,bing,google,brave,duck --from 2025 --to 2025 --keywords 'proposal' --limit 100 --fetch-limit 50


## 🎲 NEW: GUID Brute-Force Discovery

**Discover shares by testing synthetic GUID-formatted strings!**

Since GUIDs are unique by design, you can't deliberately create a GUID that matches an existing one. BUT you can generate random GUID-formatted strings (synthetic test GUIDs) and test them against ChatGPT share URLs to find which ones actually exist in the wild!

### How It Works
1. Generates random GUID-formatted strings (e.g., `a1b2c3d4-e5f6-7890-abcd-ef1234567890`)
2. Tests each one against `https://chatgpt.com/share/<GUID>`
3. Tracks hits (200) vs misses (404)
4. Saves discovered shares automatically
5. Supports resume to continue where you left off

### Usage

```bash
# Basic brute-force (1000 attempts)
python cdx_probe.py brute-force --attempts 1000 --delay 0.3

# Longer run with 10,000 attempts
python cdx_probe.py brute-force --attempts 10000 --delay 0.5 --out my_discoveries.txt

# Use UUID v4 compliant pattern
python cdx_probe.py brute-force --attempts 5000 --pattern uuid4

# Resume from previous run
python cdx_probe.py brute-force --attempts 5000 --resume --stats my_stats.json
```

### Features
- ✅ **Synthetic GUID generation** - Two patterns: fully random or UUID v4 compliant format
- ✅ **Automatic deduplication** - Never tests the same GUID-formatted string twice (database-backed)
- ✅ **Resume capability** - Continue from where you left off
- ✅ **Real-time statistics** - Hit rate, total attempts, discoveries
- ✅ **Instant save** - Discovered shares saved immediately to file
- ✅ **Rate limiting** - Configurable delay between requests
- ✅ **Complete test tracking** - All tested GUID patterns saved to database (hits AND misses)

### GUID Database Tracking
**ALL tested GUIDs (both hits and misses) are saved to `tested_guids.db`!**

This database allows you to:
- Never retest the same GUID across sessions
- Search for where specific GUIDs might be used elsewhere
- Analyze GUID distribution patterns
- Export GUIDs for use in other applications

```bash
# View comprehensive database statistics
python cdx_probe.py guid-stats

# JSON output for programmatic use
python cdx_probe.py guid-stats --json

# Use custom database file
python cdx_probe.py guid-stats --db my_guids.db
```

Example output:
```
===== GUID DATABASE STATISTICS =====
Database: tested_guids.db
Total GUIDs tested: 10,000
Hits (200): 12
Misses (404+): 9,988
Hit rate: 0.120000%
First test: 2025-10-05T10:00:00
Last test: 2025-10-05T11:30:00

===== DISCOVERED SHARES (12 total) =====
https://chatgpt.com/share/abc123... (found: 2025-10-05T10:15:23)
...
```

### Statistics Tracking
```bash
# View stats file (summary only)
cat brute_force_stats.json
```

Example stats:
```json
{
  "total_attempts": 10000,
  "hits": 12,
  "misses": 9988,
  "errors": 0,
  "hit_rate": 0.0012,
  "discovered_guids": ["...", "..."],
  "start_time": "2025-10-05T10:00:00",
  "last_updated": "2025-10-05T11:30:00"
}
```

### Important Notes
⚠️ **Hit Rate Reality Check:**
- GUIDs have 2^122 possible values (UUID v4)
- The probability of finding a valid share is EXTREMELY low
- This is a **long-term discovery method** - don't expect quick results
- You may need millions of attempts to find even one share
- CDX discovery (free, instant, thousands of results) is MUCH more efficient

**When to use brute-force:**
- 🟢 Long-term background scanning
- 🟢 Discovering very recent shares (not yet in Wayback)
- 🟢 Research/analysis of GUID distribution
- 🔴 Quick discovery (use `--providers cdx` instead)

## 🔍 Search Engine Features

Build your own searchable ChatGPT share database!

### Index URLs into Database
```bash
# Index discovered URLs
python cdx_probe.py index --urls found_urls.txt --db chatgpt_shares.db --delay 0.5
```

### Search the Database
```bash
# Full-text search with FTS5
python cdx_probe.py search --query "python code" --db chatgpt_shares.db

# Search with multiple terms
python cdx_probe.py search --query "machine learning tensorflow" --db chatgpt_shares.db

# JSON output for programmatic use
python cdx_probe.py search --query "proposal" --db chatgpt_shares.db --json
```

### Database Statistics
```bash
python cdx_probe.py stats --db chatgpt_shares.db
```

### Complete Search Engine Workflow
```bash
# 1. Discover thousands of share URLs
python cdx_probe.py discover --providers cdx --year-from 2023 --year-to 2025 --limit 5000 --out discovered.txt

# 2. Index them into searchable database
python cdx_probe.py index --urls discovered.txt --db my_search.db --delay 0.5

# 3. Search for anything!
python cdx_probe.py search --query "your keywords here" --db my_search.db

# 4. Check database stats
python cdx_probe.py stats --db my_search.db
```

**Search Engine Features:**
- ✅ **SQLite FTS5** full-text search
- ✅ **Content extraction** from HTML
- ✅ **Highlighted snippets** in results
- ✅ **Metadata tracking** (status, dates, titles)
- ✅ **JSON export** for integrations
- ✅ **Deduplication** automatic
- ✅ **Incremental indexing** (skip already indexed)

## Common Workflows

### 1) Kitchen Sink Discovery (Recommended - Uses Everything!)

Always show details

# Throws every discovery method at the problem
python cdx_probe.py discover --providers all --limit 100 --year-from 2023 --year-to 2025 --out found_urls.txt

# Extract GUIDs and check if they're still alive
python cdx_probe.py extract-guids --urls found_urls.txt --out guids.txt
python cdx_probe.py head-check --ids guids.txt --out head_results.json
# 302 + login location = exists/gated; 404 = removed



### 2) Free Discovery (No API Keys Needed)

Always show details

# Use CDX (Wayback) and Common Crawl - completely free!
python cdx_probe.py discover --providers cdx,commoncrawl --year-from 2023 --year-to 2025 --limit 5000 --out found_urls.txt

python cdx_probe.py extract-guids --urls found_urls.txt --out guids.txt
python cdx_probe.py head-check --ids guids.txt --out head_results.json



### 3) Archive scan (Wayback CDX → snapshots → fetch → grep)

Always show details

python cdx_probe.py cdx-list --from 2025 --to 2025 --limit 2000 --out cdx_2025.json
python cdx_probe.py build-snapshots --cdx cdx_2025.json --out snapshots.txt
python cdx_probe.py fetch --urls snapshots.txt --dir downloaded --delay 0.5
python cdx_probe.py grep --dir downloaded --keywords "proposal,business proposal,grant proposal"



### 4) Complete Pipeline - One Command Does It All

Always show details

# Kitchen sink discovery + analysis + content extraction
python cdx_probe.py discover-pipeline --providers all \
  --from 2023 --to 2025 --cdx-limit 5000 --fetch-limit 50 \
  --keywords 'proposal,business,grant' --delay 0.5



## Provider Comparison

| Provider | API Key? | Cost | Speed | Coverage | Best For |
|----------|----------|------|-------|----------|----------|
| **CDX (Direct)** | No | Free | Fast | Archive only | Bulk discovery, no keys needed |
| **Common Crawl** | No | Free | Medium | Massive | Recent broad coverage, free |
| **GitHub** | Yes | Free tier | Medium | Code repos | Finding embedded links in code |
| **Reddit** | No* | Free | Fast | Social | Community discussions, viral shares |
| **SerpAPI** | Yes | Paid | Fast | Current web | Targeted search with queries |
| **Bing** | Yes | Paid | Fast | Current web | Microsoft ecosystem |
| **Google CSE** | Yes | Free tier | Medium | Current web | Custom search, limited free quota |
| **Brave** | Yes | Paid | Fast | Current web | Privacy-focused search |
| **DuckDuckGo** | No | Free | Slow | Current web | Scraping, unreliable |
| **Sitemap** | No | Free | Fast | Structured | Systematic crawling (unlikely for shares) |

*Pushshift API is free but unreliable; official Reddit API requires OAuth
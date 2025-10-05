# ChatGPT Share Scanner v2 - Tools Reference

Complete reference guide for all tools and applications in this project.

---

## 📊 Tools Overview Table

| Tool | Purpose | API Keys | Database | Free? |
|------|---------|----------|----------|-------|
| **cdx_probe.py** | Main scanner with multiple discovery methods | Optional (search APIs) | tested_guids.db, chatgpt_shares.db | ✅ (with CDX/CommonCrawl) |
| **guid_generator.py** | Generate synthetic GUID patterns | None | generated_guids.db | ✅ |
| **guid_finder.py** | Find where GUIDs are used on the web | Google/Bing/GitHub | guid_occurrences.db | ❌ (needs APIs) |
| **partial_guid_search.py** | Search for GUID fragments | Google/Bing/GitHub | partial_guid_results.db | ❌ (needs APIs) |
| **advanced_guid_search.py** | Advanced search operators | Google/Bing | advanced_search_results.db | ❌ (needs APIs) |
| **merge_guid_dbs.py** | Merge GUID databases | None | all_guids.db | ✅ |
| **guid_utils.py** | Reusable GUID library | None | N/A (library) | ✅ |
| **example_guid_usage.py** | Usage examples | None | example_guids.db | ✅ |

---

## 🔧 Detailed Tool Reference

### 1. **cdx_probe.py** - Main ChatGPT Share Scanner

**Purpose:** Comprehensive GUID discovery using multiple methods

**Key Features:**
- 🔍 Web search (SerpAPI, Bing, Google CSE, Brave, DuckDuckGo)
- 📚 Archive search (CDX/Wayback, Common Crawl)
- 💻 Code search (GitHub)
- 💬 Social search (Reddit)
- 🎲 Brute-force synthetic GUID testing
- 🔎 Full-text search engine (SQLite FTS5)
- 📊 Status checking (HEAD requests)
- 🌐 Snapshot fetching and grep

**Usage Examples:**
```bash
# FREE: CDX discovery (no API keys)
python cdx_probe.py discover --providers cdx --year-from 2023 --year-to 2025 --limit 5000 --out found.txt

# Brute-force synthetic GUID testing
python cdx_probe.py brute-force --attempts 10000 --delay 0.3 --resume

# Build searchable database
python cdx_probe.py index --urls found.txt --db shares.db --delay 0.5
python cdx_probe.py search --query "python code" --db shares.db

# View GUID testing statistics
python cdx_probe.py guid-stats --db tested_guids.db
```

**API Keys Required:**
- `SERPAPI_KEY` - SerpAPI (optional)
- `BING_KEY` - Bing Web Search (optional)
- `GOOGLE_CSE_KEY` + `GOOGLE_CSE_CX` - Google CSE (optional)
- `BRAVE_KEY` - Brave Search (optional)
- `GITHUB_TOKEN` - GitHub code search (optional)
- `REDDIT_KEY` - Reddit API (optional)

**Databases Created:**
- `tested_guids.db` - All tested GUID patterns (brute-force)
- `chatgpt_shares.db` - Searchable index of discovered shares
- `brute_force_stats.json` - Statistics file
- `discovered_shares.txt` - Text file of hits

**Notes:**
- ✅ CDX and Common Crawl are completely FREE
- ✅ Brute-force saves ALL tested GUIDs (hits + misses)
- ⚠️ Hit rate is extremely low (~0.3%) due to GUID space size
- 🚀 CDX is fastest for bulk discovery (thousands instantly)

---

### 2. **guid_generator.py** - Standalone GUID Generator

**Purpose:** Generate synthetic GUID-formatted strings without testing

**Key Features:**
- 🎲 Random GUID generation (2 patterns: random, uuid4)
- 💾 Database storage with batch tracking
- 🔁 Automatic deduplication
- 📤 Export to text files
- 📊 Pattern statistics

**Usage Examples:**
```bash
# Generate 10,000 synthetic GUIDs
python guid_generator.py generate --count 10000 --pattern random

# Generate UUID v4 format GUIDs
python guid_generator.py generate --count 5000 --pattern uuid4 --db my_guids.db

# View statistics
python guid_generator.py stats --db generated_guids.db

# Export to file
python guid_generator.py export --out my_guids.txt --limit 1000
```

**API Keys Required:** None

**Databases Created:**
- `generated_guids.db` - All generated GUID patterns

**Notes:**
- ✅ Completely offline, no internet needed
- ✅ Fast generation (thousands per second)
- ✅ Tracks batch IDs for organization
- 💡 Use for creating test datasets

---

### 3. **guid_finder.py** - GUID Web Occurrence Finder

**Purpose:** Search the web for where GUIDs are being used or referenced

**Key Features:**
- 🌐 Multi-source GUID loading (tested DB, generated DB, or text file)
- 🔍 Web search across providers
- ✅ URL status checking
- 📄 Content indexing (optional)
- 🗂️ Separate occurrence tracking database

**Usage Examples:**
```bash
# Search from tested database (brute-force results)
python guid_finder.py scan --source-type tested --hits-only --providers google,bing,github

# Search from generated database
python guid_finder.py scan --source-type generated --guid-db generated_guids.db --providers google,bing

# Search from text file
python guid_finder.py scan --source-type file --guid-db my_guids.txt --providers google

# View statistics
python guid_finder.py stats --db guid_occurrences.db
```

**API Keys Required:**
- `GOOGLE_CSE_KEY` + `GOOGLE_CSE_CX` - For Google search
- `BING_KEY` - For Bing search
- `GITHUB_TOKEN` - For GitHub code search

**Databases Created:**
- `guid_occurrences.db` - Where GUIDs were found on the web

**Notes:**
- ❌ Requires API keys to function
- 🔗 Tracks URL status and content
- 📊 Shows which provider found each result
- 💡 Great for discovering GUID context

---

### 4. **partial_guid_search.py** - GUID Fragment Search

**Purpose:** Search for partial GUID sections when full GUID is unknown

**Key Features:**
- ✂️ Splits GUIDs into fragments (prefix, suffix, sections, halves)
- 🎯 Multiple search strategies
- 🔍 Context-aware searches
- 📊 Fragment-based result tracking

**Usage Examples:**
```bash
# Search for partial GUIDs
python partial_guid_search.py search 09b018fe-6f20-80a5-bbdb-5a963e1231ae

# Specific strategies
python partial_guid_search.py search GUID --strategies prefix,suffix,first_half --providers google,bing

# View statistics
python partial_guid_search.py stats --db partial_guid_results.db
```

**API Keys Required:**
- `GOOGLE_CSE_KEY` + `GOOGLE_CSE_CX` - For Google
- `BING_KEY` - For Bing
- `GITHUB_TOKEN` - For GitHub

**Databases Created:**
- `partial_guid_results.db` - Partial fragment search results

**Search Strategies:**
- `prefix` - First 8 characters
- `suffix` - Last 8 characters
- `first_section` - First GUID section
- `last_section` - Last GUID section
- `first_half` - First 3 sections
- `second_half` - Last 2 sections
- `first_three` - First 3 sections

**Notes:**
- ❌ Requires API keys
- 🎯 Useful when GUID is truncated/partial in discussions
- 📊 Tracks which fragment strategy found each result

---

### 5. **advanced_guid_search.py** - Advanced Search Operators

**Purpose:** Use advanced search engine operators to find GUIDs creatively

**Key Features:**
- 🔍 14+ search operator techniques
- 🎯 Exact phrase, wildcards, proximity, exclusions
- 📁 File type filtering (PDF, DOC, TXT, JSON)
- 🌐 Site-specific searches
- 🔀 Pattern matching with wildcards
- ✨ Partial GUID pattern support

**Usage Examples:**
```bash
# Full GUID search with all techniques
python advanced_guid_search.py search 09b018fe-6f20-80a5-bbdb-5a963e1231ae --types all

# Partial pattern search
python advanced_guid_search.py search "09b018fe-6f20-80a5-****-**********" --pattern

# Specific search types
python advanced_guid_search.py search GUID --types exact,in_url,site_github,filetype_pdf

# List all queries for a GUID
python advanced_guid_search.py list-queries "09b018fe-****-****-****-**********"

# View statistics
python advanced_guid_search.py stats
```

**API Keys Required:**
- `GOOGLE_CSE_KEY` + `GOOGLE_CSE_CX` - For Google
- `BING_KEY` - For Bing

**Databases Created:**
- `advanced_search_results.db` - Advanced search results

**Search Operators:**
1. `exact` - Exact phrase match: `"guid"`
2. `wildcard_middle` - Wildcards: `section1 * * * section5`
3. `or_sections` - OR: `section1 OR section5`
4. `proximity` - Google: `section1 AROUND(10) section5`
5. `near_bing` - Bing: `section1 NEAR:5 section5`
6. `context_share` - Context: `"guid" AND share`
7. `in_url` - URL: `inurl:guid`
8. `in_title` - Title: `intitle:guid`
9. `exclude_chatgpt` - Exclude: `guid -site:chatgpt.com`
10. `filetype_pdf` - Files: `guid filetype:pdf`
11. `site_github` - Site: `guid site:github.com`
12. `wildcard_pattern` - Pattern: `section1 * * * section5`
13. `related` - Related: `related:chatgpt.com`
14. `cache` - Cached: `cache:url`

**Partial Pattern Support:**
- `09b018fe-6f20-80a5-****-**********` - Known first 3 sections
- `09b018fe-****-****-****-900a352f6cfc` - Known first and last
- `********-****-****-****-900a352f6cfc` - Known last section only

**Notes:**
- ❌ Requires API keys
- 🎯 Most comprehensive search technique
- 🔍 Auto-detects partial patterns with `*` wildcards
- 💡 Best for finding GUIDs in creative ways

---

### 6. **merge_guid_dbs.py** - Database Merger

**Purpose:** Combine multiple GUID databases into one unified database

**Key Features:**
- 🔗 Merges tested + generated databases
- 🧹 Automatic deduplication
- 📊 Unified schema with all metadata
- 📤 Export capabilities
- 🏷️ Source tracking

**Usage Examples:**
```bash
# Merge databases
python merge_guid_dbs.py merge --tested-db tested_guids.db --generated-db generated_guids.db --output all_guids.db

# View merged statistics
python merge_guid_dbs.py stats --db all_guids.db

# Export all GUIDs
python merge_guid_dbs.py export --db all_guids.db --out all_guids.txt
```

**API Keys Required:** None

**Databases Created:**
- `all_guids.db` - Merged unified database

**Unified Schema:**
- `guid` - The GUID pattern
- `status_code` - HTTP status (if tested)
- `is_hit` - Whether it was discovered
- `pattern_type` - random/uuid4
- `source_db` - Origin database
- `tested_at` - When tested
- `generated_at` - When generated
- `first_seen` - First occurrence

**Notes:**
- ✅ Completely free, no APIs
- 🔄 Preserves all metadata from both sources
- 🏷️ Tags each GUID with source database
- 💡 Great for unified analysis

---

### 7. **guid_utils.py** - Reusable GUID Library

**Purpose:** Python module for GUID generation and database operations

**Key Features:**
- 🎲 Generate synthetic GUID patterns
- 💾 Database initialization and storage
- 📊 Statistics and querying
- 🔍 GUID searching
- 📤 Hit retrieval

**Usage Examples:**
```python
from guid_utils import (
    generate_random_guid,
    generate_random_guid_simple,
    init_guid_database,
    save_tested_guid,
    load_tested_guids,
    get_guid_stats
)

# Generate GUIDs
guid_v4 = generate_random_guid()  # UUID v4 format
guid_random = generate_random_guid_simple()  # Fully random

# Database operations
conn = init_guid_database("my_guids.db")
save_tested_guid(conn, guid_v4, 200, "uuid4")

# Load and query
tested = load_tested_guids("my_guids.db")
stats = get_guid_stats("my_guids.db")
```

**API Keys Required:** None

**Functions:**
- `generate_random_guid()` - UUID v4 format
- `generate_random_guid_simple()` - Fully random
- `init_guid_database()` - Create database
- `save_tested_guid()` - Save GUID test result
- `load_tested_guids()` - Load all tested GUIDs
- `get_guid_stats()` - Get statistics
- `get_hits_from_db()` - Get discovered GUIDs
- `search_guid()` - Search for GUID pattern

**Notes:**
- ✅ Completely standalone library
- 🔧 Import into any Python project
- 📚 Well documented with examples
- 💡 See `example_guid_usage.py` for demos

---

### 8. **example_guid_usage.py** - Usage Examples

**Purpose:** Demonstration of guid_utils.py library

**Key Features:**
- 📚 6 example functions
- 🎓 Teaching tool
- ✅ Working code samples
- 💡 Best practices

**Usage Examples:**
```bash
# Run all examples
python example_guid_usage.py

# Creates example_guids.db with demonstrations
```

**Examples Included:**
1. Generate synthetic GUIDs
2. Track tested GUIDs in database
3. Query database statistics
4. Retrieve all discovered GUIDs
5. Search GUID database
6. Prevent retesting same GUIDs

**Notes:**
- ✅ Free educational tool
- 💡 Copy patterns for your own code
- 🎓 Great starting point for custom tools

---

## 🔑 API Key Summary

### Required for Web Search:
- **Google CSE**: `GOOGLE_CSE_KEY` + `GOOGLE_CSE_CX`
  - Get: https://developers.google.com/custom-search/v1/overview
  - Free: 100 queries/day

- **Bing**: `BING_KEY`
  - Get: https://www.microsoft.com/en-us/bing/apis/bing-web-search-api
  - Paid service

- **GitHub**: `GITHUB_TOKEN`
  - Get: https://github.com/settings/tokens
  - Free with rate limits

- **Brave**: `BRAVE_KEY` (optional)
- **SerpAPI**: `SERPAPI_KEY` (optional)
- **Reddit**: `REDDIT_KEY` (optional)

### Free - No Keys:
- CDX/Wayback Machine discovery
- Common Crawl discovery
- GUID generation
- Database operations
- Local search/indexing

---

## 💡 Quick Start Workflows

### Workflow 1: Free Discovery (No API Keys)
```bash
# 1. Discover shares via CDX (free)
python cdx_probe.py discover --providers cdx --year-from 2023 --year-to 2025 --limit 5000 --out found.txt

# 2. Build searchable database
python cdx_probe.py index --urls found.txt --db shares.db

# 3. Search locally
python cdx_probe.py search --query "python" --db shares.db
```

### Workflow 2: Synthetic GUID Testing
```bash
# 1. Generate synthetic GUIDs
python guid_generator.py generate --count 10000 --pattern uuid4

# 2. Test them (brute-force)
python cdx_probe.py brute-force --attempts 10000 --resume

# 3. View statistics
python cdx_probe.py guid-stats
```

### Workflow 3: Advanced GUID Research (Requires APIs)
```bash
# 1. Discover a GUID
python cdx_probe.py brute-force --attempts 1000 --resume

# 2. Find where it's used (web search)
python guid_finder.py scan --source-type tested --hits-only

# 3. Search for partial patterns
python advanced_guid_search.py search "09b018fe-****-****-****-**********" --pattern

# 4. View all results
python guid_finder.py stats
python advanced_guid_search.py stats
```

### Workflow 4: Database Management
```bash
# 1. Generate GUIDs
python guid_generator.py generate --count 5000

# 2. Test some GUIDs
python cdx_probe.py brute-force --attempts 5000 --resume

# 3. Merge databases
python merge_guid_dbs.py merge --output all_guids.db

# 4. View unified stats
python merge_guid_dbs.py stats
```

---

## 📂 Database Files Reference

| Database | Created By | Purpose | Schema |
|----------|-----------|---------|--------|
| `tested_guids.db` | cdx_probe.py (brute-force) | Track all tested GUIDs | guid, status_code, is_hit, tested_at, pattern |
| `generated_guids.db` | guid_generator.py | Store generated GUIDs | guid, pattern_type, generated_at, batch_id |
| `guid_occurrences.db` | guid_finder.py | GUID web occurrences | guid, url, source_type, found_via, discovered_at |
| `partial_guid_results.db` | partial_guid_search.py | Partial fragment results | guid, fragment, fragment_type, url, title, snippet |
| `advanced_search_results.db` | advanced_guid_search.py | Advanced search results | guid, query_type, query, url, title, snippet |
| `chatgpt_shares.db` | cdx_probe.py (index) | Searchable share content | url, guid, status, title, content (FTS5) |
| `all_guids.db` | merge_guid_dbs.py | Merged unified database | Combined schema from tested + generated |
| `example_guids.db` | example_guid_usage.py | Demo/test database | Same as tested_guids.db |

---

## 🎯 Use Case Recommendations

| Use Case | Recommended Tools | API Keys? |
|----------|------------------|-----------|
| **Bulk GUID discovery** | `cdx_probe.py --providers cdx` | ❌ No |
| **Generate test GUIDs** | `guid_generator.py` | ❌ No |
| **Brute-force testing** | `cdx_probe.py brute-force` | ❌ No |
| **Find GUID context** | `guid_finder.py` | ✅ Yes |
| **Partial GUID search** | `partial_guid_search.py` or `advanced_guid_search.py` | ✅ Yes |
| **Advanced operators** | `advanced_guid_search.py` | ✅ Yes |
| **Database management** | `merge_guid_dbs.py` | ❌ No |
| **Custom integration** | `guid_utils.py` (library) | ❌ No |
| **Learning/examples** | `example_guid_usage.py` | ❌ No |

---

## 📝 Notes & Best Practices

1. **Start Free**: Use CDX discovery before investing in API keys
2. **Hit Rate Reality**: Brute-force has ~0.3% hit rate - be patient
3. **Database Tracking**: ALL tools track tested GUIDs to avoid retesting
4. **API Rate Limits**: Respect API limits with proper delays
5. **Merge Databases**: Use merge tool to consolidate findings
6. **Reusable Code**: guid_utils.py works in any Python project
7. **Pattern Detection**: Advanced search auto-detects `*` wildcards
8. **Source Tracking**: Databases tag which tool/method found each GUID

---

## 🚀 Performance Tips

- **CDX Discovery**: Fastest free method (thousands in seconds)
- **Brute-force**: Long-term background task (set high --attempts with --resume)
- **API Delays**: Use `--delay 2.0` to avoid rate limits
- **Database Indexing**: Indexes automatically created for fast queries
- **Parallel Operations**: Run multiple tools simultaneously on different datasets

---

**Generated:** 2025-10-05
**Version:** 2.0
**Tools Count:** 8 applications + 1 library module

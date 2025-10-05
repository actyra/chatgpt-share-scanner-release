# GUID Web Finder

Search the web for where tested GUID patterns appear and track their occurrences.

## Overview

This tool takes GUID patterns from `tested_guids.db` (generated during brute-force scanning) and searches across the web to find where they're being referenced, used, or mentioned. Results are stored in a separate `guid_occurrences.db` database with full URL tracking and optional content indexing.

## Why Use This?

Since GUIDs are unique, if you find a GUID pattern being used somewhere on the web, you can:
- Discover context around ChatGPT share conversations
- Find discussions or references to specific shares
- Build a map of GUID usage patterns
- Identify which shares are being widely shared vs private

## Features

✅ **Multi-provider search** - Google, Bing, GitHub code search
✅ **URL status tracking** - Checks HTTP status codes for all found URLs
✅ **Content indexing** - Optional full-text indexing of found pages
✅ **Separate database** - Doesn't modify the GUID test database
✅ **Deduplication** - Tracks unique GUID/URL pairs
✅ **Source attribution** - Records which provider found each URL

## Setup

### API Keys (Optional but Recommended)

```bash
# Google Custom Search
export GOOGLE_CSE_KEY=your_key_here
export GOOGLE_CSE_CX=your_cx_here

# Bing Web Search
export BING_KEY=your_key_here

# GitHub (for code search)
export GITHUB_TOKEN=your_token_here
```

## Usage

### Basic Scan - From Tested Database

Scan all discovered GUIDs (hits only) from brute-force testing:

```bash
python guid_finder.py scan --source-type tested --hits-only --providers google,bing,github
```

Search for ALL tested GUID patterns (including misses):

```bash
python guid_finder.py scan --source-type tested --providers google,bing,github --guid-limit 100
```

### Scan - From Generated Database

Search for GUIDs from the standalone generator:

```bash
# Scan GUIDs from generated_guids.db
python guid_finder.py scan --source-type generated --guid-db generated_guids.db --providers google,bing

# Limit to first 50 GUIDs
python guid_finder.py scan --source-type generated --guid-db generated_guids.db --guid-limit 50
```

### Scan - From Text File

Search for GUIDs from a text file:

```bash
# From file with GUIDs or URLs
python guid_finder.py scan --source-type file --guid-db my_guids.txt --providers google,bing,github
```

### With Content Indexing

Index the content of found URLs for full-text search:

```bash
python guid_finder.py scan --hits-only --providers google,bing --index-content
```

### View Statistics

```bash
python guid_finder.py stats
```

Example output:
```
===== GUID OCCURRENCE DATABASE STATS =====
Database: guid_occurrences.db

Occurrences:
  Total occurrences: 234
  Unique GUIDs: 45
  Unique URLs: 187

By Source:
  google: 145
  github: 67
  bing: 22

URL Status:
  Accessible (2xx-3xx): 178
  Inaccessible: 56

Indexed Content:
  URLs with content: 145
```

## Command Reference

### scan

Scan for GUID occurrences on the web.

**Arguments:**
- `--guid-db` - Source GUID database or file path (default: tested_guids.db)
- `--source-type` - GUID source type: 'tested', 'generated', or 'file' (default: tested)
  - **tested** - Load from tested_guids.db (brute-force scanner)
  - **generated** - Load from generated_guids.db (standalone generator)
  - **file** - Load from text file (one GUID per line or URLs)
- `--occurrence-db` - Output database (default: guid_occurrences.db)
- `--providers` - Comma-separated list: google,bing,github (default: google,bing,github)
- `--limit-per-provider` - Results per provider per GUID (default: 10)
- `--guid-limit` - Max GUIDs to scan (default: all)
- `--hits-only` - Only scan discovered GUIDs (200 status) - only works with source-type=tested
- `--check-status` - Check URL status codes (default: true)
- `--index-content` - Index URL content for search
- `--delay` - Delay between GUIDs in seconds (default: 1.0)

### stats

Show occurrence database statistics.

**Arguments:**
- `--db` - Occurrence database path (default: guid_occurrences.db)

## Database Schema

### guid_occurrences
- `id` - Primary key
- `guid` - The GUID pattern found
- `url` - URL where it was found
- `source_type` - Type of occurrence (web, code, etc.)
- `found_via` - Provider that found it (google, bing, github)
- `discovered_at` - Timestamp

### url_status
- `url` - URL (primary key)
- `status_code` - HTTP status code
- `last_checked` - When status was checked
- `is_accessible` - Boolean (1 = accessible, 0 = not)
- `redirect_url` - Final URL if redirected
- `content_type` - MIME type
- `content_length` - Size in bytes

### url_content
- `url` - URL (primary key)
- `title` - Page title
- `content` - Extracted text content
- `fetched_at` - When content was fetched
- `error` - Error message if fetch failed

## Examples

### Find where discovered shares are mentioned

```bash
# Scan only GUIDs that were hits (200 status)
python guid_finder.py scan --hits-only --providers google,bing,github

# Check results
python guid_finder.py stats
```

### Deep indexing for research

```bash
# Scan with full content indexing
python guid_finder.py scan \
  --hits-only \
  --providers google,bing,github \
  --index-content \
  --limit-per-provider 20 \
  --delay 2.0
```

### Limited scan for testing

```bash
# Test with just 5 GUIDs
python guid_finder.py scan \
  --guid-limit 5 \
  --providers github \
  --check-status
```

## Use Cases

1. **Security Research**: Find where ChatGPT shares are being referenced
2. **Context Discovery**: Understand what topics/discussions reference certain shares
3. **GUID Pattern Analysis**: Study how GUIDs are distributed across the web
4. **Share Tracking**: Monitor where specific conversations are being shared
5. **Academic Research**: Analyze ChatGPT share distribution patterns

## Important Notes

⚠️ **Rate Limiting**: Be respectful of API limits
- Google CSE: 100 queries/day (free tier)
- Bing: Depends on subscription
- GitHub: 30 requests/min (authenticated)

⚠️ **Privacy**: This tool searches for public occurrences only

⚠️ **Accuracy**: Results depend on search engine indexing and may not be complete

## Querying the Database

You can query the database directly with SQLite:

```bash
# Find all URLs for a specific GUID
sqlite3 guid_occurrences.db "SELECT url, found_via FROM guid_occurrences WHERE guid = 'your-guid-here'"

# Find all GUIDs found via GitHub
sqlite3 guid_occurrences.db "SELECT DISTINCT guid FROM guid_occurrences WHERE found_via = 'github'"

# Count occurrences by source
sqlite3 guid_occurrences.db "SELECT found_via, COUNT(*) FROM guid_occurrences GROUP BY found_via"
```

## Integration with Main Scanner

The GUID Finder is designed to work seamlessly with the main scanner:

1. **Run brute-force scan** to build GUID database:
   ```bash
   python cdx_probe.py brute-force --attempts 10000 --resume
   ```

2. **Find occurrences** of discovered GUIDs:
   ```bash
   python guid_finder.py scan --hits-only
   ```

3. **View statistics** from both databases:
   ```bash
   python cdx_probe.py guid-stats
   python guid_finder.py stats
   ```

This creates a complete pipeline: test synthetic GUIDs → find real ones → search where they're used.

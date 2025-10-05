# Advanced GUID Search - Search Operator Tool

Use advanced search engine operators to find GUIDs.

## Files Included
- `advanced_guid_search.py` - Advanced search tool
- `requirements.txt` - Python dependencies

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set API keys
export GOOGLE_CSE_KEY=your_key
export GOOGLE_CSE_CX=your_cx
export BING_KEY=your_key

# Full GUID search with all techniques
python advanced_guid_search.py search YOUR-GUID --types all

# Partial pattern search
python advanced_guid_search.py search "09b018fe-6f20-80a5-****-**********" --pattern

# List queries for a GUID
python advanced_guid_search.py list-queries YOUR-GUID

# View statistics
python advanced_guid_search.py stats
```

## Features
- ✅ 14+ search operator techniques
- ✅ Partial pattern support with wildcards
- ✅ Exact phrase, wildcards, proximity, exclusions
- ✅ File type filtering (PDF, DOC, TXT, JSON)
- ✅ Site-specific searches
- ❌ Requires API keys

## Search Operators
- Exact match, wildcards, OR/AND
- Proximity (AROUND, NEAR)
- inurl:, intitle:, filetype:, site:
- Exclusions, related sites, cached versions

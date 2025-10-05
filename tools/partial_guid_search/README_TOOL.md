# Partial GUID Search - GUID Fragment Finder

Search for GUID fragments when the full GUID is unknown.

## Files Included
- `partial_guid_search.py` - Fragment search tool
- `requirements.txt` - Python dependencies

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set API keys
export GOOGLE_CSE_KEY=your_key
export GOOGLE_CSE_CX=your_cx
export BING_KEY=your_key
export GITHUB_TOKEN=your_token

# Search for partial GUID
python partial_guid_search.py search 09b018fe-6f20-80a5-bbdb-5a963e1231ae

# Specific strategies
python partial_guid_search.py search GUID --strategies prefix,suffix,first_half

# View statistics
python partial_guid_search.py stats
```

## Features
- ✅ Multiple fragment strategies (prefix, suffix, sections, halves)
- ✅ Multi-provider search
- ❌ Requires API keys

## Fragment Strategies
- `prefix` - First 8 characters
- `suffix` - Last 8 characters  
- `first_section` - First GUID section
- `last_section` - Last GUID section
- `first_half` - First 3 sections
- `second_half` - Last 2 sections

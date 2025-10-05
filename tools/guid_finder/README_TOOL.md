# GUID Finder - Web Occurrence Scanner

Search the web for where GUIDs are being used or referenced.

## Files Included
- `guid_finder.py` - Web occurrence finder
- `guid_utils.py` - GUID utility library (dependency)
- `requirements.txt` - Python dependencies
- `GUID_FINDER.md` - Complete documentation

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set API keys
export GOOGLE_CSE_KEY=your_key
export GOOGLE_CSE_CX=your_cx
export BING_KEY=your_key
export GITHUB_TOKEN=your_token

# Search from tested database
python guid_finder.py scan --source-type tested --hits-only --providers google,bing,github

# Search from generated database
python guid_finder.py scan --source-type generated --guid-db ../guid_generator/generated_guids.db

# Search from text file
python guid_finder.py scan --source-type file --guid-db guids.txt

# View statistics
python guid_finder.py stats
```

## Features
- ✅ Multi-source GUID loading (tested DB, generated DB, or file)
- ✅ Web search (Google, Bing, GitHub)
- ✅ URL status checking
- ✅ Content indexing (optional)
- ❌ Requires API keys

## Use Cases
- Find where discovered GUIDs are mentioned
- Discover GUID usage context
- Track GUID references across platforms

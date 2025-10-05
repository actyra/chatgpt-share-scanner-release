# CDX Probe - Main ChatGPT Share Scanner

The primary tool for discovering and analyzing ChatGPT share links.

## Files Included
- `cdx_probe.py` - Main scanner application
- `guid_utils.py` - GUID utility library (dependency)
- `requirements.txt` - Python dependencies
- `README.md` - Full project documentation
- `TOOLS_REFERENCE.md` - Complete tools reference

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# FREE: Discover shares via CDX (no API keys needed)
python cdx_probe.py discover --providers cdx --year-from 2023 --year-to 2025 --limit 5000 --out found.txt

# Brute-force synthetic GUID testing
python cdx_probe.py brute-force --attempts 10000 --delay 0.3 --resume

# Build searchable database
python cdx_probe.py index --urls found.txt --db shares.db

# Search the database
python cdx_probe.py search --query "python" --db shares.db

# View GUID statistics
python cdx_probe.py guid-stats
```

## Features
- Multi-provider discovery (CDX, Common Crawl, Google, Bing, GitHub, Reddit)
- Brute-force synthetic GUID testing
- Full-text search engine (SQLite FTS5)
- URL status checking
- Complete GUID tracking

## Documentation
See `README.md` and `TOOLS_REFERENCE.md` for complete documentation.

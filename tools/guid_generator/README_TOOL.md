# GUID Generator - Standalone Synthetic GUID Generator

Generate synthetic GUID-formatted strings and store in database.

## Files Included
- `guid_generator.py` - GUID generator application
- `guid_utils.py` - GUID utility library (dependency)
- `requirements.txt` - Python dependencies

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Generate 10,000 synthetic GUIDs
python guid_generator.py generate --count 10000 --pattern random

# Generate UUID v4 format GUIDs
python guid_generator.py generate --count 5000 --pattern uuid4

# View statistics
python guid_generator.py stats

# Export to file
python guid_generator.py export --out guids.txt --limit 1000
```

## Features
- ✅ Two patterns: random and UUID v4 compliant
- ✅ Automatic deduplication
- ✅ Batch tracking
- ✅ Export capabilities
- ✅ NO API keys required
- ✅ Completely offline

## Use Cases
- Generate test datasets
- Create GUID pools for research
- Build synthetic pattern libraries

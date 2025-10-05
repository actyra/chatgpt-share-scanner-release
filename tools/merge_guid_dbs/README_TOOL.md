# Merge GUID Databases - Database Merger

Combine multiple GUID databases into one unified database.

## Files Included
- `merge_guid_dbs.py` - Database merger
- `requirements.txt` - Python dependencies

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Merge tested and generated databases
python merge_guid_dbs.py merge \
  --tested-db ../cdx_probe/tested_guids.db \
  --generated-db ../guid_generator/generated_guids.db \
  --output all_guids.db

# View merged statistics
python merge_guid_dbs.py stats --db all_guids.db

# Export all GUIDs
python merge_guid_dbs.py export --db all_guids.db --out all_guids.txt
```

## Features
- ✅ Merges tested + generated databases
- ✅ Automatic deduplication
- ✅ Unified schema with all metadata
- ✅ Source tracking (which DB each GUID came from)
- ✅ Export capabilities
- ✅ NO API keys required

## Use Cases
- Consolidate findings from multiple sources
- Create unified GUID datasets
- Track GUID origins

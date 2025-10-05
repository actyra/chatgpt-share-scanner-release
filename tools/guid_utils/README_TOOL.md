# GUID Utils - Reusable GUID Library

Python module for GUID generation and database operations.

## Files Included
- `guid_utils.py` - Main library module
- `example_guid_usage.py` - Usage examples
- `requirements.txt` - Python dependencies

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run examples
python example_guid_usage.py
```

## Library Functions

```python
from guid_utils import (
    generate_random_guid,          # UUID v4 format
    generate_random_guid_simple,   # Fully random
    init_guid_database,            # Create database
    save_tested_guid,              # Save GUID test result
    load_tested_guids,             # Load all tested GUIDs
    get_guid_stats,                # Get statistics
    get_hits_from_db,              # Get discovered GUIDs
    search_guid                    # Search for GUID pattern
)

# Generate GUIDs
guid = generate_random_guid()

# Database operations
conn = init_guid_database("test.db")
save_tested_guid(conn, guid, 200, "uuid4")
stats = get_guid_stats("test.db")
```

## Features
- ✅ Synthetic GUID generation (2 patterns)
- ✅ Database initialization and management
- ✅ Statistics and querying
- ✅ GUID searching
- ✅ NO API keys required
- ✅ Completely standalone

## Use Cases
- Import into any Python project
- Build custom GUID tools
- Reusable database operations

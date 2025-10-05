# ChatGPT Share Scanner v2 - Tools

Individual tool releases with standalone functionality.

## 📂 Directory Structure

```
tools/
├── cdx_probe/              # Main scanner (all features)
├── guid_generator/         # Standalone GUID generator
├── guid_finder/            # Web occurrence finder
├── partial_guid_search/    # Fragment search
├── advanced_guid_search/   # Advanced search operators
├── merge_guid_dbs/         # Database merger
├── guid_utils/             # Reusable Python library
└── examples/               # Usage examples
```

## 🚀 Quick Start by Tool

### 1. **cdx_probe** - Main Scanner
```bash
cd cdx_probe
pip install -r requirements.txt
python cdx_probe.py discover --providers cdx --limit 5000 --out found.txt
```
**Use for:** Comprehensive GUID discovery, brute-force testing, search engine

### 2. **guid_generator** - GUID Generator
```bash
cd guid_generator
pip install -r requirements.txt
python guid_generator.py generate --count 10000
```
**Use for:** Generating synthetic GUID datasets (no testing)

### 3. **guid_finder** - Web Finder
```bash
cd guid_finder
pip install -r requirements.txt
python guid_finder.py scan --source-type tested --hits-only
```
**Use for:** Finding where GUIDs are used on the web (requires API keys)

### 4. **partial_guid_search** - Fragment Search
```bash
cd partial_guid_search
pip install -r requirements.txt
python partial_guid_search.py search YOUR-GUID --strategies prefix,suffix
```
**Use for:** Searching for GUID fragments (requires API keys)

### 5. **advanced_guid_search** - Advanced Operators
```bash
cd advanced_guid_search
pip install -r requirements.txt
python advanced_guid_search.py search "09b018fe-****-****-****-**********" --pattern
```
**Use for:** Advanced search with operators and partial patterns (requires API keys)

### 6. **merge_guid_dbs** - Database Merger
```bash
cd merge_guid_dbs
pip install -r requirements.txt
python merge_guid_dbs.py merge --tested-db ../cdx_probe/tested_guids.db --generated-db ../guid_generator/generated_guids.db
```
**Use for:** Merging multiple GUID databases

### 7. **guid_utils** - Python Library
```bash
cd guid_utils
pip install -r requirements.txt
python example_guid_usage.py
```
**Use for:** Importing GUID functions into your own projects

### 8. **examples** - Usage Demos
```bash
cd examples
pip install -r requirements.txt
python example_guid_usage.py
```
**Use for:** Learning the guid_utils library

## 📊 Feature Comparison

| Tool | Free? | API Keys? | Database | Primary Use |
|------|-------|-----------|----------|-------------|
| **cdx_probe** | ✅ (CDX) | Optional | tested_guids.db | Main scanner, all features |
| **guid_generator** | ✅ | ❌ | generated_guids.db | Generate synthetic GUIDs |
| **guid_finder** | ❌ | ✅ | guid_occurrences.db | Find GUID web usage |
| **partial_guid_search** | ❌ | ✅ | partial_guid_results.db | Search GUID fragments |
| **advanced_guid_search** | ❌ | ✅ | advanced_search_results.db | Advanced operators |
| **merge_guid_dbs** | ✅ | ❌ | all_guids.db | Merge databases |
| **guid_utils** | ✅ | ❌ | N/A | Python library |
| **examples** | ✅ | ❌ | example_guids.db | Learning/demos |

## 🔑 API Keys Setup

Tools that require API keys:
- `guid_finder`
- `partial_guid_search`
- `advanced_guid_search`

```bash
export GOOGLE_CSE_KEY=your_key
export GOOGLE_CSE_CX=your_cx
export BING_KEY=your_key
export GITHUB_TOKEN=your_token
```

## 💡 Common Workflows

### Workflow 1: Free Discovery
```bash
cd cdx_probe
python cdx_probe.py discover --providers cdx --limit 5000 --out found.txt
python cdx_probe.py index --urls found.txt --db shares.db
python cdx_probe.py search --query "python" --db shares.db
```

### Workflow 2: Synthetic Testing
```bash
cd guid_generator
python guid_generator.py generate --count 10000

cd ../cdx_probe
python cdx_probe.py brute-force --attempts 10000 --resume
```

### Workflow 3: Web Research (requires APIs)
```bash
cd cdx_probe
python cdx_probe.py brute-force --attempts 1000 --resume

cd ../guid_finder
python guid_finder.py scan --source-type tested --hits-only

cd ../advanced_guid_search
python advanced_guid_search.py search "09b018fe-****-****-****-**********" --pattern
```

### Workflow 4: Database Management
```bash
cd guid_generator
python guid_generator.py generate --count 5000

cd ../cdx_probe
python cdx_probe.py brute-force --attempts 5000

cd ../merge_guid_dbs
python merge_guid_dbs.py merge --output all_guids.db
python merge_guid_dbs.py stats
```

## 📚 Documentation

Each tool directory contains:
- `README_TOOL.md` - Tool-specific quick start guide
- Main script file(s)
- `requirements.txt` - Dependencies
- Additional documentation where applicable

For complete documentation, see `cdx_probe/TOOLS_REFERENCE.md`

## 🛠️ Development

### Using guid_utils in Your Own Project

```python
# Copy guid_utils.py to your project
from guid_utils import generate_random_guid, init_guid_database

# Use the functions
guid = generate_random_guid()
conn = init_guid_database("my_app.db")
```

### Dependencies

All tools use:
- Python 3.6+
- `requests>=2.31.0`

Additional for guid_finder:
- `beautifulsoup4>=4.12.0`

## 📦 Installation

Each tool is self-contained. To use a tool:

1. Navigate to tool directory
2. Install dependencies: `pip install -r requirements.txt`
3. Run the tool

No global installation needed!

## 🎯 Recommendations

**Start here:**
- New users → `cdx_probe` (free, most features)
- GUID generation → `guid_generator`
- Python library → `guid_utils`

**Advanced users:**
- Web research → `guid_finder` + `advanced_guid_search`
- Pattern analysis → `partial_guid_search`
- Data management → `merge_guid_dbs`

---

**Version:** 2.0
**Last Updated:** 2025-10-05
**Tools Count:** 8

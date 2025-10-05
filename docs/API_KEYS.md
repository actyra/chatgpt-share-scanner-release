# API Keys Setup Guide

Some advanced tools require API keys for web search functionality. **Note**: Core functionality (CDX discovery, brute-force, pattern analysis) works without any API keys.

## Which Tools Require API Keys?

| Tool | Required APIs | Free Tier Available |
|------|--------------|---------------------|
| **guid_finder** | Google CSE, Bing, GitHub | Yes (limited) |
| **partial_guid_search** | Google CSE, Bing | Yes (limited) |
| **advanced_guid_search** | Google CSE, Bing | Yes (limited) |
| **cdx_probe** | None | N/A |
| **analyze_guid_pattern** | None | N/A |
| **guid_generator** | None | N/A |

## Setup Instructions

### 1. Google Custom Search Engine (CSE)

**Free Tier**: 100 queries/day

#### Step 1: Create API Key
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable "Custom Search API"
4. Go to "Credentials" → "Create Credentials" → "API Key"
5. Copy your API key

#### Step 2: Create Custom Search Engine
1. Go to [Programmable Search Engine](https://programmablesearchengine.google.com/)
2. Click "Add" to create new search engine
3. Under "Sites to search": Choose "Search the entire web"
4. Create and copy your Search Engine ID (CX)

#### Step 3: Set Environment Variables
```bash
export GOOGLE_CSE_KEY="your-api-key-here"
export GOOGLE_CSE_CX="your-search-engine-id-here"
```

### 2. Bing Search API

**Free Tier**: 1,000 queries/month

#### Steps:
1. Go to [Azure Portal](https://portal.azure.com/)
2. Create "Bing Search v7" resource
3. Copy your API key from "Keys and Endpoint"

```bash
export BING_KEY="your-bing-api-key-here"
```

### 3. GitHub Token

**Free Tier**: 5,000 requests/hour (authenticated)

#### Steps:
1. Go to GitHub Settings → Developer Settings
2. Personal Access Tokens → Generate new token
3. Select scopes: `public_repo` (or none for public search)
4. Copy your token

```bash
export GITHUB_TOKEN="your-github-token-here"
```

## Persistent Configuration

### Option 1: Shell Profile

Add to `~/.bashrc` or `~/.zshrc`:

```bash
# ChatGPT Share Scanner API Keys
export GOOGLE_CSE_KEY="your-key"
export GOOGLE_CSE_CX="your-cx"
export BING_KEY="your-key"
export GITHUB_TOKEN="your-token"
```

### Option 2: .env File

Create `.env` in project root:

```bash
GOOGLE_CSE_KEY=your-key
GOOGLE_CSE_CX=your-cx
BING_KEY=your-key
GITHUB_TOKEN=your-token
```

Load with:
```python
from dotenv import load_dotenv
load_dotenv()
```

## Testing Your Setup

### Test Google CSE
```bash
python tools/guid_finder/guid_finder.py scan \
  --source-type file \
  --guid-db test_guids.txt \
  --providers google \
  --limit 1
```

### Test Bing
```bash
python tools/guid_finder/guid_finder.py scan \
  --source-type file \
  --guid-db test_guids.txt \
  --providers bing \
  --limit 1
```

### Test GitHub
```bash
python tools/guid_finder/guid_finder.py scan \
  --source-type file \
  --guid-db test_guids.txt \
  --providers github \
  --limit 1
```

## Rate Limits & Best Practices

### Google CSE
- **Limit**: 100 queries/day (free tier)
- **Cost**: $5 per 1,000 queries after free tier
- **Tip**: Use `--limit` parameter to control query count

### Bing Search
- **Limit**: 1,000 queries/month (free tier)
- **Cost**: Varies by tier
- **Tip**: Combine with other providers to distribute load

### GitHub
- **Limit**: 5,000 requests/hour (authenticated)
- **Limit**: 60 requests/hour (unauthenticated)
- **Tip**: Always use authentication token

## Troubleshooting

### "Invalid API Key" Error
- Verify key is correctly copied (no extra spaces)
- Check that API is enabled in cloud console
- Verify environment variable is set: `echo $GOOGLE_CSE_KEY`

### "Quota Exceeded" Error
- Check usage in respective dashboards
- Wait for quota reset (usually 24 hours)
- Consider upgrading to paid tier

### "No Results Found"
- Not all GUIDs will have web occurrences
- Try different search providers
- Check if GUID is in discovered_shares.txt

## Free Alternatives

If you don't want to use paid APIs, you can still use:

1. **CDX API** (Free, unlimited)
   ```bash
   python cdx_probe.py discover --providers cdx
   ```

2. **Common Crawl** (Free, large dataset)
   ```bash
   python cdx_probe.py discover --providers commoncrawl
   ```

3. **Brute-Force** (Free, no API needed)
   ```bash
   python cdx_probe.py brute-force --pattern uuid8
   ```

## Security Notes

- **Never commit API keys** to version control
- Store keys in environment variables or .env files
- Add .env to .gitignore (already included)
- Rotate keys regularly
- Use minimal required scopes/permissions

## Cost Optimization

1. **Use Free Tiers First**: Start with free quotas before upgrading
2. **Limit Queries**: Use `--limit` parameter to control costs
3. **Cache Results**: Tools cache to SQLite to avoid duplicate queries
4. **Combine Methods**: Mix free (CDX) and paid (search) providers

---

**Need Help?** Open an issue on GitHub with your (sanitized) error message.

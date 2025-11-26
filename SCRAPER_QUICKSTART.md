# Quick Start: Gospel Song Scraper

## Installation

```bash
cd backend
venv\Scripts\activate  # Windows
pip install beautifulsoup4 lxml
```

## Usage Examples

### Command Line (Fast)

```bash
# Scrape 10 Nigerian gospel songs
python backend/song_scraper.py nigerian 10

# Scrape 5 American gospel songs
python backend/song_scraper.py american 5

# Search for a specific song
python backend/song_scraper.py search "Way Maker - Sinach"

# Get help
python backend/song_scraper.py help
```

### Interactive Mode

```bash
python backend/song_scraper.py
# Then follow the prompts
```

## What Gets Scraped

### Nigerian Gospel Songs
- Way Maker - Sinach
- Great Jehovah - Nathaniel Bassey
- Imela - Nathaniel Bassey
- And more popular hits...

### American Gospel Songs
- Amazing Grace - Kirk Franklin
- Break Every Chain - Tasha Cobbs
- Intentional - Travis Greene
- And more top hits...

## Output

Songs are automatically:
- ✅ Saved to `songs_library/`
- ✅ Formatted in the correct format
- ✅ Added to metadata
- ✅ Ready to use immediately

## Notes

- Rate limited (2 seconds between requests)
- Respects website terms of service
- Skips songs that already exist
- For personal/educational use only

See `SONG_SCRAPER_GUIDE.md` for detailed documentation.


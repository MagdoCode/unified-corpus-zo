# Adding New Sources

Guide to populating your own source databases for use with the Unified Corpus skill.

---

## Essay Sources

### GPAC Advisory Council Essays

Each author has a dedicated scraper in the GPAC advisory council workspace:

| Author | Scraper |
|--------|---------|
| Albert Wenger | `scrape_albert_wenger.py` |
| Alfred Lin | `scrape_alfred.py` |
| Ben Thompson | `scrape_ben_thompson.py` |
| Sarah Tavel | `scrape_sarahtavel.py` |
| Tomasz Tunguz | `scrape_tomasz.py` |

Run a scraper to fetch new essays, then `ingest.py` to chunk and embed them.

### Generic RSS / Blog Feeds

For other blogs or newsletters:

1. **Fetch the RSS/HTML feed**
2. **Extract articles** — parse titles, authors, URLs, publication dates
3. **Scrape content** — fetch each article URL, extract full text
4. **Chunk text** — split into ~500-token chunks with overlap
5. **Store in source DB** with schema below

### Required Essay Source Schema

Your essay DuckDB must have a table `essays` with at minimum:

| Column | Type | Description |
|--------|------|-------------|
| `chunk_text` | VARCHAR | Text chunk content |
| `title` | VARCHAR | Essay/article title |
| `author` | VARCHAR | Author name |
| `url` | VARCHAR | Source URL |
| `id` | INTEGER | Unique chunk ID (auto) |

```sql
CREATE TABLE essays (
    id          INTEGER PRIMARY KEY,
    chunk_text  VARCHAR NOT NULL,
    title       VARCHAR,
    author      VARCHAR,
    url         VARCHAR,
    scraped_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## Podcast Sources

### Via RSS + Transcription Pipeline

1. **Add podcast RSS feed** to your fetch script
2. **Download audio** from episode enclosures
3. **Transcribe** using Zo's `transcribe_audio` tool
4. **Store in source DB** with schema below

### Required Podcast Source Schema

Your podcast DuckDB must have a table `episodes` with at minimum:

| Column | Type | Description |
|--------|------|-------------|
| `episode_name` | VARCHAR | Episode title |
| `podcast_name` | VARCHAR | Show name |
| `guests` | VARCHAR | Guest names (nullable) |
| `transcript` | VARCHAR | Full transcript text |
| `transcript_url` | VARCHAR | Transcript source URL (nullable) |
| `youtube_url` | VARCHAR | YouTube URL (fallback) |
| `id` | INTEGER | Unique episode ID (auto) |

```sql
CREATE TABLE episodes (
    id              INTEGER PRIMARY KEY,
    episode_name    VARCHAR,
    podcast_name    VARCHAR,
    guests          VARCHAR,
    transcript     VARCHAR,
    transcript_url VARCHAR,
    youtube_url     VARCHAR,
    scraped_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### YouTube Auto-Generated Captions (Fallback)

When no transcript is available and a YouTube URL exists:

```python
from youtube_transcript_api import YouTubeTranscriptApi
# Fetch video ID from URL, get transcript
```

⚠️ YouTube auto-captions are low quality — use as last resort only.

---

## Building Your Corpus

After your source DBs are populated:

```bash
python3 Skills/unified-corpus/scripts/build_db.py \
  --gpac-db /path/to/your/essays.db \
  --podcast-db /path/to/your/podcasts.db \
  --output /path/to/your/corpus.db
```

Then query:

```bash
python3 Skills/unified-corpus/scripts/query.py \
  "What advice do VCs give about Series A fundraising?" \
  5 \
  --db /path/to/your/corpus.db
```

---

## tips

- **Chunk size matters** — ~500 tokens with ~50 token overlap captures semantic units without dilution
- **Transcript quality** — human-edited transcripts >> auto-captions >> RSS summaries
- **Deduplication** — check URL uniqueness before inserting to avoid duplicate chunks
- **Embedding model** — `all-MiniLM-L6-v2` (384-dim) is the default; fast and high quality for semantic search
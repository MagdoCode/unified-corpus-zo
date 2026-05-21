# How to Get Started with the Unified Corpus Skill

Build your own personal knowledge base of essays and podcasts — then ask it anything using natural language.

---

## What This Skill Does

Takes sources you choose (podcast transcripts, blog posts, essays) → embeds them into a searchable database → lets you ask questions and get cited answers.

**Example use cases:**
- "What does this VC think about Series A fundraising?"
- "What advice do founders give about hiring their first 10 employees?"
- "Summarize this podcast guest's key points"

---

## Prerequisites

- Zo Computer account
- Python packages: `duckdb`, `sentence-transformers`

```bash
pip install duckdb sentence-transformers
```

The skill uses a local open-source embedding model (`all-MiniLM-L6-v2` from sentence-transformers) — no external API required.

---

## Step 1: Prepare Your Source Data

You need at least one source database in DuckDB format. You can use essays only, podcasts only, or both.

### Option A: Podcast Transcripts Only

Set up the [Podcast RSS Ingest skill](/?t=skills&s=podcast-rss-ingest) to automatically pull episodes from RSS feeds, transcribe them, and store them in a DuckDB.

Or build your own pipeline — your source DB just needs a table called `episodes` with these columns:

| Column | Example |
|--------|---------|
| `episode_name` | "Why Sam Altman is Wrong About AI" |
| `podcast_name` | "Invest Like the Best" |
| `guests` | "Patrick Collision" |
| `transcript` | full episode transcript text... |
| `transcript_url` | https://... (optional) |
| `youtube_url` | https://youtube.com/... (fallback) |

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

### Option B: Essays / Blog Posts Only

Scrape content from your favorite writers and store in a DuckDB with a table called `essays`:

| Column | Example |
|--------|---------|
| `chunk_text` | "The best founders I've backed..." |
| `title` | "What I Look for in Series A" |
| `author` | "Sarah Tavel" |
| `url` | https://sarahtavel.com/... |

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

### Option C: Both Sources

Have one DuckDB for essays and another for podcasts — you'll merge them in the next step.

---

## Step 2: Build Your Corpus

Run the build script to embed your sources into a unified search corpus:

```bash
python3 Skills/unified-corpus/scripts/build_db.py \
  --gpac-db /path/to/essays.db \
  --podcast-db /path/to/podcasts.db \
  --output /path/to/my-corpus.db
```

**You can also build from just one source:**

```bash
# Essays only
python3 Skills/unified-corpus/scripts/build_db.py \
  --gpac-db /path/to/essays.db \
  --output /path/to/my-corpus.db

# Podcasts only
python3 Skills/unified-corpus/scripts/build_db.py \
  --podcast-db /path/to/podcasts.db \
  --output /path/to/my-corpus.db
```

Expected output:
```
[0.0s] Loading all-MiniLM-L6-v2...
[1.2s] GPAC essays: 1,240 chunks
[8.4s] DONE — 1,240 total rows
```

The corpus is a single DuckDB file — move it anywhere, back it up, share the path.

---

## Step 3: Ask Questions

Query your corpus with natural language:

```bash
python3 Skills/unified-corpus/scripts/query.py \
  "What does Sarah Tavel say about pre-product revenue startups?" \
  5 \
  --db /path/to/my-corpus.db
```

Output is JSON with scored results:

```json
{
  "question": "What does Sarah Tavel say about pre-product revenue startups?",
  "results": [
    {
      "score": 0.89,
      "source": "GPAC",
      "title": "What I Look for in Series A",
      "author": "Sarah Tavel",
      "url": "https://sarahtavel.com/...",
      "excerpt": "The best signal I've found is when founders have..."
    }
  ]
}
```

---

## Step 4: Automate It (Optional)

Set up a nightly agent to:
1. Check for new podcast episodes and transcribe them
2. Re-build the corpus with new content

Go to [Automations](/?t=automations) and create a new scheduled agent:

**Instruction:**
> Run the podcast RSS ingest pipeline to check for new episodes, transcribe any without transcripts, and store in /path/to/podcasts.db. Then run `python3 Skills/unified-corpus/scripts/build_db.py --podcast-db /path/to/podcasts.db --output /path/to/my-corpus.db`. Report the number of new episodes added.

**Schedule:** Daily at 2:00 AM ET

---

## Troubleshooting

**"model not found"**
```bash
pip install sentence-transformers
```

**"sentence-transformers not found"** → Run `pip install sentence-transformers`

**"no such table: episodes"**
Check your source DB schema matches the required columns above.

**Corpus is empty after build**
Verify your source DBs have data: `duckdb /path/to/essays.db -c "SELECT COUNT(*) FROM essays"`.

**Empty results** → Make sure your source DB has the column names exactly as documented in `references/SOURCES.md`. Column names are case-sensitive.

---

## Quick Reference

| Action | Command |
|--------|---------|
| Build corpus | `python3 Skills/unified-corpus/scripts/build_db.py --gpac-db X --podcast-db Y --output Z` |
| Ask a question | `python3 Skills/unified-corpus/scripts/query.py "question" 5 --db /path/to/corpus.db` |
| Check corpus stats | `duckdb /path/to/corpus.db -c "SELECT source, COUNT(*) FROM content GROUP BY source"` |
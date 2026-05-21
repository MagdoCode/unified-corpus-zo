---
name: unified-corpus
description: Build and query a unified embedding corpus from essay and podcast transcript sources. Users provide their own source databases; the skill handles embedding, storage, and semantic search with cited answers.
compatibility: Created for Zo Computer
metadata:
  author: zach.zo.computer
---

# Unified Corpus Skill

Query your personal knowledge base of essays and podcast transcripts using natural language. The skill searches a unified DuckDB corpus and returns cited answers.

## Setup

### 1. Prerequisites

- Source DuckDB databases containing your essays and/or podcast transcripts

### 2. Build Your Corpus

Run the build script with your source database paths:

```bash
python3 Skills/unified-corpus/scripts/build_db.py \
  --gpac-db /path/to/your/gpac.db \
  --podcast-db /path/to/your/podcasts.db \
  --output /path/to/output.db
```

Both source DBs are optional — pass one or both:
- `--gpac-db` — essays DB with an `essays` table (expects columns: `chunk_text`, `title`, `author`, `url`)
- `--podcast-db` — podcast DB with an `episodes` table (expects columns: `episode_name`, `podcast_name`, `guests`, `transcript`, `url`)

### 3. Query the Corpus

```bash
python3 Skills/unified-corpus/scripts/query.py "Your question here" 5
```

Output is JSON with ranked results including score, source, title, author, URL, and excerpt.

## Workflow

1. **Add sources** — Ingest essays/podcasts into your own source DBs
2. **Build corpus** — `build_db.py` re-embeds all content into a unified corpus
3. **Query** — Ask questions, get cited answers from your sources

## Adding New Sources

See `references/SOURCES.md` for detailed guidance on:
- Essay sources: RSS feeds, scraped blogs, GPAC council essays
- Podcast sources: RSS + transcription pipeline, YouTube captions
- Schema requirements for source databases

## Requirements

- DuckDB corpus at `/home/workspace/gpac-advisory-council/data.duckdb`
- Or any corpus built with `scripts/build_db.py`
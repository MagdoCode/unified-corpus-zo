# Unified Corpus Skill — Setup Guide for Zo Users

A step-by-step guide for your friend to install the Unified Corpus skill and build their own searchable knowledge base.

---

## What You'll Get

A personal Q&A system over sources you choose — podcast transcripts, blog posts, essays, investor letters. Ask natural questions, get answers with citations.

---

## Step 1: Get the Skill Files

Download from: **https://zo.pub/zach/unified-corpus**

This contains:

- `file SKILL.md` — skill manifest
- `file HOWTO.md` — this guide
- `file scripts/build_db.py` — builds your corpus
- `file scripts/query.py` — asks questions
- `file references/SOURCES.md` — schema docs

Save all files to `/home/workspace/Skills/unified-corpus/` on your Zo.

---

## Step 2: Install Python Dependencies

In your Zo terminal, run:

```bash
pip install duckdb sentence-transformers
```

This installs everything needed — the skill uses a local open-source embedding model (`all-MiniLM-L6-v2`) that runs entirely on your Zo, no external API required.

---

## Step 4: Prepare Your Source Databases

The unified corpus can include essays, podcasts, or both. You need at least one.

### Option A: Podcast Transcripts

If you already use the **Podcast Transcript Agent** skill, you already have this. Skip to Step 5.

If starting fresh, create a DuckDB with this schema:

```bash
duckdb /home/workspace/my-podcasts.db -c "
CREATE TABLE episodes (
  id INTEGER PRIMARY KEY,
  podcast_name VARCHAR,
  episode_name VARCHAR,
  episode_date DATE,
  audio_url VARCHAR,
  transcript TEXT,
  transcript_source VARCHAR,
  url VARCHAR
);
"
```

Then populate it using the [Podcast RSS Ingest skill](https://github.com/zocomputer/skills/tree/main/podcast-rss-ingest) or by hand.

### Option B: Essays / Blog Posts

Create a DuckDB with this schema:

```bash
duckdb /home/workspace/my-essays.db -c "
CREATE TABLE essays (
  id INTEGER PRIMARY KEY,
  title VARCHAR,
  author VARCHAR,
  url VARCHAR,
  published_date DATE,
  text TEXT,
  source VARCHAR
);
"
```

To populate it:

- Use the [GPAC Advisory Council ingest scripts](https://github.com/zocomputer/skills/tree/main/gpac-advisor) as a reference
- Or write your own scraper that inserts rows into the `essays` table
- See `file references/SOURCES.md` in the skill for the full scraping guide

---

## Step 5: Build Your Corpus

Run the build script pointing at your source DB(s):

**Essays only:**

```bash
python3 /home/workspace/Skills/unified-corpus/scripts/build_db.py 
  --gpac-db /home/workspace/my-essays.db 
  --output /home/workspace/my-corpus.db
```

**Podcasts only:**

```bash
python3 /home/workspace/Skills/unified-corpus/scripts/build_db.py 
  --podcast-db /home/workspace/my-podcasts.db 
  --output /home/workspace/my-corpus.db
```

**Both:**

```bash
python3 /home/workspace/Skills/unified-corpus/scripts/build_db.py 
  --gpac-db /home/workspace/my-essays.db 
  --podcast-db /home/workspace/my-podcasts.db 
  --output /home/workspace/my-corpus.db
```

Building takes \~5–20 minutes depending on how much content you have. The script shows progress.

---

## Step 6: Ask Questions

```bash
python3 /home/workspace/Skills/unified-corpus/scripts/query.py "What do investors say about hiring a VP of sales?" 5 --db /home/workspace/my-corpus.db
```

Output is JSON with ranked results — each result has a score, source, title, author, URL, and excerpt.

To get a nice readable answer (not just raw JSON), add a rule in Zo to pipe the output through a synthesizer. Or just ask Zo directly in chat:

> "Run `python3 /home/workspace/Skills/unified-corpus/scripts/query.py "your question" 5` and summarize the results."

---

## Step 7: (Optional) Set Up a Scheduled Agent

So you don't have to manually run the build every time sources update:

1. Go to [Zo Automations](/?t=automations)
2. Create a new scheduled agent
3. Set it to run daily or weekly
4. Instruction:

```markdown
Run the unified corpus build:
python3 /home/workspace/Skills/unified-corpus/scripts/build_db.py --gpac-db /home/workspace/my-essays.db --podcast-db /home/workspace/my-podcasts.db --output /home/workspace/my-corpus.db

If new content was added, text me a summary: how many new essay chunks and podcast chunks were added.
```

---

## Quick Reference

| Command | What it does |
| --- | --- |
| Build from essays only | `--gpac-db /path/to/db --output /path/to/out.db` |
| Build from podcasts only | `--podcast-db /path/to/db --output /path/to/out.db` |
| Ask a question | `python3 scripts/query.py "question" 5 --db /path/to/corpus.db` |
| Check corpus size | `duckdb /path/to/corpus.db -c "SELECT COUNT(*) FROM content"` |

---

## Troubleshooting

**"sentence-transformers not found"** → Run `pip install sentence-transformers`

**Empty results** → Make sure your source DB has the column names exactly as documented in `references/SOURCES.md`. Column names are case-sensitive.

**Build is slow** → Normal. Embedding ~1000 chunks takes 5–10 minutes. Larger corpuses (10k+ chunks) may take 30+ minutes.

---

## Need Help?

- Full schema docs: `file references/SOURCES.md` in the skill folder
- How-to guide: `file HOWTO.md` in the skill folder
- Ask in the [Zo Discord](https://discord.gg/invite/zocomputer)
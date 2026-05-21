#!/usr/bin/env python3
"""Build unified corpus — re-embeds GPAC and/or podcast sources into a unified DuckDB.

Usage:
    python3 build_db.py --gpac-db /path/to/gpac.db --podcast-db /path/to/pod.db --output /path/to/out.db
    python3 build_db.py --gpac-db /path/to/gpac.db --output /path/to/out.db
    python3 build_db.py --podcast-db /path/to/pod.db --output /path/to/out.db
"""

import argparse, os, sys, json, time
import duckdb
from sentence_transformers import SentenceTransformer

MODEL = "all-MiniLM-L6-v2"
BATCH = 64

log = open("/tmp/unified-corpus-build-log.txt", "w")

def info(msg):
    print(msg, flush=True)
    log.write(msg + "\n"); log.flush()

def parse_args():
    parser = argparse.ArgumentParser(description="Build unified corpus from GPAC and podcast sources")
    parser.add_argument("--gpac-db", default="", help="Path to GPAC DuckDB with essays table")
    parser.add_argument("--podcast-db", default="", help="Path to podcast DuckDB with episodes table")
    parser.add_argument("--output", required=True, help="Path for output unified corpus DuckDB")
    parser.add_argument("--model", default=MODEL, help="SentenceTransformer model name")
    return parser.parse_args()

def main():
    t0 = time.time()
    args = parse_args()
    info(f"[{t0}] Starting build — model: {args.model}")
    info(f"  GPAC DB:      {args.gpac_db or '(none)'}")
    info(f"  Podcast DB:   {args.podcast_db or '(none)'}")
    info(f"  Output DB:    {args.output}")

    if not args.gpac_db and not args.podcast_db:
        print("ERROR: At least one source DB (--gpac-db or --podcast-db) is required.", file=sys.stderr)
        sys.exit(1)

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)
    if os.path.exists(args.output):
        os.remove(args.output)

    con = duckdb.connect(args.output)
    con.execute("""
        CREATE TABLE content (
            id          INTEGER,
            source      VARCHAR NOT NULL,
            title       VARCHAR,
            author      VARCHAR,
            url         VARCHAR,
            text        VARCHAR NOT NULL,
            embedding   VARCHAR,
            original_id INTEGER,
            ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    info(f"[{time.time()-t0:.1f}s] Schema created")

    info(f"[{time.time()-t0:.1f}s] Loading model: {args.model}...")
    model = SentenceTransformer(args.model)
    info(f"[{time.time()-t0:.1f}s] Model loaded")

    # ── GPAC source ───────────────────────────────────────────────────────────
    if args.gpac_db:
        gpac_con = duckdb.connect(args.gpac_db, read_only=True)
        gpac_rows = gpac_con.execute(
            "SELECT chunk_text, id, title, author, url FROM essays"
        ).fetchall()
        gpac_con.close()
        info(f"[{time.time()-t0:.1f}s] Read {len(gpac_rows)} GPAC rows — embedding...")

        total = len(gpac_rows)
        for i in range(0, total, BATCH):
            batch = gpac_rows[i:i+BATCH]
            texts = [r[0] or '' for r in batch]
            embs  = model.encode(texts, show_progress_bar=False)
            for r, emb in zip(batch, embs):
                chunk_text, orig_id, title, author, url = r
                con.execute(
                    "INSERT INTO content (source, title, author, url, text, embedding, original_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ["GPAC Essay", title, author, url, chunk_text, json.dumps(emb.tolist()), orig_id]
                )
            done = min(i+BATCH, total)
            info(f"[{time.time()-t0:.1f}s] GPAC: {done}/{total} ({100*done/total:.0f}%)")

    # ── Podcast source ────────────────────────────────────────────────────────
    if args.podcast_db:
        info(f"[{time.time()-t0:.1f}s] Loading podcasts from {args.podcast_db}...")
        pod_con = duckdb.connect(args.podcast_db, read_only=True)
        pod_rows = pod_con.execute(
            "SELECT episode_name, podcast_name, guests, transcript, COALESCE(transcript_url, youtube_url), id FROM episodes WHERE transcript IS NOT NULL AND transcript != ''"
        ).fetchall()
        pod_con.close()
        info(f"Read {len(pod_rows)} podcast rows — embedding...")

        total_pod = len(pod_rows)
        for i in range(0, total_pod, BATCH):
            batch = pod_rows[i:i+BATCH]
            texts = [r[2] or '' for r in batch]  # transcript column
            embs  = model.encode(texts, show_progress_bar=False)
            for r, emb in zip(batch, embs):
                ep_name, pod_name, guests, transcript, url, orig_id = r
                title = f"{ep_name} (feat. {guests})" if guests else ep_name
                con.execute(
                    "INSERT INTO content (source, title, author, url, text, embedding, original_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ["Podcast Transcript", title, pod_name, url, transcript, json.dumps(emb.tolist()), orig_id]
                )
            done = min(i+BATCH, total_pod)
            info(f"[{time.time()-t0:.1f}s] Podcasts: {done}/{total_pod} ({100*done/total_pod:.0f}%)")

    total_rows = con.execute("SELECT COUNT(*) FROM content").fetchone()[0]
    info(f"[{time.time()-t0:.1f}s] DONE — {total_rows} total rows written to {args.output}")
    log.close()
    print(f"DONE: {total_rows} rows in {args.output}")

if __name__ == "__main__":
    main()
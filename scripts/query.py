#!/usr/bin/env python3
"""
Unified corpus semantic search — outputs JSON for skill integration.
Usage: python3 query.py "<question>" [top_k=5] [--db /path/to/corpus.db]
"""

import argparse, sys, json, math
import numpy as np
import duckdb
from sentence_transformers import SentenceTransformer

MODEL = "all-MiniLM-L6-v2"

def cosine(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9)

def main(query, top_k=5, db_path=None):
    if db_path is None:
        db_path = "/home/workspace/unified-corpus/data.duckdb"

    model = SentenceTransformer(MODEL)
    q_emb = model.encode([query])[0]

    con = duckdb.connect(db_path)
    rows = con.execute(
        "SELECT id, source, title, author, url, text, embedding FROM content WHERE embedding IS NOT NULL"
    ).fetchall()

    scored = []
    for row in rows:
        emb = json.loads(row[6])
        score = cosine(q_emb, emb)
        scored.append((score, row))

    scored.sort(reverse=True)
    results = []
    for score, (row_id, source, title, author, url, text, _) in scored[:top_k]:
        excerpt = text[:300].strip() + "..." if len(text) > 300 else text
        results.append({
            "score": round(float(score), 3),
            "source": source,
            "title": title or "",
            "author": author or "",
            "url": url or "",
            "excerpt": excerpt,
        })

    return {"question": query, "results": results}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Query unified corpus")
    parser.add_argument("question", nargs="?", default="", help="Question to search for")
    parser.add_argument("top_k", nargs="?", type=int, default=5, help="Number of results")
    parser.add_argument("--db", default="", help="Path to corpus DuckDB")
    args = parser.parse_args()

    if not args.question:
        print("Usage: python3 query.py \"<question>\" [top_k] [--db /path/to/db]", file=sys.stderr)
        sys.exit(1)

    db = args.db or None
    output = main(args.question, args.top_k, db)
    print(json.dumps(output, indent=2))
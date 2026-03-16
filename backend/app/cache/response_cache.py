"""Persistent response cache using SQLite.

Caches full RAG responses so identical queries served from disk — zero API cost.
Product data changes rarely (quarterly), so cached responses stay valid for weeks.
"""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import time
from pathlib import Path

from app.config import CACHE_DB_PATH, CACHE_TTL_DAYS


def _normalize_query(query: str) -> str:
    """Normalize query for cache key generation.

    Lowercases, strips whitespace, removes punctuation, collapses spaces.
    'Compare ULIP Plans!!' and 'compare  ulip  plans' both hit the same cache.
    """
    text = query.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)  # remove punctuation
    text = re.sub(r"\s+", " ", text)  # collapse whitespace
    return text


def _hash_query(query: str) -> str:
    """SHA-256 hash of normalized query."""
    normalized = _normalize_query(query)
    return hashlib.sha256(normalized.encode()).hexdigest()


class ResponseCache:
    """SQLite-backed response cache with TTL expiration."""

    def __init__(self, db_path: str = CACHE_DB_PATH):
        self._db_path = db_path
        self._ensure_table()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_table(self):
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS response_cache (
                    query_hash    TEXT PRIMARY KEY,
                    query_text    TEXT NOT NULL,
                    response      TEXT NOT NULL,
                    sources_json  TEXT NOT NULL DEFAULT '[]',
                    followups_json TEXT NOT NULL DEFAULT '[]',
                    model_used    TEXT NOT NULL DEFAULT '',
                    created_at    REAL NOT NULL,
                    hit_count     INTEGER NOT NULL DEFAULT 0
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_created_at
                ON response_cache(created_at)
            """)

    def get(self, query: str) -> dict | None:
        """Look up cached response. Returns None on miss or expired entry."""
        query_hash = _hash_query(query)
        ttl_seconds = CACHE_TTL_DAYS * 86400
        cutoff = time.time() - ttl_seconds

        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM response_cache WHERE query_hash = ? AND created_at > ?",
                (query_hash, cutoff),
            ).fetchone()

            if row is None:
                return None

            # Bump hit count
            conn.execute(
                "UPDATE response_cache SET hit_count = hit_count + 1 WHERE query_hash = ?",
                (query_hash,),
            )

            return {
                "response": row["response"],
                "sources": json.loads(row["sources_json"]),
                "followups": json.loads(row["followups_json"]),
                "model_used": row["model_used"],
                "cached": True,
            }

    def put(
        self,
        query: str,
        response: str,
        sources: list[dict],
        followups: list[str],
        model_used: str = "",
    ):
        """Store a response in the cache."""
        query_hash = _hash_query(query)
        normalized = _normalize_query(query)

        with self._connect() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO response_cache
                   (query_hash, query_text, response, sources_json, followups_json, model_used, created_at, hit_count)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 0)""",
                (
                    query_hash,
                    normalized,
                    response,
                    json.dumps(sources),
                    json.dumps(followups),
                    model_used,
                    time.time(),
                ),
            )

    def invalidate_all(self):
        """Clear entire cache. Call after re-ingestion or product updates."""
        with self._connect() as conn:
            conn.execute("DELETE FROM response_cache")

    def stats(self) -> dict:
        """Return cache statistics."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) as total, COALESCE(SUM(hit_count), 0) as total_hits FROM response_cache"
            ).fetchone()
            return {
                "cached_responses": row["total"],
                "total_cache_hits": row["total_hits"],
                "db_path": self._db_path,
                "ttl_days": CACHE_TTL_DAYS,
            }

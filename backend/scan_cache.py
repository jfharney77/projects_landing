"""SQLite store for per-directory scan results.

One row per scanned directory, keyed by its absolute path. Each row carries
the fingerprint the directory had when it was scanned (see
``main.project_fingerprint``), so the scanner can tell a stale row from a
fresh one without re-walking the tree. Payloads are opaque JSON; the scanner
owns their shape.

Every call opens its own short-lived connection, so the store is safe to use
from the request thread pool and the background scan worker at the same time.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS scan_results (
    path        TEXT PRIMARY KEY,
    fingerprint TEXT NOT NULL,
    scanned_at  REAL NOT NULL,
    scan_ms     REAL NOT NULL DEFAULT 0,
    payload     TEXT NOT NULL
)
"""


@dataclass
class CachedScan:
    path: str
    fingerprint: str
    scanned_at: float   # unix timestamp when the scan finished
    scan_ms: float      # how long the scan took
    payload: dict


class ScanCache:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self._init_lock = threading.Lock()
        self._initialised = False

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        if not self._initialised:
            with self._init_lock:
                if not self._initialised:
                    self.db_path.parent.mkdir(parents=True, exist_ok=True)
                    conn.execute("PRAGMA journal_mode=WAL")
                    conn.execute(SCHEMA)
                    conn.commit()
                    self._initialised = True
        return conn

    def get_many(self, paths: list[str]) -> dict[str, CachedScan]:
        """Return cached rows for the given paths (missing paths are omitted)."""
        if not paths:
            return {}
        found: dict[str, CachedScan] = {}
        conn = self._connect()
        try:
            # Chunk to stay under SQLite's bound-parameter limit.
            for start in range(0, len(paths), 500):
                chunk = paths[start:start + 500]
                marks = ",".join("?" for _ in chunk)
                rows = conn.execute(
                    f"SELECT path, fingerprint, scanned_at, scan_ms, payload "
                    f"FROM scan_results WHERE path IN ({marks})",
                    chunk,
                ).fetchall()
                for path, fingerprint, scanned_at, scan_ms, payload in rows:
                    try:
                        data = json.loads(payload)
                    except json.JSONDecodeError:
                        continue
                    found[path] = CachedScan(path, fingerprint, scanned_at, scan_ms, data)
        finally:
            conn.close()
        return found

    def get(self, path: str) -> CachedScan | None:
        return self.get_many([path]).get(path)

    def put(self, path: str, fingerprint: str, scanned_at: float, scan_ms: float, payload: dict) -> None:
        conn = self._connect()
        try:
            conn.execute(
                "INSERT INTO scan_results (path, fingerprint, scanned_at, scan_ms, payload) "
                "VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT(path) DO UPDATE SET fingerprint=excluded.fingerprint, "
                "scanned_at=excluded.scanned_at, scan_ms=excluded.scan_ms, payload=excluded.payload",
                (path, fingerprint, scanned_at, scan_ms, json.dumps(payload)),
            )
            conn.commit()
        finally:
            conn.close()

    def clear(self) -> None:
        conn = self._connect()
        try:
            conn.execute("DELETE FROM scan_results")
            conn.commit()
        finally:
            conn.close()

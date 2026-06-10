"""SQLite-backed seen store for rssdigest."""
from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class FeedItem:
    feed: str
    title: str
    link: str
    published: str
    summary: str = ""

    @property
    def key(self) -> str:
        raw = f"{self.link}|{self.title}".encode("utf-8")
        return hashlib.sha1(raw).hexdigest()


SCHEMA = """
CREATE TABLE IF NOT EXISTS seen (
    key TEXT PRIMARY KEY,
    feed TEXT NOT NULL,
    title TEXT NOT NULL,
    link TEXT NOT NULL,
    published TEXT NOT NULL
);
"""


def connect(path):
    conn = sqlite3.connect(str(path))
    conn.executescript(SCHEMA)
    return conn


def filter_new(conn, items):
    fresh = []
    for item in items:
        row = conn.execute("SELECT 1 FROM seen WHERE key = ?", (item.key,)).fetchone()
        if row is None:
            fresh.append(item)
    return fresh


def mark_seen(conn, items):
    rows = [(i.key, i.feed, i.title, i.link, i.published) for i in items]
    conn.executemany(
        "INSERT OR IGNORE INTO seen (key, feed, title, link, published) "
        "VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()

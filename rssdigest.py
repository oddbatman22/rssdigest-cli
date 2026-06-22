"""rssdigest: collect RSS items into a compact Markdown digest."""
from __future__ import annotations

import argparse
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

from render import render_digest
from store import FeedItem, connect, filter_new, mark_seen

DEFAULT_DB = Path(".rssdigest.sqlite3")
UNITS = {"h": "hours", "d": "days"}


def parse_since(text):
    text = text.strip().lower()
    if not text or text[-1] not in UNITS:
        raise ValueError(f"unsupported window: {text!r}")
    try:
        amount = int(text[:-1])
    except ValueError as exc:
        raise ValueError(f"unsupported window: {text!r}") from exc
    if amount <= 0:
        raise ValueError("window must be positive")
    return timedelta(**{UNITS[text[-1]]: amount})


def load_feeds(path):
    feeds = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            feeds.append(line)
    return feeds


def fetch(url, timeout=15):
    request = urllib.request.Request(url, headers={"User-Agent": "rssdigest/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def parse_feed(url, payload):
    root = ET.fromstring(payload)
    channel = root.find("channel")
    if channel is None:
        return []
    items = []
    for node in channel.findall("item"):
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        if not title or not link:
            continue
        items.append(
            FeedItem(
                feed=url,
                title=title,
                link=link,
                published=(node.findtext("pubDate") or "").strip(),
                summary=(node.findtext("description") or "").strip(),
            )
        )
    return items


def published_at(item):
    try:
        stamp = parsedate_to_datetime(item.published)
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp


def recent(items, window, now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = now - window
    kept = []
    for item in items:
        stamp = published_at(item)
        if stamp is not None and stamp >= cutoff:
            kept.append(item)
    return kept


def build_digest(feeds, db_path, window, now=None):
    conn = connect(db_path)
    try:
        collected = []
        for url in feeds:
            try:
                payload = fetch(url)
            except OSError as exc:
                print(f"skip {url}: {exc}", file=sys.stderr)
                continue
            collected.extend(parse_feed(url, payload))
        fresh = filter_new(conn, recent(collected, window, now=now))
        mark_seen(conn, fresh)
        return render_digest(fresh)
    finally:
        conn.close()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="rssdigest")
    parser.add_argument("feeds", help="file with one feed URL per line")
    parser.add_argument("--since", default="24h", help="lookback window, e.g. 24h or 7d")
    parser.add_argument("--db", default=str(DEFAULT_DB), help="sqlite file for seen items")
    parser.add_argument("--out", default="-", help="output path, - for stdout")
    args = parser.parse_args(argv)
    try:
        window = parse_since(args.since)
    except ValueError as exc:
        parser.error(str(exc))
    feeds = load_feeds(args.feeds)
    if not feeds:
        parser.error("no feeds listed")
    digest = build_digest(feeds, args.db, window)
    if args.out == "-":
        sys.stdout.write(digest)
    else:
        Path(args.out).write_text(digest, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

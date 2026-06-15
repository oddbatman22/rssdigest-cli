"""Markdown rendering for rssdigest."""
from __future__ import annotations

from collections import OrderedDict

SUMMARY_LIMIT = 160


def trim(text, limit=SUMMARY_LIMIT):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def render_digest(items):
    if not items:
        return "No new items.\n"
    groups = OrderedDict()
    for item in items:
        groups.setdefault(item.feed, []).append(item)
    lines = ["# RSS digest", ""]
    lines.append(f"{len(items)} new item(s) across {len(groups)} feed(s).")
    lines.append("")
    for feed, entries in groups.items():
        lines.append(f"## {feed}")
        lines.append("")
        for item in entries:
            lines.append(f"- [{item.title}]({item.link})")
            if item.summary:
                lines.append(f"  {trim(item.summary)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"

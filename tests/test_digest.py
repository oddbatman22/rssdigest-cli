import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from render import render_digest, trim
from store import FeedItem, connect, filter_new, mark_seen


def make_item(title, link="https://feeds.invalid/rss/a"):
    return FeedItem(
        feed="https://feeds.invalid/rss",
        title=title,
        link=link,
        published="Mon, 01 Jan 2024 00:00:00 GMT",
    )


class StoreTest(unittest.TestCase):
    def test_filter_new_skips_seen_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / "seen.db")
            try:
                first = make_item("First post")
                self.assertEqual(filter_new(conn, [first]), [first])
                mark_seen(conn, [first])
                self.assertEqual(filter_new(conn, [first]), [])
            finally:
                conn.close()

    def test_mark_seen_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / "seen.db")
            try:
                item = make_item("Repeat")
                mark_seen(conn, [item])
                mark_seen(conn, [item])
                count = conn.execute("SELECT COUNT(*) FROM seen").fetchone()[0]
                self.assertEqual(count, 1)
            finally:
                conn.close()


class RenderTest(unittest.TestCase):
    def test_empty_digest(self):
        self.assertEqual(render_digest([]), "No new items.\n")

    def test_groups_by_feed(self):
        text = render_digest([make_item("One"), make_item("Two")])
        self.assertIn("## https://feeds.invalid/rss", text)
        self.assertIn("[One](https://feeds.invalid/rss/a)", text)
        self.assertIn("2 new item(s)", text)

    def test_summary_is_trimmed(self):
        self.assertEqual(len(trim("x " * 200)), 160)


if __name__ == "__main__":
    unittest.main()

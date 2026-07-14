# rssdigest-cli

Collects RSS items from a list of feeds into a compact Markdown digest.
Seen links are stored in sqlite, so reruns only print what is new.

```
python -m rssdigest feeds.txt --since 24h
```

feeds.txt holds one URL per line; `#` starts a comment line.

Output goes to stdout. Use `--out digest.md` to write a file instead.
The window accepts `24h` or `7d`. Items with an unparsable pubDate are skipped.

Tests:

```
python -m unittest discover -s tests
```

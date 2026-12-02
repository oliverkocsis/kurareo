#!/usr/bin/env python3
"""Download one or more NOS.nl news articles for the daily content pipeline.

Fetches the NOS general-news RSS feed (which embeds the full article body as
HTML in <description>), picks articles not already used for a previous day,
strips the HTML to plain text, and writes one raw article + metadata sidecar
per article into the run's work directory. Exits non-zero and writes nothing
if no usable article is found, so later pipeline stages never fabricate a
source.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

FEED_URL = "https://feeds.nos.nl/nosnieuwsalgemeen"
USER_AGENT = "Mozilla/5.0 (compatible; daily-dutch-pipeline/1.0)"
MIN_WORDS = 80  # skip very short blurbs (e.g. live-blog stubs)


def fetch_feed(url: str = FEED_URL) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def html_to_text(raw_html: str) -> str:
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_html, flags=re.S | re.I)
    text = re.sub(r"<h[1-6][^>]*>", "\n\n", text, flags=re.I)
    text = re.sub(r"</p\s*>", "\n\n", text, flags=re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_items(feed_xml: str) -> list[dict]:
    root = ET.fromstring(feed_xml)
    items = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        description = item.findtext("description") or ""
        body = html_to_text(description)
        if not title or not link or len(body.split()) < MIN_WORDS:
            continue
        items.append({"title": title, "url": link, "published_at": pub_date, "text": body})
    return items


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True, type=Path, help="work/<date>/raw directory")
    parser.add_argument("--count", type=int, default=1, help="number of articles to fetch")
    parser.add_argument(
        "--exclude-url-file",
        type=Path,
        default=None,
        help="file with one previously used article URL per line, to skip on regeneration",
    )
    args = parser.parse_args()

    excluded: set[str] = set()
    if args.exclude_url_file and args.exclude_url_file.exists():
        excluded = {line.strip() for line in args.exclude_url_file.read_text().splitlines() if line.strip()}

    try:
        feed_xml = fetch_feed()
    except Exception as exc:  # network failure, bad feed, etc.
        print(f"download: failed to fetch NOS feed: {exc}", file=sys.stderr)
        return 1

    items = [it for it in parse_items(feed_xml) if it["url"] not in excluded]
    if not items:
        print("download: no usable articles found in the feed", file=sys.stderr)
        return 1

    picked = items[: args.count]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for idx, item in enumerate(picked, start=1):
        stem = f"article-{idx}"
        (args.out_dir / f"{stem}.txt").write_text(item["text"] + "\n", encoding="utf-8")
        meta = {"title": item["title"], "url": item["url"], "published_at": item["published_at"]}
        (args.out_dir / f"{stem}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"download: wrote {stem} ({item['title']!r})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

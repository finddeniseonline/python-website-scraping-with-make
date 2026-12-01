#!/usr/bin/env python3
"""
Link Crawler -> CSV
Crawls a website and dumps every link it finds into a CSV file.

Usage:
    python link_crawler.py https://example.com
    python link_crawler.py https://example.com -o links.csv --max-pages 200
    python link_crawler.py https://example.com --external        # also keep links to other domains

Setup (one time):
    pip install requests beautifulsoup4

Requires Python 3.8+. Be polite: keep --delay >= 0.5 and obey the site's
robots.txt / terms of service. Only crawl sites you're allowed to crawl.
"""

import argparse
import csv
import re
import sys
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Missing dependencies. Run:  pip install requests beautifulsoup4")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
}

# File extensions we never want in a link database
JUNK_EXTS = (
    ".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
    ".pdf", ".zip", ".rar", ".7z", ".mp3", ".mp4", ".mov", ".avi", ".woff",
    ".woff2", ".ttf", ".eot", ".xml", ".rss", ".json", ".doc", ".docx",
    ".xls", ".xlsx", ".ppt", ".pptx",
)

SKIP_PREFIXES = ("mailto:", "tel:", "javascript:", "data:", "#", "sms:", "ftp:")


def normalize(url, base):
    """Resolve relative URLs, strip fragments (#anchors), drop junk."""
    url = urljoin(base, url.strip())
    if url.lower().startswith(SKIP_PREFIXES):
        return None
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        return None
    path = p.path.lower()
    if any(path.endswith(ext) for ext in JUNK_EXTS):
        return None
    # strip fragment + trailing slash duplication
    clean = urlunparse((p.scheme, p.netloc, p.path, p.params, p.query, ""))
    return clean


def main():
    ap = argparse.ArgumentParser(description="Crawl a site and dump every link to CSV")
    ap.add_argument("start_url", help="URL to start crawling from")
    ap.add_argument("-o", "--output", default="links.csv", help="output CSV file (default: links.csv)")
    ap.add_argument("--max-pages", type=int, default=500, help="max pages to visit (default: 500)")
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between requests (default: 0.5)")
    ap.add_argument("--external", action="store_true", help="also record links to OTHER domains (still only crawls the start domain)")
    ap.add_argument("--include-assets", action="store_true", help="keep .js/.css/image links too")
    args = ap.parse_args()

    start = normalize(args.start_url, args.start_url)
    if not start:
        sys.exit("Invalid start URL.")
    domain = urlparse(start).netloc  # only crawl inside this domain

    to_visit = deque([start])
    seen_pages = {start}
    rows = []           # (source_page, link, internal?)
    seen_links = set()  # dedupe (source, link) pairs
    seen_targets = set()  # pages already queued/visited

    session = requests.Session()
    session.headers.update(HEADERS)

    pages_done = 0
    while to_visit and pages_done < args.max_pages:
        url = to_visit.popleft()
        try:
            resp = session.get(url, timeout=15)
        except requests.RequestException as e:
            print(f"  ! failed: {url}  ({e.__class__.__name__})")
            continue
        pages_done += 1
        ctype = resp.headers.get("Content-Type", "")
        if "html" not in ctype:
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup.find_all(["a", "link", "area"]):
            href = tag.get("href") or tag.get("hreflang") or ""
            if not href:
                continue
            link = normalize(href, url)
            if not link:
                continue
            target_domain = urlparse(link).netloc
            internal = (target_domain == domain)

            if (url, link) not in seen_links:
                seen_links.add((url, link))
                rows.append((url, link, "internal" if internal else "external"))

            # queue new internal pages for crawling
            if internal and link not in seen_targets:
                seen_targets.add(link)
                to_visit.append(link)

        if pages_done % 10 == 0:
            print(f"  ...{pages_done} pages crawled, {len(rows)} links so far")
        time.sleep(args.delay)

    # write CSV
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_page", "link", "type"])
        w.writerows(rows)

    internal_n = sum(1 for r in rows if r[2] == "internal")
    print(f"\nDone: {pages_done} pages crawled, {len(rows)} links found "
          f"({internal_n} internal, {len(rows) - internal_n} external)")
    print(f"Saved to: {args.output}")


if __name__ == "__main__":
    main()

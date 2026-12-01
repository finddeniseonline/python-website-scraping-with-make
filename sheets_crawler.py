#!/usr/bin/env python3
"""
Google Sheets Link Crawler
==========================
Like the Make.com setup in the video, but as a single Python script:
  1. Reads the websites to scrape from a Google Sheet (tab "Sheet1", column A, header "link")
  2. Crawls each site (follows internal links, filters junk like .js/.css/images)
  3. Writes every link found into the same spreadsheet, tab "data"
     columns: Scraping Starting Point | Link | Type

Usage:
    python sheets_crawler.py                          # use sheet ID from credentials below
    python sheets_crawler.py --sheet-id 1AbC...xyz
    python sheets_crawler.py --sheet-id 1AbC...xyz --max-pages 100 --delay 0.5
    python sheets_crawler.py --dry-run                # crawl + print to console, NO Sheets write
                                                     # (great for testing without credentials)

One-time setup (5 minutes):
  1. Go to https://console.cloud.google.com -> create a project (any name)
  2. Enable the "Google Sheets API" and "Google Drive API" (APIs & Services -> Library)
  3. APIs & Services -> Credentials -> Create Credentials -> Service account
     -> create it, then Keys tab -> Add key -> Create new key -> JSON -> download
  4. Open the JSON, copy the "client_email" (looks like ...@...iam.gserviceaccount.com)
  5. In your Google Sheet, click Share and paste that email as an Editor
  6. Put the JSON key file next to this script (default name: service_account.json)
  7. pip install gspread requests beautifulsoup4

Requires Python 3.8+.
"""

import argparse
import csv
import sys
import time
from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    sys.exit("Missing dependencies. Run:  pip install gspread requests beautifulsoup4")

# --------------------------------------------------------------------------- #
# CONFIG — edit these two lines or pass --sheet-id / --key-file on the CLI
# --------------------------------------------------------------------------- #
DEFAULT_SHEET_ID = ""          # the long ID in your sheet's URL between /d/ and /edit
DEFAULT_KEY_FILE = "service_account.json"   # your downloaded service-account JSON key
# --------------------------------------------------------------------------- #

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
}

JUNK_EXTS = (
    ".js", ".css", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
    ".pdf", ".zip", ".rar", ".7z", ".mp3", ".mp4", ".mov", ".avi", ".woff",
    ".woff2", ".ttf", ".eot", ".xml", ".rss", ".json", ".doc", ".docx",
    ".xls", ".xlsx", ".ppt", ".pptx",
)
SKIP_PREFIXES = ("mailto:", "tel:", "javascript:", "data:", "#", "sms:", "ftp:")


def normalize(url, base):
    """Resolve relative URLs, strip fragments (#anchors), drop junk links."""
    url = urljoin(base, url.strip())
    if url.lower().startswith(SKIP_PREFIXES):
        return None
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        return None
    if any(p.path.lower().endswith(ext) for ext in JUNK_EXTS):
        return None
    return urlunparse((p.scheme, p.netloc, p.path, p.params, p.query, ""))


def get_sheet_client(key_file):
    import gspread
    return gspread.service_account(filename=key_file)


def read_seed_urls(worksheet):
    """Read column A ('link') from the seed tab, skipping the header."""
    values = worksheet.col_values(1)          # column A
    return [v.strip() for v in values[1:] if v.strip()]


def write_results(worksheet, rows):
    """Append rows to the 'data' tab (clearing old results first)."""
    worksheet.clear()
    worksheet.update(
        range_name="A1",
        values=[["Scraping Starting Point", "Link", "Type"]] + rows,
    )


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Scraping Starting Point", "Link", "Type"])
        w.writerows(rows)


def crawl_site(start_url, max_pages, delay, include_external=True):
    """BFS-crawl one site. Returns list of (source, link, type) rows."""
    start = normalize(start_url, start_url)
    if not start:
        print(f"  ! skipping invalid URL: {start_url}")
        return []
    domain = urlparse(start).netloc

    to_visit = deque([start])
    seen_targets = {start}
    rows, seen_pairs = [], set()
    session = requests.Session()
    session.headers.update(HEADERS)

    pages = 0
    while to_visit and pages < max_pages:
        url = to_visit.popleft()
        try:
            resp = session.get(url, timeout=15)
        except requests.RequestException as e:
            print(f"  ! failed: {url} ({e.__class__.__name__})")
            continue
        pages += 1
        if "html" not in resp.headers.get("Content-Type", ""):
            continue

        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup.find_all(["a", "link", "area"]):
            href = tag.get("href") or ""
            if not href:
                continue
            link = normalize(href, url)
            if not link:
                continue
            internal = urlparse(link).netloc == domain
            pair = (url, link)
            if pair not in seen_pairs:
                seen_pairs.add(pair)
                rows.append((url, link, "internal" if internal else "external"))
            if internal and link not in seen_targets:
                seen_targets.add(link)
                to_visit.append(link)

        time.sleep(delay)
    print(f"  -> {start}: {pages} pages, {len(rows)} links")
    return rows


def main():
    ap = argparse.ArgumentParser(description="Crawl sites from Google Sheets, write links back to Sheets")
    ap.add_argument("--sheet-id", default=DEFAULT_SHEET_ID, help="Google Sheet ID (from its URL)")
    ap.add_argument("--key-file", default=DEFAULT_KEY_FILE, help="service account JSON key file")
    ap.add_argument("--seed-tab", default="Sheet1", help="tab holding seed URLs (default: Sheet1)")
    ap.add_argument("--data-tab", default="data", help="tab to write results into (default: data)")
    ap.add_argument("--max-pages", type=int, default=100, help="max pages per site (default: 100)")
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between requests (default: 0.5)")
    ap.add_argument("--csv-backup", default="", help="also save results to this CSV path")
    ap.add_argument("--dry-run", action="store_true",
                    help="crawl and print results to console; do NOT touch Google Sheets")
    args = ap.parse_args()

    if args.dry_run:
        seeds = args.sheet_id.split(",") if args.sheet_id else []
        if not seeds:
            sys.exit("dry-run needs at least one URL: python sheets_crawler.py --dry-run --sheet-id https://example.com")
        all_rows = []
        for s in seeds:
            all_rows.extend(crawl_site(s, args.max_pages, args.delay))
        for r in all_rows[:50]:
            print(f"{r[0]}  ->  {r[1]}  [{r[2]}]")
        if len(all_rows) > 50:
            print(f"... and {len(all_rows) - 50} more")
        if args.csv_backup:
            write_csv(args.csv_backup, all_rows)
            print(f"Saved CSV backup to {args.csv_backup}")
        print(f"\nDRY RUN OK: {len(all_rows)} links collected (nothing written to Sheets)")
        return

    if not args.sheet_id:
        sys.exit("No sheet ID. Pass --sheet-id <id> or set DEFAULT_SHEET_ID in the script.")

    print(f"Opening sheet {args.sheet_id} ...")
    client = get_sheet_client(args.key_file)
    sh = client.open_by_key(args.sheet_id)

    try:
        seed_ws = sh.worksheet(args.seed_tab)
    except Exception:
        sys.exit(f"Tab '{args.seed_tab}' not found. Create it with a 'link' header in column A.")
    try:
        data_ws = sh.worksheet(args.data_tab)
    except Exception:
        data_ws = sh.add_worksheet(title=args.data_tab, rows=1000, cols=3)

    seeds = read_seed_urls(seed_ws)
    if not seeds:
        sys.exit(f"No URLs found in column A of '{args.seed_tab}' (add some under the header).")
    print(f"Found {len(seeds)} site(s) to crawl: {', '.join(seeds[:5])}{' ...' if len(seeds) > 5 else ''}")

    all_rows = []
    for seed in seeds:
        all_rows.extend(crawl_site(seed, args.max_pages, args.delay))

    print(f"Writing {len(all_rows)} links to tab '{args.data_tab}' ...")
    write_results(data_ws, all_rows)

    if args.csv_backup:
        write_csv(args.csv_backup, all_rows)
        print(f"CSV backup saved to {args.csv_backup}")

    print(f"Done! {len(all_rows)} links written to your Google Sheet.")


if __name__ == "__main__":
    main()

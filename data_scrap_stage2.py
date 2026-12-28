"""Stage 2 individual news article scraper & location/crime extractor.

Reads `khulna_news_links.csv`, fetches each article (fast HTTP via `requests`,
optional `BrowserManager` fallback for 403 pages), extracts clean article text,
filters Khulna locations and crime types using `khulna_filters.py`, runs
baseline regex for ages / `Name (Age)` pairs, and tracks resume progress in
`stage2_status.json`.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import html
import json
import os
import random
import re
import sys
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from playwright_browser_manager.browser_manager import BrowserManager

from khulna_filters import (
    extract_ages_regex,
    extract_crime_types,
    extract_khulna_locations,
    extract_name_age_pairs_regex,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# --- Config ---
INPUT_CSV = "khulna_news_links.csv"
OUTPUT_CSV = "khulna_news_stage2.csv"
STATUS_FILE = "stage2_status.json"
PROFILE_NAME = "google_news_scraper"
DEBUG_PORT = 9223
REQUEST_TIMEOUT = 15

CSV_FIELDS = [
    "title",
    "link",
    "news_date",
    "source",
    "primary_location",
    "all_locations",
    "primary_crime_type",
    "all_crime_types",
    "ages_regex",
    "name_age_regex",
    "meta_desc",
    "article_text",
    "scrape_status",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "bn-BD,bn;q=0.9,en-US;q=0.8,en;q=0.7",
}


def _find_jsonld_article(obj) -> Tuple[str, str]:
    """Recursively look for `articleBody` and `datePublished` in JSON-LD objects."""
    if isinstance(obj, list):
        for item in obj:
            body, dt = _find_jsonld_article(item)
            if body or dt:
                return body, dt
    elif isinstance(obj, dict):
        body = obj.get("articleBody") or ""
        dt = obj.get("datePublished") or ""
        if isinstance(body, str) and body.strip():
            return html.unescape(body.strip()), str(dt).strip()
        if "@graph" in obj:
            return _find_jsonld_article(obj["@graph"])
    return "", ""


def extract_article_from_html(raw_html: str) -> Tuple[str, str]:
    """Extract `(article_text, published_date_hint)` from raw HTML using BeautifulSoup."""
    soup = BeautifulSoup(raw_html, "html.parser")

    # 1) Extract JSON-LD articleBody and datePublished before stripping script tags
    jsonld_body = ""
    jsonld_date = ""
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = (script.string or script.get_text() or "").strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            body, dt = _find_jsonld_article(data)
            if body and len(body) > len(jsonld_body):
                jsonld_body = BeautifulSoup(body, "html.parser").get_text("\n", strip=True)
            if dt and not jsonld_date:
                jsonld_date = dt
        except Exception:
            continue

    # 2) Extract meta published date if available
    meta_date = ""
    for prop in ("article:published_time", "og:published_time", "pubdate", "publishdate"):
        tag = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        if tag and tag.get("content"):
            meta_date = tag["content"].strip()
            break

    # 3) Remove boilerplate/navigation containers before collecting paragraphs
    for bad in soup(["script", "style", "noscript", "nav", "header", "footer", "aside"]):
        bad.decompose()

    container = (
        soup.find("article")
        or soup.select_one('[itemprop="articleBody"], .story-element-text, .news-details, .details')
        or soup.find("main")
        or soup.body
        or soup
    )

    paragraphs = []
    for p in container.find_all("p"):
        txt = re.sub(r"\s+", " ", p.get_text(" ", strip=True)).strip()
        if len(txt) >= 25:
            paragraphs.append(txt)
    para_text = "\n".join(paragraphs)

    article_text = para_text if len(para_text) >= len(jsonld_body) else jsonld_body
    article_text = re.sub(r"[ \t]+", " ", article_text).strip()
    return article_text, (jsonld_date or meta_date)


def is_bot_challenge_html(raw_html: str) -> bool:
    """Detect Cloudflare Turnstile / anti-bot interstitials."""
    low = raw_html[:8000].lower()
    return (
        "just a moment..." in low
        or "cf-turnstile" in low
        or "cf-browser-verification" in low
        or "verify you are human" in low
    )


def fetch_article_http(url: str) -> Tuple[Optional[str], str]:
    """Fetch HTML via requests. Returns `(html_or_none, status_tag)`."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        resp.encoding = resp.apparent_encoding or "utf-8"
        if resp.status_code == 200 and not is_bot_challenge_html(resp.text):
            return resp.text, "ok_http"
        return None, f"http_{resp.status_code}"
    except Exception as exc:
        return None, f"http_err:{type(exc).__name__}"


def fetch_article_browser(page, url: str) -> Tuple[Optional[str], str]:
    """Fetch HTML via BrowserManager page for 403 sites (skips CAPTCHA/Turnstile blocks)."""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=25000)
        time.sleep(2.0)
        content = page.content()
        if is_bot_challenge_html(content):
            return None, "blocked_challenge"
        return content, "ok_browser"
    except Exception as exc:
        return None, f"browser_err:{type(exc).__name__}"


def load_status(path: str) -> Dict:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"status": "new", "processed_links": []}


def save_status(path: str, state: Dict) -> None:
    state["updated_at"] = datetime.now().isoformat(timespec="seconds")
    state["total_processed"] = len(state["processed_links"])
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def append_csv(path: str, rows: List[Dict[str, str]]) -> None:
    if not rows:
        return
    for attempt in range(6):
        try:
            exists = os.path.exists(path) and os.path.getsize(path) > 0
            with open(path, "a", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
                if not exists:
                    writer.writeheader()
                writer.writerows(rows)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.6)


def process_row_http(row: Dict[str, str]) -> Tuple[Dict[str, str], Optional[str]]:
    """Fetch and parse one row via HTTP; return `(out_row, raw_html_if_needed)`."""
    url = row["link"]
    title = row.get("title", "")
    meta_desc = row.get("meta_desc", "")
    news_date = row.get("news_date", "")
    source = urlparse(url).netloc.lower()

    raw_html, status_tag = fetch_article_http(url)
    return _build_output_row(title, url, news_date, source, meta_desc, raw_html, status_tag), raw_html


def _build_output_row(
    title: str,
    url: str,
    news_date: str,
    source: str,
    meta_desc: str,
    raw_html: Optional[str],
    status_tag: str,
) -> Dict[str, str]:
    article_text = ""
    if raw_html:
        article_text, pub_hint = extract_article_from_html(raw_html)
        if not news_date and pub_hint:
            news_date = pub_hint[:10]

    analysis_text = f"{title}\n{article_text or meta_desc}"
    locations = extract_khulna_locations(analysis_text, title=title)
    crimes = extract_crime_types(analysis_text)
    ages = extract_ages_regex(analysis_text)
    name_ages = extract_name_age_pairs_regex(analysis_text)

    return {
        "title": title,
        "link": url,
        "news_date": news_date,
        "source": source,
        "primary_location": locations[0] if locations else "",
        "all_locations": "; ".join(locations),
        "primary_crime_type": crimes[0] if crimes else "",
        "all_crime_types": "; ".join(crimes),
        "ages_regex": "; ".join(ages),
        "name_age_regex": "; ".join(name_ages),
        "meta_desc": meta_desc,
        "article_text": article_text,
        "scrape_status": status_tag,
    }


def run_stage2(args: argparse.Namespace) -> int:
    if not os.path.exists(args.input_csv):
        print(f"Input CSV not found: {args.input_csv}")
        return 1

    with open(args.input_csv, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    state = load_status(args.status_file)
    processed = set(state.get("processed_links", []))
    pending = [r for r in rows if r["link"] not in processed]
    if args.limit:
        pending = pending[: args.limit]

    print(
        f"Total links: {len(rows)} | Already processed: {len(processed)} | "
        f"Remaining: {len(pending)} | Workers: {args.workers}"
    )
    if not pending:
        print("Nothing left to scrape!")
        return 0

    bm = None
    browser_page = None
    batch_size = max(1, args.workers * 2)
    done_count = 0

    try:
        for start in range(0, len(pending), batch_size):
            chunk = pending[start : start + batch_size]
            results: List[Tuple[Dict[str, str], Dict[str, str], Optional[str]]] = []

            with ThreadPoolExecutor(max_workers=args.workers) as pool:
                future_map = {pool.submit(process_row_http, r): r for r in chunk}
                for fut in as_completed(future_map):
                    src_row = future_map[fut]
                    out_row, raw_html = fut.result()
                    results.append((src_row, out_row, raw_html))

            final_rows: List[Dict[str, str]] = []
            for src_row, out_row, raw_html in results:
                if raw_html is None and args.browser_fallback:
                    if bm is None:
                        bm = BrowserManager(debug_port=args.debug_port)
                        os.makedirs(bm.get_profile_path(args.profile), exist_ok=True)
                        browser_page = bm.connect_to_browser(args.profile)
                    b_html, b_status = fetch_article_browser(browser_page, src_row["link"])
                    out_row = _build_output_row(
                        src_row.get("title", ""),
                        src_row["link"],
                        src_row.get("news_date", ""),
                        out_row["source"],
                        src_row.get("meta_desc", ""),
                        b_html,
                        b_status,
                    )

                final_rows.append(out_row)
                processed.add(src_row["link"])
                done_count += 1
                print(
                    f"[{done_count}/{len(pending)}] {out_row['scrape_status']:16s} | "
                    f"loc={out_row['primary_location'] or '-':18s} | "
                    f"crime={out_row['primary_crime_type'] or '-':18s} | {out_row['source']}"
                )

            append_csv(args.output_csv, final_rows)
            state["status"] = "in_progress"
            state["processed_links"] = sorted(processed)
            save_status(args.status_file, state)

        state["status"] = "completed"
        save_status(args.status_file, state)
        print(f"\nDone! Saved stage 2 output to {os.path.abspath(args.output_csv)}")
        return 0

    except KeyboardInterrupt:
        print("\n[!] Stopped by user. Progress saved in", args.status_file)
        state["status"] = "paused"
        save_status(args.status_file, state)
        return 130
    finally:
        if bm is not None:
            bm.close_browser()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 2 individual news scraper and Khulna location/crime filter.")
    parser.add_argument("--input-csv", default=INPUT_CSV, help="Stage 1 CSV path.")
    parser.add_argument("--output-csv", default=OUTPUT_CSV, help="Stage 2 output CSV path.")
    parser.add_argument("--status-file", default=STATUS_FILE, help="Stage 2 resume status JSON path.")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent HTTP workers (default: 8).")
    parser.add_argument("--browser-fallback", action="store_true", help="Use BrowserManager for 403 pages.")
    parser.add_argument("--profile", default=PROFILE_NAME, help="BrowserManager profile name.")
    parser.add_argument("--debug-port", type=int, default=DEBUG_PORT, help="Remote debugging port.")
    parser.add_argument("--limit", type=int, default=None, help="Optional limit for testing N articles.")
    return parser.parse_args()


if __name__ == "__main__":
    sys.exit(run_stage2(parse_args()))

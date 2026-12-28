import csv
import json
import os
import random
import sys
import time
import urllib.parse
from datetime import date, datetime, timedelta

from playwright_browser_manager.browser_manager import BrowserManager

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# --- Config ---
BASE_QUERY = '"খুলনা" (খুন OR হত্যা OR গ্রেপ্তার OR গুলি OR চাঁদাবাজি OR ছিনতাই)'
START_DATE = date(2024, 8, 5)
PROFILE_NAME = "google_news_scraper"
OUTPUT_CSV = "khulna_news_links.csv"
STATUS_FILE = "status.json"
SEARCH_MODE = "news"  # "news" (Google News tab) or "web" (All results)
DEBUG_PORT = 9222


def get_monthly_windows(start: date, end: date):
    """Yield (after_date, before_date) monthly pairs from start through end."""
    final_before = end + timedelta(days=1)
    windows = []
    cur = start
    step = 1
    while cur < final_before:
        m_idx = start.month - 1 + step
        y, m = start.year + m_idx // 12, m_idx % 12 + 1
        next_m = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)
        nxt = min(date(y, m, min(start.day, (next_m - timedelta(days=1)).day)), final_before)
        windows.append((cur, nxt))
        cur = nxt
        step += 1
    return windows


def build_search_url(after_d: date, before_d: date, start_offset: int = 0) -> str:
    params = {
        "q": f"{BASE_QUERY} after:{after_d.isoformat()} before:{before_d.isoformat()}",
        "hl": "bn",
        "gl": "bd",
    }
    if SEARCH_MODE == "news":
        params["tbm"] = "nws"
    if start_offset > 0:
        params["start"] = str(start_offset)
    return "https://www.google.com/search?" + urllib.parse.urlencode(params)


def is_google_host(host: str) -> bool:
    h = host.lower()
    return "google." in h or "gstatic." in h or "googleusercontent." in h


def is_captcha(page) -> bool:
    url = (page.url or "").lower()
    if "/sorry/" in url or "accounts.google.com" in url:
        return True
    try:
        return bool(page.evaluate("""() => {
            const t = (document.body?.innerText || '').toLowerCase();
            return t.includes('unusual traffic') || !!document.querySelector('#captcha-form');
        }"""))
    except Exception:
        return False


def wait_for_captcha(page) -> bool:
    """Pause and wait until the user solves CAPTCHA or login in the open browser."""
    print(f"\n[!] Verification / Login needed: {page.url}")
    print("    Complete it in the browser window; script will resume automatically...")
    try:
        while is_captcha(page):
            if page.is_closed():
                return False
            time.sleep(2)
        page.wait_for_load_state("domcontentloaded", timeout=60000)
        time.sleep(2)
        print("    [+] Resuming!")
        return True
    except KeyboardInterrupt:
        return False


def resolve_link(page, raw_href: str):
    """Resolve Google /goto?url=... or /url?q=... without visiting external news pages."""
    if not raw_href:
        return None, False
    href = ("https://www.google.com" + raw_href) if raw_href.startswith("/") else raw_href
    parsed = urllib.parse.urlparse(href)
    if parsed.scheme not in ("http", "https"):
        return None, False

    if parsed.path == "/url" and is_google_host(parsed.netloc):
        q = urllib.parse.parse_qs(parsed.query)
        target = (q.get("q") or q.get("url") or [None])[0]
        return (target, False) if target and not is_google_host(urllib.parse.urlparse(target).netloc) else (None, False)

    if not (is_google_host(parsed.netloc) and parsed.path == "/goto"):
        return (None, False) if is_google_host(parsed.netloc) else (href, False)

    # 1) Fast 302 Location header check (only talks to google.com/goto)
    try:
        resp = page.context.request.get(href, max_redirects=0, timeout=15000)
        loc = resp.headers.get("location", "")
        if loc:
            if "/sorry/" in loc.lower():
                tab = page.context.new_page()
                tab.goto(href, wait_until="domcontentloaded", timeout=20000)
                ok = wait_for_captcha(tab)
                final = tab.url
                tab.close()
                return (final, False) if ok and not is_google_host(urllib.parse.urlparse(final).netloc) else (None, not ok)
            if not is_google_host(urllib.parse.urlparse(loc).netloc):
                return loc, False
    except Exception:
        pass

    # 2) Fallback: run /goto JS redirect in a tab while aborting all external requests
    tab = page.context.new_page()
    captured = []
    try:
        def block_external(route):
            u = route.request.url
            h = urllib.parse.urlparse(u).netloc
            if h and not is_google_host(h):
                if route.request.is_navigation_request() or route.request.resource_type == "document":
                    captured.append(u)
                route.abort()
            else:
                route.continue_()

        tab.route("**/*", block_external)
        try:
            tab.goto(href, wait_until="domcontentloaded", timeout=15000)
        except Exception:
            pass

        deadline = time.time() + 8
        while time.time() < deadline:
            if captured:
                return captured[0], False
            cur_host = urllib.parse.urlparse(tab.url or "").netloc
            if cur_host and not is_google_host(cur_host):
                return tab.url, False
            if is_captcha(tab) and not wait_for_captcha(tab):
                return None, True
            time.sleep(0.3)
    finally:
        tab.close()
    return None, False


def format_news_date(date_ts: str, date_text: str) -> str:
    """Convert Google's `data-ts` Unix timestamp to YYYY-MM-DD, or fall back to SERP text."""
    if date_ts and str(date_ts).isdigit():
        return datetime.fromtimestamp(int(date_ts)).strftime("%Y-%m-%d")
    return date_text


def scrape_page_cards(page):
    """Extract SERP title, raw href, news_date, meta_desc, and next-page URL."""
    return page.evaluate(r"""() => {
        const items = [];
        const seen = new Set();

        document.querySelectorAll('a.aJWbwf, a.zReHs').forEach(a => {
            const rawHref = a.getAttribute('href') || '';
            const card = a.closest('div.MjjYud, div.g, div[data-hveid]') || a;
            const titleEl = a.querySelector('[role="heading"], h3') || card.querySelector('[role="heading"], h3');
            const descEl = card.querySelector('.UqSP2b, .VwiC3b, .GI74Re');
            const dateEl = card.querySelector('.OSrXXb span, .LfVVr span, .LEwnzc span, .YrbPuc span, span[data-ts]');
            const title = (titleEl ? titleEl.innerText : a.innerText || '').trim().replace(/\s+/g, ' ');
            const meta_desc = (descEl ? descEl.innerText : '').trim().replace(/\s+/g, ' ');
            const date_ts = dateEl ? (dateEl.getAttribute('data-ts') || '') : '';
            const date_text = (dateEl ? dateEl.innerText : (card.querySelector('.OSrXXb, .LfVVr')?.innerText || '')).trim().replace(/\s+/g, ' ');
            if (rawHref && title && !seen.has(rawHref)) {
                seen.add(rawHref);
                items.push({ rawHref, title, meta_desc, date_ts, date_text });
            }
        });

        const nextBtn = document.querySelector('#pnnext, a[aria-label="Next"], a[aria-label="পরবর্তী"]');
        return { items, nextHref: nextBtn ? nextBtn.href : null };
    }""")


def load_status():
    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"status": "new", "current_window": None, "completed_windows": [], "seen_urls": []}


def save_status(state):
    state["updated_at"] = datetime.now().isoformat(timespec="seconds")
    state["total_links_saved"] = len(state["seen_urls"])
    tmp = STATUS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATUS_FILE)


def append_csv(rows):
    if not rows:
        return
    exists = os.path.exists(OUTPUT_CSV) and os.path.getsize(OUTPUT_CSV) > 0
    with open(OUTPUT_CSV, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["title", "link", "news_date", "meta_desc"])
        if not exists:
            writer.writeheader()
        writer.writerows(rows)


def main():
    end_date = date.today()
    windows = get_monthly_windows(START_DATE, end_date)
    state = load_status()
    completed = set(state.get("completed_windows", []))
    seen_urls = set(state.get("seen_urls", []))
    resume = state.get("current_window")

    bm = BrowserManager(debug_port=DEBUG_PORT)
    if not bm.profile_exists(PROFILE_NAME):
        bm.setup_profile(
            PROFILE_NAME,
            url="https://accounts.google.com",
            wait_message="Log in to Gmail, then close the browser to save cookies and start.",
        )

    print(f"Windows: {START_DATE} -> {end_date} ({len(windows)} months) | Saved links: {len(seen_urls)}")

    try:
        with bm:
            page = bm.connect_to_browser(PROFILE_NAME, url="https://www.google.com")

            for w_start, w_end in windows:
                w_key = f"{SEARCH_MODE}:{w_start}:{w_end}"
                if w_key in completed:
                    continue

                if resume and resume.get("window") == w_key:
                    page_num = resume.get("page_num", 1)
                    start_offset = resume.get("start_offset", 0)
                    resume = None
                else:
                    page_num, start_offset = 1, 0

                print(f"\n[Window] {w_key} (page {page_num}, start={start_offset})")
                state["status"] = "in_progress"
                state["current_window"] = {"window": w_key, "page_num": page_num, "start_offset": start_offset}
                save_status(state)

                page.goto(build_search_url(w_start, w_end, start_offset), timeout=60000)
                page.wait_for_load_state("domcontentloaded", timeout=60000)
                time.sleep(random.uniform(3, 5))

                if is_captcha(page) and not wait_for_captcha(page):
                    state["status"] = "paused"
                    save_status(state)
                    return

                while True:
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(1)

                    data = scrape_page_cards(page)
                    batch = []
                    for item in data["items"]:
                        link, aborted = resolve_link(page, item["rawHref"])
                        if aborted:
                            append_csv(batch)
                            state["seen_urls"] = sorted(seen_urls)
                            state["status"] = "paused"
                            save_status(state)
                            return
                        if not link or link in seen_urls:
                            continue
                        seen_urls.add(link)
                        news_date = format_news_date(item.get("date_ts", ""), item.get("date_text", ""))
                        batch.append({
                            "title": item["title"],
                            "link": link,
                            "news_date": news_date,
                            "meta_desc": item["meta_desc"],
                        })
                        time.sleep(random.uniform(0.6, 1.2))

                    append_csv(batch)
                    state["seen_urls"] = sorted(seen_urls)
                    print(f"  Page {page_num}: {len(data['items'])} found, {len(batch)} saved (total: {len(seen_urls)})")

                    next_href = data["nextHref"]
                    if not next_href:
                        save_status(state)
                        break

                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(next_href).query)
                    start_offset = int(qs.get("start", [start_offset + 10])[0])
                    page_num += 1
                    state["current_window"] = {"window": w_key, "page_num": page_num, "start_offset": start_offset}
                    save_status(state)

                    page.goto(next_href, timeout=60000)
                    page.wait_for_load_state("domcontentloaded", timeout=60000)
                    time.sleep(random.uniform(3, 5))

                    if is_captcha(page) and not wait_for_captcha(page):
                        state["status"] = "paused"
                        save_status(state)
                        return

                completed.add(w_key)
                state["completed_windows"] = sorted(completed)
                state["current_window"] = None
                save_status(state)
                time.sleep(random.uniform(4, 7))

        state["status"] = "completed"
        state["current_window"] = None
        save_status(state)
        print(f"\nDone! Total unique links saved in {OUTPUT_CSV}: {len(seen_urls)}")

    except KeyboardInterrupt:
        print("\n[!] Stopped by user. Progress saved in status.json.")
        state["status"] = "paused"
        save_status(state)


if __name__ == "__main__":
    main()

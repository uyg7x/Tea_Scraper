"""AI agent: open each shop, read products, repair selectors, send the results.

    python agent.py                      # asks what to search, then checks every shop
    python agent.py "sports news"        # any search with the word news
    python agent.py "assam tea" --sites amazon flipkart
"""
import argparse
import asyncio
import csv
import getpass
import json
import sys
from datetime import datetime
from urllib.parse import quote_plus

import requests
from dotenv import load_dotenv, set_key

load_dotenv()  # must run before core.config reads the environment

from ai import llm
from ai.dashboard_agent import summarise
from ai.directory import DirectoryAgent
from ai.finder_agent import FinderAgent
from ai.reviewer import Reviewer, confirm_prices
from ai.selector_agent import SelectorAgent
from ai.verifier_agent import verify
from ai.worklog import news_work, shop_work
from core import runlog
from core.news import fetch_news, is_news
from core.paging import next_page
from core.robots import NotAllowed
from core.config import BASE_DIR, CURRENCY_TO_INR, DATA_DIR, AI_API_KEY, SITES_CONFIG
from core.validators import DataValidator
from dashboard.history import key as row_key
from utils.browser import fetch_page
from utils.notify import send_report
from utils.url_utils import is_challenge_html

TOP_PER_SITE = 5
PREFIX = {"shop": "agent", "business": "biz", "jobs": "job"}
FIELDS = ["site", "name", "price_text", "price_inr", "link", "image_url",
          "company", "phone", "email", "address", "salary", "posted", "check", "note", "new", "collected"]
TOP_NEWS = 15
AT_ONCE = 3  # shops loaded at the same time
MAX_SHOP_PAGES = 3  # result pages read in each shop
ENOUGH = 3  # fewer products than this and the finder searches the web


class Agent:
    def __init__(self, fetch, selector_agent=None, reviewer=None):
        self.fetch = fetch  # async (url, site_key) -> html or None
        self.selectors = selector_agent or SelectorAgent()
        self.reviewer = reviewer or Reviewer()
        self.validator = DataValidator()
        self.reading = None  # lock: one AI call and selector save at a time

    def _valid(self, products, query):
        return self.validator.filter_products([dict(p) for p in products], query)

    def read_page(self, site_key, html, query):
        """Saved selectors first; ask the AI for new ones only if they fail."""
        url = SITES_CONFIG[site_key]["url"]
        found = self._valid(self.selectors.use_learned(site_key, html, url), query)
        if found:
            return found, "saved selectors"
        found = self._valid(self.selectors.repair(site_key, html, url, query), query)
        return found, "new selectors from AI" if found else ""

    async def more_pages(self, site_key, html, url, query, products):
        """Follow "next" links with the selectors that worked on the first page."""
        visited = {url}
        known = {p.get("link") for p in products}
        for _ in range(MAX_SHOP_PAGES - 1):
            url = next_page(html, url)
            if not url or url in visited:
                break
            visited.add(url)
            try:
                html = await self.fetch(url, site_key)
                if not html:
                    break
                found = self._valid(self.selectors.use_learned(site_key, html, SITES_CONFIG[site_key]["url"]), query)
            except Exception as e:  # keep what the earlier pages gave
                print(f"Stopped at a next page: {type(e).__name__}")
                break
            fresh = [p for p in found if p.get("link") not in known]
            if not fresh:
                break
            known.update(p.get("link") for p in fresh)
            products = products + fresh
        return products

    async def run_site(self, site_key, query):
        url = SITES_CONFIG[site_key]["base_search_url"].replace("{query}", quote_plus(query))
        try:
            html = await self.fetch(url, site_key)
            if not html:
                return [], "no page returned (blocked or offline)"
            self.reading = self.reading or asyncio.Lock()
            async with self.reading:  # in a thread, so other pages keep loading
                products, how = await asyncio.to_thread(self.read_page, site_key, html, query)
        except NotAllowed:
            return [], "the site's robots.txt does not allow this search page"
        except Exception as e:
            return [], f"error: {type(e).__name__}: {e}"
        if not products:
            if is_challenge_html(html):
                return [], "site showed a bot check; skipped"
            return [], "page loaded but no products could be read"
        products = await self.more_pages(site_key, html, url, query, products)
        unique, review_note = await asyncio.to_thread(self.reviewer.review, products, query)
        if not unique:
            return [], "products found, but none matched your search"
        rate = CURRENCY_TO_INR.get(SITES_CONFIG[site_key].get("currency", "INR"), 1.0)
        for p in unique:
            p["site"] = SITES_CONFIG[site_key]["name"]
            p["price_inr"] = round(p["price_float"] * rate, 2)
        await confirm_prices(unique, self.fetch, site_key)
        return sorted(unique, key=lambda p: p["price_inr"]), f"{how}; {review_note}"


def build_report(query, results):
    lines = [f"PJY Org: {query} ({datetime.now():%d %b %Y %H:%M})"]
    for site_key, (products, status) in results.items():
        name = SITES_CONFIG.get(site_key, {}).get("name", "Web search")
        if not products:
            lines.append(f"\n{name}: FAILED - {status}")
            continue
        lines.append(f"\n{name}: {len(products)} found ({status})")
        for p in products[:TOP_PER_SITE]:
            price = p["price_text"]
            if SITES_CONFIG.get(site_key, p).get("currency", "INR") != "INR":
                price += f" (about Rs {p['price_inr']:,.0f})"
            lines.append(f"- {price}  {p['name'][:90]}")
            if p.get("link", "N/A") != "N/A":
                lines.append(f"  {p['link']}")
    return "\n".join(lines)


def save_csv(query, products, kind="shop"):
    safe = "".join(c if c.isalnum() else "_" for c in query)[:30]
    path = DATA_DIR / f"{PREFIX[kind]}_{safe}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for p in products:
            row = dict(p)
            # Stop spreadsheet apps running a scraped name as a formula.
            for field in FIELDS:
                if str(row.get(field, "")).startswith(("=", "+", "-", "@")):
                    row[field] = "'" + row[field]
            writer.writerow(row)
    return path


async def run(query, site_keys, agent):
    """Check different shops side by side; each shop is visited only once."""
    slots = asyncio.Semaphore(AT_ONCE)

    async def one(key):
        async with slots:
            print(f"Checking {SITES_CONFIG[key]['name']}...")
            result = await agent.run_site(key, query)
            print(f"Done {SITES_CONFIG[key]['name']}: {len(result[0])} found")
            return result

    return dict(zip(site_keys, await asyncio.gather(*(one(k) for k in site_keys))))


def find_missing(query, results, finder, fetch):
    """Ask the finder agent only when the shops came back with little or nothing."""
    if sum(len(found) for found, _ in results.values()) >= ENOUGH:
        return results
    print("Few results in the shops. Searching the web for the product's own site...")
    found, status = asyncio.run(finder.find(query, fetch))
    print(f"Done Web search: {len(found)} found")
    return {**results, "web": (found, status)}


def news_report(query, items):
    lines = [f"PJY Org: {query} ({datetime.now():%d %b %Y %H:%M}), {len(items)} headlines"]
    for item in items[:TOP_NEWS]:
        lines.append(f"- {item['name']} ({item['site']}, {item['price_text']})")
        lines.append(f"  {item['link']}")
    return "\n".join(lines)


def previous_rows(query, kind="shop"):
    """Rows saved by the last run of the same search."""
    safe = "".join(c if c.isalnum() else "_" for c in query)[:30]
    stamp = "[0-9]" * 8 + "_" + "[0-9]" * 6
    files = sorted(DATA_DIR.glob(f"{PREFIX[kind]}_{safe}_{stamp}.csv"))
    if not files:
        return []
    with open(files[-1], newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def mark_rows(rows, previous, now=None):
    """Date each row, and mark the ones the last run of this search did not have."""
    stamp = f"{now or datetime.now():%Y-%m-%d %H:%M}"
    seen = {row_key(p) for p in previous}
    for row in rows:
        row["collected"] = stamp
        row["new"] = "New" if previous and row_key(row) not in seen else ""
    return rows


def deliver(query, report, rows, key="", work=None, kind="shop"):
    run_lines = runlog.report(len(rows))
    report = "\n".join([report, "", *run_lines]) if run_lines else report
    print("\n" + report)
    if rows:
        previous = previous_rows(query, kind)  # read before the new file is written
        mark_rows(rows, previous)
        path = save_csv(query, rows, kind)
        work = dict(work or {})
        if rows[0].get("price_inr"):  # price summary is for products, not news
            summary = summarise(query, rows, previous, key)
            path.with_suffix(".summary.txt").write_text(summary, encoding="utf-8")
            work["dashboard"] = summary.splitlines()
            report = f"{summary}\n\n{report}"
            print(f"\n{summary}")
        elif kind == "shop":
            work["dashboard"] = ["Listed the headlines (no price summary for news)"]
        else:
            work["dashboard"] = [f"Listed {len(rows)} results"]
        if run_lines:
            work["scraper"] = [*work.get("scraper", []), *run_lines]
        if previous:
            work["dashboard"].append(f"{sum(r['new'] == 'New' for r in rows)} new since the last search")
        path.with_suffix(".work.json").write_text(json.dumps(work), encoding="utf-8")
        print(f"\nSaved: {path}")
    sent, failed = send_report(f"PJY Org: {query}", report)
    if sent:
        print(f"Sent by {', '.join(sent)}.")
    if failed:
        print(f"Could not send by {', '.join(failed)}.")
    if not sent and not failed:
        print("Nothing sent: add Telegram or email settings to .env (see .env.example).")
    sys.exit(0 if rows and not failed else 1)


def directory_report(query, rows, status):
    lines = [f"PJY Org: {query} ({datetime.now():%d %b %Y %H:%M}), {status}"]
    for row in rows:
        lines.append(f"- {row['name'][:90]} [{row['check']}]")
        details = (row.get(k) for k in ("company", "phone", "email", "address", "salary"))
        lines.extend(f"  {d}" for d in details if d)
        lines.append(f"  {row['link']}")
    return "\n".join(lines)


def run_directory(query, kind, key):
    """Schools and businesses, or jobs: find pages, read them, then check them."""
    print("Searching the web...")
    rows, status = asyncio.run(DirectoryAgent(key).find(query, kind, fetch_page))
    rows, checks = verify(rows, query, kind)
    work = {"finder": [status], "scraper": [f"Read details of {len(rows)} results"],
            "reviewer": ["Removed repeats and closed posts"], "verifier": checks}
    deliver(query, directory_report(query, rows, status), rows, key, work, kind)


def key_works(key):
    """False only when the provider rejects the key itself."""
    try:
        llm.generate("Reply with OK", key)
    except requests.HTTPError as e:
        rejected = (401, 403) if llm.is_groq(key) else (400, 401, 403)
        if e.response.status_code in rejected:
            return False
        print(f"The AI service returned {e.response.status_code}; continuing.")
    except requests.RequestException:
        print("Could not reach the AI service to check the key; continuing.")
    return True


def get_api_key():
    key = AI_API_KEY
    if key and key_works(key):
        return key
    if key:
        print("The saved API key was rejected.")
    for _ in range(3):
        key = getpass.getpass("Paste your Groq or Gemini API key (hidden): ").strip()
        if key and key_works(key):
            if input("Save it in .env for next time? [y/N]: ").strip().lower() == "y":
                path = BASE_DIR / ".env"
                path.touch(mode=0o600, exist_ok=True)
                set_key(str(path), "GROQ_API_KEY" if llm.is_groq(key) else "GEMINI_API_KEY", key)
            return key
        print("That key did not work.")
    sys.exit("No working API key. Stopping.")


def ask_query():
    while True:
        query = input("What do you want to search for? ").strip()
        if query:
            return query


def main():
    parser = argparse.ArgumentParser(description="PJY Org AI agent")
    parser.add_argument("query", nargs="?", help="product to search for (asked if left out)")
    parser.add_argument("--kind", choices=list(PREFIX), default="shop")
    parser.add_argument("--sites", nargs="+", choices=list(SITES_CONFIG))
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    interactive = sys.stdin.isatty()
    query = args.query or (ask_query() if interactive else sys.exit("Give a search term."))
    if args.kind == "shop" and is_news(query):
        try:
            items = fetch_news(query)
        except (requests.RequestException, SyntaxError) as e:  # SyntaxError: bad XML
            sys.exit(f"Could not get the news: {type(e).__name__}")
        deliver(query, news_report(query, items), items, AI_API_KEY, news_work(items))

    key = get_api_key() if interactive else AI_API_KEY
    if not key:
        sys.exit("Set GROQ_API_KEY or GEMINI_API_KEY in .env.")
    if args.kind != "shop":
        run_directory(query, args.kind, key)
    sites = args.sites or list(SITES_CONFIG)
    reviewer = Reviewer(api_key=key)
    agent = Agent(fetch_page, SelectorAgent(api_key=key), reviewer)
    results = asyncio.run(run(query, sites, agent))
    results = find_missing(query, results, FinderAgent(key, reviewer), fetch_page)
    products = [p for found, _ in results.values() for p in found]
    names = {"web": "Web search", **{k: v["name"] for k, v in SITES_CONFIG.items()}}
    products, checks = verify(products, query, "shop")
    work = {**shop_work(results, names), "verifier": checks}
    deliver(query, build_report(query, results), products, key, work)


if __name__ == "__main__":
    main()

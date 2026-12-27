"""AI agent: open each shop, read products, repair selectors, send the results.

    python agent.py                      # asks for everything
    python agent.py "assam tea" --sites amazon flipkart
"""
import argparse
import asyncio
import csv
import getpass
import sys
from datetime import datetime
from urllib.parse import quote_plus

import requests
from dotenv import load_dotenv, set_key

load_dotenv()  # must run before core.config reads the environment

from ai import llm
from ai.reviewer import Reviewer
from ai.selector_agent import SelectorAgent
from core.config import BASE_DIR, CURRENCY_TO_INR, DATA_DIR, AI_API_KEY, SITES_CONFIG
from core.validators import DataValidator
from utils.browser import fetch_page
from utils.notify import send_report
from utils.url_utils import is_challenge_html

TOP_PER_SITE = 5


class Agent:
    def __init__(self, fetch, selector_agent=None, reviewer=None):
        self.fetch = fetch  # async (url, site_key) -> html or None
        self.selectors = selector_agent or SelectorAgent()
        self.reviewer = reviewer or Reviewer()
        self.validator = DataValidator()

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

    async def run_site(self, site_key, query):
        url = SITES_CONFIG[site_key]["base_search_url"].replace("{query}", quote_plus(query))
        try:
            html = await self.fetch(url, site_key)
            if not html:
                return [], "no page returned (blocked or offline)"
            products, how = self.read_page(site_key, html, query)
        except Exception as e:
            return [], f"error: {type(e).__name__}: {e}"
        if not products:
            if is_challenge_html(html):
                return [], "site showed a bot check; skipped"
            return [], "page loaded but no products could be read"
        unique, review_note = self.reviewer.review(products, query)
        if not unique:
            return [], "products found, but none matched your search"
        rate = CURRENCY_TO_INR.get(SITES_CONFIG[site_key].get("currency", "INR"), 1.0)
        for p in unique:
            p["site"] = SITES_CONFIG[site_key]["name"]
            p["price_inr"] = round(p["price_float"] * rate, 2)
        return sorted(unique, key=lambda p: p["price_inr"]), f"{how}; {review_note}"


def build_report(query, results):
    lines = [f"Tea Scraper: {query} ({datetime.now():%d %b %Y %H:%M})"]
    for site_key, (products, status) in results.items():
        name = SITES_CONFIG[site_key]["name"]
        if not products:
            lines.append(f"\n{name}: FAILED - {status}")
            continue
        lines.append(f"\n{name}: {len(products)} found ({status})")
        for p in products[:TOP_PER_SITE]:
            price = p["price_text"]
            if SITES_CONFIG[site_key]["currency"] != "INR":
                price += f" (about Rs {p['price_inr']:,.0f})"
            lines.append(f"- {price}  {p['name'][:90]}")
            if p.get("link", "N/A") != "N/A":
                lines.append(f"  {p['link']}")
    return "\n".join(lines)


def save_csv(query, products):
    safe = "".join(c if c.isalnum() else "_" for c in query)[:30]
    path = DATA_DIR / f"agent_{safe}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["site", "name", "price_text", "price_inr", "link"], extrasaction="ignore")
        writer.writeheader()
        for p in products:
            row = dict(p)
            # Stop spreadsheet apps running a scraped name as a formula.
            for field in ("name", "price_text"):
                if str(row.get(field, "")).startswith(("=", "+", "-", "@")):
                    row[field] = "'" + row[field]
            writer.writerow(row)
    return path


async def run(query, site_keys, agent):
    results = {}
    for key in site_keys:
        print(f"Checking {SITES_CONFIG[key]['name']}...")
        results[key] = await agent.run_site(key, query)
        await asyncio.sleep(3)  # go easy on the shops
    return results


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


def ask_sites():
    keys = list(SITES_CONFIG)
    for n, key in enumerate(keys, 1):
        print(f"  {n}. {SITES_CONFIG[key]['name']}")
    answer = input("Which shops? Numbers like 1,3 (Enter = all): ")
    picked = [keys[int(t) - 1] for t in answer.replace(" ", "").split(",")
              if t.isdigit() and 1 <= int(t) <= len(keys)]
    if answer.strip().lower() not in ("", "all") and not picked:
        print("No matching number, so searching all shops.")
    return list(dict.fromkeys(picked)) or keys


def main():
    parser = argparse.ArgumentParser(description="Tea Scraper AI agent")
    parser.add_argument("query", nargs="?", help="product to search for (asked if left out)")
    parser.add_argument("--sites", nargs="+", choices=list(SITES_CONFIG))
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    interactive = sys.stdin.isatty()
    if interactive:
        key = get_api_key()
    else:  # scheduled run: nobody to ask
        key = AI_API_KEY
        if not key or not args.query:
            sys.exit("Give a search term and set GROQ_API_KEY or GEMINI_API_KEY in .env.")
    query = args.query or ask_query()
    sites = args.sites or (ask_sites() if interactive else list(SITES_CONFIG))
    agent = Agent(fetch_page, SelectorAgent(api_key=key), Reviewer(api_key=key))

    results = asyncio.run(run(query, sites, agent))
    report = build_report(query, results)
    print("\n" + report)
    products = [p for found, _ in results.values() for p in found]
    if products:
        print(f"\nSaved: {save_csv(query, products)}")
    sent, failed = send_report(f"Tea Scraper: {query}", report)
    if sent:
        print(f"Sent by {', '.join(sent)}.")
    if failed:
        print(f"Could not send by {', '.join(failed)}.")
    if not sent and not failed:
        print("Nothing sent: add Telegram or email settings to .env (see .env.example).")
    sys.exit(0 if products and not failed else 1)


if __name__ == "__main__":
    main()

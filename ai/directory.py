"""Schools, businesses and jobs: read what an organisation publishes about itself.

Only public pages are opened. The AI search suggests links; every detail is read
from the page. LinkedIn is not scraped, because its terms forbid it.
"""
import json
import logging
import re
from datetime import date, datetime
from urllib.parse import unquote, urljoin, urlparse

from bs4 import BeautifulSoup

from ai import job_boards, llm
from ai.finder_agent import _first, _walk, safe_link
from ai.skills import load_skill
from core.paging import next_page

logger = logging.getLogger(__name__)

MAX_PAGES = 10
DETAIL_PAGES = 3  # contact and about pages read on one website
JOB_PAGES = 5  # single job pages opened from one careers list
JOB_WORDS = ("job", "career", "opening", "vacanc", "position")
GENERIC_NAMES = ("home", "home page", "homepage", "welcome", "contact", "contact us", "about", "about us")
INDIAN = ("", "in", "ind", "india")
NEVER = ("linkedin.com", "google.com", "google.co.in", "youtube.com", "facebook.com", "instagram.com",
         "reddit.com", "twitter.com", "x.com", "wikipedia.org",
         "naukri.com", "unstop.com", "indeed.com", "indeed.co.in")
ORG_TYPES = ("Organization", "LocalBusiness", "School", "College", "University", "Store", "Restaurant",
             "Hospital", "Corporation", "Preschool", "HighSchool", "ElementarySchool", "MiddleSchool")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE = re.compile(r"(?<![\w.])(?:\+91[\s-]?)?(?:[6-9]\d{4}[\s-]?\d{5}|0\d{2,4}[\s-]\d{6,8})(?![\w.])")

PROMPTS = {
    "business": 'Search the web for: "{query}". Reply with up to {count} full https links to the official '
                "website of each matching school or business, one per line, and nothing else.",
    "jobs": 'Search the web for open job posts: "{query}". Reply with up to {count} full https links, one per '
            "line, each to the page of one single job (company career pages first), and nothing else.",
}


def pick_links(text: str) -> list[str]:
    picked, hosts = [], []
    for url in re.findall(r"https://[^\s\"'<>\\\]\[()【】]+", text):
        url = url.rstrip(".,;:*`")
        host = (urlparse(url).hostname or "").removeprefix("www.")
        blocked = any(host == n or host.endswith("." + n) for n in NEVER)
        if not safe_link(url) or url in picked or blocked or hosts.count(host) >= 3:
            continue
        picked.append(url)
        hosts.append(host)
    return picked[:MAX_PAGES]


def _nodes(soup):
    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "", strict=False)
        except json.JSONDecodeError:
            continue
        yield from _walk(data)


def _kinds(node) -> list:
    kinds = node.get("@type")
    return [str(k) for k in (kinds if isinstance(kinds, list) else [kinds])]


def _text(value) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(BeautifulSoup(value, "html.parser").get_text(" ").split())


def _address(value) -> str:
    value = _first(value)
    if isinstance(value, dict):
        value = value.get("address", value)
    if isinstance(value, dict):
        keys = ("streetAddress", "addressLocality", "addressRegion", "postalCode")
        return ", ".join(t for k in keys if (t := _text(str(value.get(k) or ""))))
    return _text(value)


def _unique(values: list[str], limit: int = 2) -> str:
    return "; ".join(list(dict.fromkeys(v.strip() for v in values if v.strip()))[:limit])


def read_organisation(html: str, url: str) -> dict:
    """Name, phone, email and address as this page shows them. Missing stays empty."""
    soup = BeautifulSoup(html, "html.parser")
    name, address, phones, emails = "", "", [], []
    for node in _nodes(soup):
        if not any(k in ORG_TYPES or k.endswith("Business") for k in _kinds(node)):
            continue
        name = name or _text(node.get("name"))
        address = address or _address(node.get("address"))
        phones.append(_text(str(_first(node.get("telephone")) or "")))
        emails.append(_text(str(_first(node.get("email")) or "")).removeprefix("mailto:"))
    for a in soup.find_all("a", href=True):
        href = unquote(a["href"].strip())
        if href.lower().startswith("tel:"):
            phones.append(href[4:])
        elif href.lower().startswith("mailto:"):
            emails.append(href[7:].split("?")[0])
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(" ")
    emails += EMAIL.findall(text)
    phones += PHONE.findall(text)
    if not address and (tag := soup.find("address")):
        address = _text(tag.get_text(" "))
    if name.lower() in GENERIC_NAMES or not name:
        meta = soup.find("meta", attrs={"property": "og:site_name"})
        title = soup.title.get_text() if soup.title else ""
        choices = [meta.get("content") if meta else "", *re.split(r"\s[|\-–]\s", title)]
        name = next((t for c in choices if (t := _text(c)) and t.lower() not in GENERIC_NAMES), "")
    emails = [e for e in emails if EMAIL.fullmatch(e) and not e.lower().endswith((".png", ".jpg", ".webp"))]
    digits, numbers = set(), []
    for phone in phones:
        key = re.sub(r"\D", "", phone)[-10:]
        if len(key) >= 8 and key not in digits:
            digits.add(key)
            numbers.append(phone)
    return {"name": name[:200], "phone": _unique(numbers), "email": _unique([e.lower() for e in emails]),
            "address": address[:250], "link": url,
            "site": (urlparse(url).hostname or "").removeprefix("www.")}


def linked_pages(html: str, url: str, words: tuple, limit: int) -> list[str]:
    """Pages of the same website whose link text or address has one of the words."""
    host = urlparse(url).hostname
    found = []
    for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
        target = urljoin(url, a["href"]).split("#")[0]
        label = f"{a.get_text()} {urlparse(target).path}".lower()
        if (any(w in label for w in words) and urlparse(target).hostname == host and safe_link(target)
                and target.rstrip("/") != url.rstrip("/") and target not in found):
            found.append(target)
    return found[:limit]


def _country(node) -> str:
    place = _first(node.get("jobLocation"))
    address = place.get("address") if isinstance(place, dict) else None
    country = _first(address.get("addressCountry")) if isinstance(address, dict) else ""
    if isinstance(country, dict):
        country = country.get("name")
    return str(country or "").strip()


def read_job(html: str, url: str, today: date | None = None) -> dict | None:
    """The job a page describes about itself (schema.org JobPosting). Closed ones are dropped."""
    today = today or datetime.now().astimezone().date()
    for node in _nodes(BeautifulSoup(html, "html.parser")):
        if "JobPosting" not in _kinds(node) or not _text(node.get("title")):
            continue
        closes = str(node.get("validThrough") or "")[:10]
        if re.fullmatch(r"\d{4}-\d\d-\d\d", closes) and closes < today.isoformat():
            return None
        org = _first(node.get("hiringOrganization"))
        salary = ""
        pay = _first(node.get("baseSalary"))
        if isinstance(pay, dict):
            value = pay.get("value") if isinstance(pay.get("value"), dict) else pay
            low, high = value.get("minValue") or value.get("value"), value.get("maxValue")
            if low:
                amount = f"{low}-{high}" if high and high != low else f"{low}"
                salary = " ".join(str(x) for x in (pay.get("currency"), amount, value.get("unitText")) if x)
        return {"name": _text(node.get("title"))[:200],
                "company": _text(org.get("name") if isinstance(org, dict) else org),
                "address": _address(node.get("jobLocation"))[:250],
                "salary": salary, "posted": str(node.get("datePosted") or "")[:10], "country": _country(node),
                "link": url, "site": (urlparse(url).hostname or "").removeprefix("www.")}
    return None


class DirectoryAgent:
    def __init__(self, api_key: str, search=None, feeds=None):
        self.feeds = feeds or job_boards.search
        self.search = search or (lambda prompt: llm.web_search(prompt, api_key))

    async def _open(self, url, fetch) -> str:
        try:
            return await fetch(url, "web") or ""
        except Exception as e:
            logger.warning(f"Could not read {urlparse(url).netloc}: {type(e).__name__}")
            return ""

    async def find(self, query: str, kind: str, fetch) -> tuple[list[dict], str]:
        prompt = load_skill("finder") + "\n\n" + PROMPTS[kind].format(query=query, count=MAX_PAGES)
        rows, seen, note, links = [], set(), "", []
        if kind == "jobs":
            print("Reading company job feeds...")
            rows = self.feeds(query)
            seen = {(r["name"].lower(), r["company"].lower(), r["address"].lower()) for r in rows}
            note = f"{len(rows)} from company job feeds; "
        try:
            links = pick_links(self.search(prompt))
        except Exception as e:
            logger.warning(f"Web search failed: {e}")
            note += f"web search failed ({type(e).__name__}); "
        for url in links:
            print(f"Reading {urlparse(url).netloc}...")
            html = await self._open(url, fetch)
            if not html:
                continue
            found = await (self._jobs if kind == "jobs" else self._organisation)(html, url, fetch)
            for key, row in found:
                if key not in seen:
                    seen.add(key)
                    rows.append(row)
        return rows, f"{note}opened {len(links)} websites, {len(rows)} results"

    async def _organisation(self, html, url, fetch) -> list:
        row = read_organisation(html, url)
        for page in linked_pages(html, url, ("contact", "about"), DETAIL_PAGES):
            if row["name"] and row["phone"] and row["email"] and row["address"]:
                break
            extra = read_organisation(await self._open(page, fetch), page)
            for field in ("name", "phone", "email", "address"):
                row[field] = row[field] or extra[field]
        row["name"] = row["name"] or row["site"]
        return [(row["site"], row)]

    async def _jobs(self, html, url, fetch) -> list:
        """One job page, or a careers list: then open the jobs it links to."""
        pages = [(url, html)]
        if "JobPosting" not in html:
            links = linked_pages(html, url, JOB_WORDS, JOB_PAGES)
            following = next_page(html, url)
            if following and len(links) < JOB_PAGES:
                more = linked_pages(await self._open(following, fetch), following, JOB_WORDS, JOB_PAGES)
                links = list(dict.fromkeys(links + more))[:JOB_PAGES]
            pages = [(link, await self._open(link, fetch)) for link in links]
        found = []
        for link, page in pages:
            row = read_job(page, link)
            if row and row.pop("country").lower() in INDIAN:  # jobs stated to be abroad are left out
                found.append(((row["name"].lower(), row["company"].lower(), row["address"].lower()), row))
        return found

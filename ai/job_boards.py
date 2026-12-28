"""Jobs from employers' own public job feeds (Greenhouse and Lever).

These feeds exist so job posts can be read by programs. No key, no login.
Job platforms such as Naukri or Unstop are not read: scraping them is not allowed.
"""
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

# Add a company here: the last part of its job-boards.greenhouse.io or jobs.lever.co address.
BOARDS = {"greenhouse": {"phonepe": "PhonePe", "postman": "Postman"},
          "lever": {"meesho": "Meesho", "mindtickle": "Mindtickle"}}
URLS = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs",
        "lever": "https://api.lever.co/v0/postings/{}?mode=json"}
MAX_ROWS = 30
INDIA = ("india", "bengaluru", "bangalore", "mumbai", "pune", "delhi", "gurgaon", "gurugram", "noida",
         "hyderabad", "chennai", "kolkata", "ahmedabad", "jaipur", "indore", "kochi", "chandigarh")
FILLER = {"job", "jobs", "for", "in", "the", "a", "of", "and", "vacancy", "vacancies", "opening",
          "openings", "india", "new", "hiring"}
SAME = {"fresher": ("fresher", "intern", "trainee", "graduate", "entry"),
        "freshers": ("fresher", "intern", "trainee", "graduate", "entry")}
PLACES = {"bangalore": "bengaluru", "gurgaon": "gurugram"}


def _get(url: str):
    request = Request(url, headers={"User-Agent": "PJY-Org-job-reader", "Accept": "application/json"})
    with urlopen(request, timeout=20) as response:  # the address is one of the two fixed hosts above
        return json.load(response)


def parse(source: str, company: str, data) -> list[dict]:
    rows = []
    for job in (data.get("jobs", []) if source == "greenhouse" else data):
        if source == "greenhouse":
            title, place = job.get("title"), (job.get("location") or {}).get("name")
            link, posted = job.get("absolute_url"), str(job.get("first_published") or job.get("updated_at") or "")[:10]
        else:
            title, place = job.get("text"), (job.get("categories") or {}).get("location")
            link, made = job.get("hostedUrl"), job.get("createdAt")
            posted = datetime.fromtimestamp(made / 1000, timezone.utc).date().isoformat() if made else ""
        if title and str(link or "").startswith("https://"):
            rows.append({"name": str(title)[:200], "company": company, "address": str(place or "")[:250],
                         "salary": "", "posted": posted, "link": link,
                         "site": "greenhouse.io" if source == "greenhouse" else "lever.co"})
    return rows


def matches(row: dict, query: str) -> bool:
    """India only, and every meaningful word of the search must appear."""
    place = row["address"].lower()
    if not any(city in place for city in INDIA):
        return False
    text = f"{row['name']} {row['company']} {place}".lower()
    for old, new in PLACES.items():
        text = text.replace(old, new)
    for word in re.findall(r"\w+", query.lower()):
        if word in FILLER:
            continue
        options = SAME.get(word, (PLACES.get(word, word.rstrip("s")),))
        if not any(re.search(rf"\b{re.escape(option)}", text) for option in options):
            return False
    return True


def search(query: str, get=_get) -> list[dict]:
    """Newest first. A feed that fails is skipped, not fatal."""
    def one(item):
        source, slug, company = item
        try:
            return parse(source, company, get(URLS[source].format(slug)))
        except (URLError, OSError, ValueError, AttributeError, TypeError) as e:
            logger.warning(f"Job feed of {company} not read: {type(e).__name__}")
            return []

    items = [(source, slug, name) for source, boards in BOARDS.items() for slug, name in boards.items()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = [row for found in pool.map(one, items) for row in found if matches(row, query)]
    return sorted(rows, key=lambda r: r["posted"], reverse=True)[:MAX_ROWS]

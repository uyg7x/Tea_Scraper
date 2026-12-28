"""Sixth agent: checks each result against plain rules and says what to double-check.

"Checked" means only that these rules passed. It is not proof that a detail is true.
"""
import re
from datetime import date, datetime
from statistics import median
from urllib.parse import urlparse

from ai.job_boards import INDIA

FREE_MAIL = ("gmail.com", "yahoo.com", "yahoo.co.in", "hotmail.com", "outlook.com", "rediffmail.com")
FILLER = {"in", "near", "the", "of", "for", "and", "a", "job", "jobs", "school", "schools", "list",
          "best", "top", "shop", "shops", "company", "companies", "contact", "vacancy"}


STATES = ("west bengal", "karnataka", "maharashtra", "tamil nadu", "telangana", "gujarat", "rajasthan",
          "uttar pradesh", "kerala", "haryana", "punjab", "bihar", "odisha", "assam", "madhya pradesh",
          "andhra pradesh", "jharkhand")
HIRING_SITES = ("greenhouse.io", "lever.co", "myworkdayjobs.com", "smartrecruiters.com", "ashbyhq.com",
                "zohorecruit.com", "zohorecruit.in", "freshteam.com", "keka.com", "darwinbox.in")
COMMON = {"school", "public", "international", "company", "private", "limited", "services",
          "technologies", "solutions", "india", "group"}


def own_link(company: str, link: str) -> bool:
    """Is the job on the company's own website or a known hiring system?"""
    host = (urlparse(link).hostname or "").removeprefix("www.")
    if any(host == s or host.endswith("." + s) for s in HIRING_SITES):
        return True
    name = re.findall(r"[a-z0-9]+", company.lower())
    compact = re.sub(r"[^a-z0-9]", "", host.rpartition(".")[0])
    initials = "".join(w[0] for w in name)
    return (any(w in compact for w in name if len(w) > 2 and w not in COMMON)
            or (len(initials) > 2 and initials in compact))


def _business(row, words) -> list[str]:
    problems = []
    if not row.get("phone") and not row.get("email"):
        problems.append("no phone or email on its site")
    host = (urlparse(row.get("link", "")).hostname or "").removeprefix("www.")
    for email in filter(None, row.get("email", "").split("; ")):
        domain = email.rpartition("@")[2]
        if domain in FREE_MAIL:
            problems.append("free email address")
        elif not (host.endswith(domain) or domain.endswith(host)):
            problems.append("email is on another website's domain")
    if not row.get("address"):
        problems.append("no address found")
    return problems


def _job(row, words, today) -> list[str]:
    problems = []
    if not row.get("company"):
        problems.append("company not named")
    elif not own_link(row["company"], row.get("link", "")):
        problems.append("link is not on the company's own website")
    place = str(row.get("address") or "").lower()
    if place and not any(name in place for name in (*INDIA, *STATES)):
        problems.append("check that it is in India")
    try:
        if (today - date.fromisoformat(row.get("posted", ""))).days > 60:
            problems.append("posted more than 60 days ago")
    except ValueError:
        problems.append("no posting date")
    text = f"{row.get('name')} {row.get('address')}".lower()
    if words and not any(w in text for w in words):
        problems.append("may not match your search")
    return problems


def verify(rows: list[dict], query: str, kind: str, today: date | None = None) -> tuple[list[dict], list[str]]:
    today = today or datetime.now().astimezone().date()
    words = [w for w in re.findall(r"\w+", query.lower()) if w not in FILLER]
    prices = [r["price_inr"] for r in rows if r.get("price_inr")]
    typical = median(prices) if len(prices) >= 4 else 0
    for row in rows:
        if kind == "business":
            problems = _business(row, words)
        elif kind == "jobs":
            problems = _job(row, words, today)
        else:
            problems = [] if str(row.get("link", "")).startswith("https://") else ["no product link"]
            if typical and row.get("price_inr", typical) < typical * 0.4:
                problems.append("price far below the others")
            if str(row.get("page_note", "")).startswith("Product page shows"):
                problems.append(row["page_note"])
        row["check"] = "Check by hand" if problems else "Checked"
        info = [row["page_note"]] if row.get("page_note") else []
        row["note"] = "; ".join(dict.fromkeys(problems + info))
    good = [r for r in rows if r["check"] == "Checked"]
    notes = [f"{len(good)} of {len(rows)} passed the checks"]
    if good and kind == "shop":
        best = min(good, key=lambda r: r["price_inr"])
        notes.append(f"Suggested: {best['name'][:70]} at {best['site']} ({best['price_text']})")
    elif good:
        notes.append("Suggested first: " + ", ".join(r["name"][:40] for r in good[:3]))
    return rows, notes

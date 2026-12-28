"""Find the link to the next page of a result list."""
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

NEXT = {"next", "next page", "next ›", "next »", "next →", "›", "»"}


def next_page(html: str, url: str) -> str:
    """The same website's next page, or "" when there is none."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all(["link", "a"], href=True):
        label = (tag.get("aria-label") or tag.get_text(" ")).strip().lower()
        if "next" not in (tag.get("rel") or []) and " ".join(label.split()) not in NEXT:
            continue
        target = urljoin(url, tag["href"]).split("#")[0]
        here, there = urlparse(url), urlparse(target)
        if there.scheme == "https" and there.netloc == here.netloc and target != url:
            return target
    return ""

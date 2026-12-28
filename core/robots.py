"""Ask a website's robots.txt whether a tool may open a page."""
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

_cache: dict[str, RobotFileParser] = {}


class NotAllowed(Exception):
    """The website asks tools not to open this page."""


def allowed(url: str, get=None) -> bool:
    parts = urlparse(url)
    root = f"{parts.scheme}://{parts.netloc}"
    if root not in _cache:
        rules = RobotFileParser()
        try:
            resp = (get or requests.get)(f"{root}/robots.txt", timeout=10, headers={"User-Agent": "PJYOrg"})
            lines = resp.text.splitlines() if resp.status_code == 200 else []
        except requests.RequestException:
            lines = []  # no readable rules
        rules.parse(lines)
        _cache[root] = rules
    return _cache[root].can_fetch("PJYOrg", url)

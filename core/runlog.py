"""What happened to each page in this run."""
from urllib.parse import urlparse

pages: list[tuple[str, str]] = []  # (url, "read" | "failed" | "not allowed")


def note(url: str, outcome: str) -> None:
    pages.append((url, outcome))


def report(records: int) -> list[str]:
    """Short run report. Empty when no page was opened (news uses feeds)."""
    if not pages:
        return []
    count = {o: sum(1 for _, x in pages if x == o) for o in ("read", "failed", "not allowed")}
    lines = [(f"Run report: {count['read']} pages read, {count['failed']} failed, "
              f"{count['not allowed']} skipped by robots.txt, {records} records")]
    bad = [(u, o) for u, o in pages if o != "read"]
    lines.extend(f"  {o}: {urlparse(u).netloc}{urlparse(u).path[:60]}" for u, o in bad[:10])
    return lines

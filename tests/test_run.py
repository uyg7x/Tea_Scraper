import asyncio
from datetime import datetime

from agent import mark_rows
from ai.reviewer import confirm_prices
from core import robots, runlog
from core.paging import next_page


class Reply:
    def __init__(self, status, text=""):
        self.status_code, self.text = status, text


def test_robots_rules_are_followed():
    robots._cache.clear()

    def get(url, **_):
        return Reply(200, "User-agent: *\nDisallow: /search")

    assert not robots.allowed("https://shop.example/search?q=tea", get)
    assert robots.allowed("https://shop.example/item/1", get)
    robots._cache.clear()
    assert robots.allowed("https://shop.example/search", lambda url, **_: Reply(404))


def test_next_page_stays_on_the_same_site():
    url = "https://shop.example/s?q=tea"
    assert next_page('<a href="/s?q=tea&page=2">Next</a>', url) == "https://shop.example/s?q=tea&page=2"
    assert next_page('<a rel="next" href="?page=2">2</a>', url) == "https://shop.example/s?page=2"
    assert next_page('<a href="https://other.example/2">Next</a>', url) == ""
    assert next_page('<a href="/about">About</a>', url) == ""


def test_new_rows_are_marked_and_dated():
    old = [{"link": "https://a.example/1"}]
    rows = mark_rows([{"link": "https://a.example/1"}, {"link": "https://a.example/2"}], old,
                     datetime(2026, 12, 28, 10, 0))
    assert [r["new"] for r in rows] == ["", "New"]
    assert rows[0]["collected"] == "2026-12-28 10:00"
    assert mark_rows([{"link": "https://a.example/1"}], [])[0]["new"] == ""


def test_run_report_counts_pages(monkeypatch):
    monkeypatch.setattr(runlog, "pages", [])
    assert runlog.report(0) == []
    runlog.note("https://a.example/1", "read")
    runlog.note("https://a.example/2", "not allowed")
    lines = runlog.report(5)
    assert "1 pages read, 0 failed, 1 skipped" in lines[0] and "a.example/2" in lines[1]


def test_price_is_compared_with_the_product_page():
    page = ('<meta property="og:title" content="Tea"><meta property="product:price:amount" content="150">'
            '<meta property="product:price:currency" content="INR">')

    async def fetch(url, key):
        return page

    rows = [{"link": "https://a.example/1", "price_float": 100.0}]
    asyncio.run(confirm_prices(rows, fetch, "web"))
    assert rows[0]["page_note"].startswith("Product page shows")

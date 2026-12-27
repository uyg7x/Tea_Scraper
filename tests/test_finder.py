import asyncio
import json

from agent import build_report, find_missing
from ai.finder_agent import FinderAgent, pick_links, read_product
from ai.reviewer import Reviewer, matches_query
from core.validators import DataValidator

PAGE = '<script type="application/ld+json">{}</script>'.format(json.dumps({
    "@type": "Product", "name": "TWS Earbuds X1", "brand": {"name": "Dubstep"},
    "image": ["https://cdn.example.com/x1.jpg"], "offers": [{"price": "1,299", "priceCurrency": "INR"}]}))


def test_earpods_finds_earbuds():
    assert matches_query({"name": "Dubstep Ear Buds", "link": "N/A"}, "Dubstep earpods")
    row = {"name": "Dubstep TWS Earbuds 40H", "price": "999", "link": "N/A"}
    assert DataValidator().filter_products([row], "dubstep earpods")


def test_only_public_product_links_are_opened():
    text = ("https://dubstep.example/p/1. https://127.0.0.1/a http://plain.example/a https://localhost/x "
            "https://www.youtube.com/watch https://www.amazon.in/dp/x (https://dubstep.example/p/2)")
    assert pick_links(text) == ["https://dubstep.example/p/1", "https://dubstep.example/p/2"]


def test_price_comes_from_the_page():
    p = read_product(PAGE, "https://dubstep.example/p/1")
    assert (p["name"], p["price_text"], p["site"]) == ("Dubstep TWS Earbuds X1", "₹1299", "dubstep.example")
    assert read_product("<p>Price 500</p>", "https://a.example/") is None


def test_finder_runs_only_when_shops_have_little():
    async def fetch(url, site_key):
        return PAGE

    finder = FinderAgent("", Reviewer(), search=lambda prompt: "https://dubstep.example/p/1")
    results = find_missing("dubstep earpods", {"amazon": ([], "no page")}, finder, fetch)
    assert results["web"][0][0]["link"] == "https://dubstep.example/p/1"
    assert "Web search: 1 found" in build_report("dubstep earpods", results)
    full = {"amazon": ([{}] * 3, "ok")}
    assert find_missing("x", full, finder, fetch) == full


def test_failed_web_search_is_reported():
    def broken(prompt):
        raise RuntimeError("no plan")

    found, status = asyncio.run(FinderAgent("", Reviewer(), search=broken).find("x", None))
    assert found == [] and "web search failed" in status

import asyncio
import json

from bs4 import BeautifulSoup

from agent import Agent, build_report
from ai.reviewer import Reviewer, matches_query, remove_duplicates
from ai.selector_agent import SelectorAgent, apply_selectors, product_image, shrink_html

# A layout none of the built-in selectors know.
CARD = '<div class="zz"><p class="t"><a href="/p/{n}">Assam Black Tea Pack {n}</a></p><b class="c">₹{n},299</b></div>'
PAGE = "<html><body>" + "".join(CARD.format(n=n) for n in (1, 2, 3)) + "</body></html>"
ANSWER = json.dumps({"card": "div.zz", "name": "p.t", "price": "b.c", "link": "a"})


def make_agent(tmp_path, html, answer, calls):
    async def fetch(url, site_key):
        return html

    def ask(prompt):
        calls.append(prompt)
        return answer

    return Agent(fetch, SelectorAgent(api_key="test", store=tmp_path / "s.json", ask=ask))


def test_repairs_once_then_reuses_selectors(tmp_path):
    calls = []
    agent = make_agent(tmp_path, PAGE, ANSWER, calls)
    first, _ = asyncio.run(agent.run_site("flipkart", "assam tea"))
    second, how = asyncio.run(agent.run_site("flipkart", "assam tea"))
    assert [p["price_inr"] for p in first] == [1299, 2299, 3299]
    assert first[0]["link"] == "https://www.flipkart.com/p/1"
    assert len(second) == 3 and how.startswith("saved selectors")
    assert first[0]["price_text"] == "₹1,299"
    assert len(calls) == 1


def test_bad_selectors_are_not_saved(tmp_path):
    agent = make_agent(tmp_path, PAGE, '{"card": "div[", "name": "p", "price": "b"}', [])
    asyncio.run(agent.run_site("flipkart", "assam tea"))
    assert not (tmp_path / "s.json").exists()


def test_blocked_site_is_reported(tmp_path):
    agent = make_agent(tmp_path, None, ANSWER, [])
    result = asyncio.run(agent.run_site("flipkart", "assam tea"))
    assert result[0] == []
    assert "FAILED" in build_report("assam tea", {"flipkart": result})


def item(name, price, link):
    return {"name": name, "price_float": price, "price_text": f"₹{price}", "link": link}


def test_duplicates_removed_but_other_sizes_kept():
    products = [
        item("Assam Tea 250g", 100, "https://www.amazon.in/x/dp/B000000001/ref=a"),
        item("Assam Tea 250 g pack", 100, "https://www.amazon.in/y/dp/B000000001/ref=b"),
        item("Assam Tea 250g", 100, "N/A"),
        item("Assam Tea 500g", 180, "N/A"),
    ]
    assert [p["price_float"] for p in remove_duplicates(products)] == [100, 180]


def test_reviewer_can_only_remove():
    products = [item("Assam Tea 250g", 100, "N/A"), item("Assam Tea Strainer", 50, "N/A")]
    kept, _ = Reviewer(ask=lambda prompt: "[2, 9]").review(products, "assam tea")
    assert kept == products[:1]
    kept, note = Reviewer(ask=lambda prompt: "no idea").review(products, "assam tea")
    assert kept == products and "failed" in note


def test_struck_through_price_is_skipped():
    html = '<div class="zz"><p class="t">Assam Black Tea</p><del><b class="c">₹999</b></del></div>'
    assert apply_selectors(html, "https://x.test", json.loads(ANSWER)) == []


def test_small_page_slice_keeps_the_products():
    # One price in a filter bar far above the product list.
    page = "<div>Under ₹500</div>" + "<p>menu</p>" * 3000 + PAGE
    small = shrink_html(page, 2_000)
    assert len(small) <= 2_000 and small.count("Assam Black Tea") == 3


def test_other_brands_are_dropped_and_ad_links_shortened():
    ad = ("https://www.amazon.in/sspa/click?ie=UTF8&url=%2FFastrack-Silicone-Watch%2Fdp%2F"
          "B0CQPBSX3P%2Fref%3Dsr_1%3Fkeywords%3DFastrack%2Bwatch")
    other = ("https://www.amazon.in/sspa/click?url=%2FV2A-Digital-Watch%2Fdp%2FB07HF2Q7ND"
             "%3Fkeywords%3DFastrack%2Bwatch")
    products = [item("Analog Unisex Watch", 796, ad), item("Digital Sports Watch", 698, other)]
    kept, _ = Reviewer(ask=lambda prompt: "[]").review(products, "Fastrack watch")
    assert [p["link"] for p in kept] == ["https://www.amazon.in/Fastrack-Silicone-Watch/dp/B0CQPBSX3P"]
    assert matches_query(item("Assam Tea 1kg", 1, "N/A"), "assam tea")


def test_selectors_with_nulls_are_ignored(tmp_path):
    agent = make_agent(tmp_path, PAGE, '{"card": null, "name": null, "price": null}', [])
    assert asyncio.run(agent.run_site("flipkart", "assam tea"))[0] == []


def test_thumbnail_is_the_product_picture():
    card = BeautifulSoup(
        '<div><img src="https://x.test/badge.png" alt="assured">'
        '<img src="data:image/gif;base64,AA" data-src="/w.jpg" alt="Fastrack watch"></div>', "html.parser")
    assert product_image(card, "Fastrack Analog Watch", "https://x.test") == "https://x.test/w.jpg"
    assert product_image(BeautifulSoup("<div></div>", "html.parser"), "Watch", "https://x.test") == "N/A"

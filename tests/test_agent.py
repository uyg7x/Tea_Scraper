import asyncio
import json

from agent import Agent, build_report
from ai.selector_agent import SelectorAgent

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
    assert len(second) == 3 and how == "saved selectors"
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

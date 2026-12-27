from autostart import script
from dashboard import history


def row(price, link="https://www.amazon.in/a/dp/B000000001"):
    return {"site": "Amazon India", "name": "Tea", "price_inr": str(price), "link": link}


def test_history_follows_a_product_across_runs():
    runs = [("agent_tea_20261220_090000.csv", [row(300)]),
            ("agent_tea_20261221_090000.csv", [row(250)]),
            ("agent_tea_20261227_090000.csv", [row(280, "https://www.amazon.in/b/dp/B000000001")])]
    data = history.build(runs)
    assert data["items"][0]["points"][0] == ["2026-12-20T09:00", 300.0]
    assert data["items"][0]["verdict"] == "Was Rs 30 cheaper before"
    assert len(data["shops"]["Amazon India"]) == 3


def test_verdicts():
    assert history.verdict([["a", 5]]) == "First time seen"
    assert history.verdict([["a", 5], ["b", 4]]) == "Lowest price so far"
    assert history.verdict([["a", 5], ["b", 6]]) == "Highest price so far"


def test_news_has_no_price_history():
    data = history.build([("agent_news_20261227_090000.csv", [{"site": "X", "price_inr": "", "link": "N/A"}])])
    assert data == {"items": [None], "shops": {}}


def test_startup_script():
    text = script(r"C:\My Dir\.venv\Scripts\python.exe", r"C:\My Dir")
    assert 'cd /d "C:\\My Dir"'.replace("\\\\", "\\") in text and "-m dashboard.app" in text

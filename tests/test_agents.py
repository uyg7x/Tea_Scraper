from datetime import datetime, timedelta

from ai import reminder_agent as reminders
from ai.dashboard_agent import compare, summarise
from ai.skills import load_skill


def test_every_agent_has_a_skill():
    for name in ("scraper", "reviewer", "dashboard", "reminder"):
        assert load_skill(name).startswith("# Skill")


def test_price_changes_and_summary():
    old = [{"site": "A", "name": "Tea", "price_inr": "100", "link": "https://a/1"}]
    new = [{"site": "A", "name": "Tea", "price_inr": 80.0, "link": "https://a/1"},
           {"site": "A", "name": "Coffee", "price_inr": 90.0, "link": "https://a/2"}]
    assert compare(new, old) == {"https://a/1": {"kind": "down", "by": 20.0}, "https://a/2": {"kind": "new"}}
    assert compare(new, []) == {}
    assert "1 new, 1 cheaper" in summarise("tea", new, old)


def test_schedules():
    now = datetime(2026, 12, 27, 19, 0)  # a Sunday
    assert reminders.next_run("daily 09:00", now) == datetime(2026, 12, 28, 9, 0)
    assert reminders.next_run("weekly mon 10:30", now) == datetime(2026, 12, 28, 10, 30)
    assert reminders.next_run("every 6 hours", now) == now + timedelta(hours=6)
    assert reminders.next_run("daily 25:00", now) is None
    assert reminders.understand("every morning", ask=lambda p: "daily 09:00") == "daily 09:00"
    assert reminders.understand("sometime", ask=lambda p: "NONE") is None


def test_reminder_runs_once_when_due(tmp_path):
    store = tmp_path / "r.json"
    item = reminders.add("assam tea", "every 1 hours", store=store)
    later = datetime.now() + timedelta(days=2)
    assert [i["query"] for i in reminders.take_due(later, store)] == ["assam tea"]
    assert reminders.take_due(later, store) == []
    assert reminders.remove(item["id"], store) and reminders.load(store) == []

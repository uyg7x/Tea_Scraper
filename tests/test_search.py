import sys
import time

import pytest

from dashboard import search


def wait():
    for _ in range(200):
        if not search.status()["running"]:
            return search.status()
        time.sleep(0.05)
    raise AssertionError("search did not finish")


def test_search_runs_and_reports_the_saved_file(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    search.start("tea", "shop", [sys.executable, "-c", "print('Checking...'); print('Saved: a.csv')"])
    result = wait()
    assert result["found"] and "Checking..." in result["lines"]


def test_search_needs_words_and_a_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ValueError):
        search.start("  ")
    with pytest.raises(ValueError):
        search.start("watch")


def test_key_is_saved_and_checked(monkeypatch, tmp_path):
    monkeypatch.setattr(search, "ENV_FILE", tmp_path / ".env")
    monkeypatch.setenv("GROQ_API_KEY", "")
    search.save_key("gsk_" + "a" * 30)
    assert "gsk_" in (tmp_path / ".env").read_text()
    with pytest.raises(ValueError):
        search.save_key("bad key\nX=1")

"""Run a search from the dashboard, so no terminal is needed."""
import os
import re
import subprocess
import sys
import threading
from collections import deque
from pathlib import Path

from dotenv import set_key

from core.news import is_news

ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = ROOT / ".env"
LOCK = threading.Lock()
TIME_LIMIT = 3600
# One search per tab, so a slow search in one tab never blocks another.
states = {kind: {"running": False, "query": "", "lines": deque(maxlen=200), "found": False}
          for kind in ("shop", "news", "business", "jobs")}


def has_key() -> bool:
    return bool(os.getenv("GROQ_API_KEY") or os.getenv("GEMINI_API_KEY"))


def save_key(key: str) -> None:
    """Keep the key in .env on this computer. Groq keys start with gsk_."""
    key = key.strip()
    if not re.fullmatch(r"[\w.\-]{20,200}", key):
        raise ValueError("That does not look like an API key.")
    groq = key.startswith("gsk_")
    ENV_FILE.touch(mode=0o600, exist_ok=True)
    # Groq wins when both are set, so a new Gemini key has to clear the old one.
    for name, value in (("GROQ_API_KEY", key if groq else ""), ("GEMINI_API_KEY", "" if groq else key)):
        if value or name == "GROQ_API_KEY":
            set_key(str(ENV_FILE), name, value)
            os.environ[name] = value


def status(kind: str = "shop") -> dict:
    state = states.get(kind, states["shop"])
    with LOCK:
        return {**state, "lines": list(state["lines"])[-60:], "has_key": has_key()}


def start(query: str, kind: str = "shop", command: list[str] | None = None) -> None:
    query = " ".join(query.split())[:100]
    if not query:
        raise ValueError("Type what to search for.")
    if kind not in ("shop", "news", "business", "jobs"):
        raise ValueError("Unknown tab.")
    if kind == "news" and not is_news(query):
        query = f"{query} news"
    news = kind in ("shop", "news") and is_news(query)
    if not news and not has_key():
        raise ValueError("Add your Groq or Gemini API key first.")
    state = states[kind]
    with LOCK:
        if state["running"]:
            raise ValueError("A search is already running in this tab.")
        state.update(running=True, query=query, found=False)
        state["lines"].clear()
    threading.Thread(target=_run, args=(state, query, "shop" if kind == "news" else kind, command), daemon=True).start()


def _run(state: dict, query: str, kind: str, command: list[str] | None) -> None:
    # No shell, and "--" so a search can never be read as an option.
    command = command or [sys.executable, str(ROOT / "agent.py"), "--kind", kind, "--", query]
    try:
        process = subprocess.Popen(
            command, cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env={**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"},
            encoding="utf-8", errors="replace")
        process.stdin.close()  # a closed pipe, so it never stops to ask a question
        timer = threading.Timer(TIME_LIMIT, process.kill)
        timer.start()
        try:
            for line in process.stdout:
                with LOCK:
                    if line.strip():
                        state["lines"].append(line.rstrip())
                    state["found"] = state["found"] or line.startswith("Saved: ")
            process.wait()
        finally:
            timer.cancel()
    except OSError as e:
        with LOCK:
            state["lines"].append(f"Could not start the search: {type(e).__name__}")
    finally:
        with LOCK:
            state["running"] = False

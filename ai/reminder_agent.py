"""Agent 4: remembers searches and says when each should run next."""
import json
import logging
import re
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta

from ai import llm
from ai.skills import load_skill
from core.config import AI_API_KEY, BASE_DIR, DATA_DIR

logger = logging.getLogger(__name__)

STORE = DATA_DIR / "reminders.json"
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
LOCK = threading.Lock()
CLOCK = r"([01]?\d|2[0-3]):([0-5]\d)"


def next_run(when: str, after: datetime) -> datetime | None:
    """Next time for 'daily 09:00', 'weekly mon 10:00' or 'every 6 hours'."""
    text = " ".join(when.lower().split())
    if m := re.fullmatch(r"every (\d{1,3}) hours?", text):
        hours = int(m[1])
        return after + timedelta(hours=hours) if 1 <= hours <= 168 else None
    if m := re.fullmatch(rf"daily {CLOCK}", text):
        run = after.replace(hour=int(m[1]), minute=int(m[2]), second=0, microsecond=0)
        return run if run > after else run + timedelta(days=1)
    if m := re.fullmatch(rf"weekly ({'|'.join(DAYS)}) {CLOCK}", text):
        run = after.replace(hour=int(m[2]), minute=int(m[3]), second=0, microsecond=0)
        run += timedelta(days=(DAYS.index(m[1]) - run.weekday()) % 7)
        return run if run > after else run + timedelta(days=7)
    return None


def understand(words: str, api_key: str = AI_API_KEY, ask=None) -> str | None:
    """Return a standard schedule, using the AI only for free wording."""
    text = " ".join(words.lower().split())
    if next_run(text, datetime.now()):
        return text
    ask = ask or ((lambda prompt: llm.generate(prompt, api_key)) if api_key else None)
    if not ask or not text:
        return None
    try:
        answer = ask(f"{load_skill('reminder')}\n\nUser's words: {text[:100]}").strip().lower()
    except Exception as e:
        logger.warning(f"Could not understand the time: {type(e).__name__}")
        return None
    return answer if next_run(answer, datetime.now()) else None


def load(store=STORE) -> list[dict]:
    try:
        return json.loads(store.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []


def _save(items: list[dict], store) -> None:
    temp = store.with_suffix(".tmp")
    temp.write_text(json.dumps(items, indent=2), encoding="utf-8")
    temp.replace(store)


def add(query: str, words: str, store=STORE, ask=None) -> dict:
    query = " ".join(query.split())[:100]
    when = understand(words, ask=ask)
    if not query:
        raise ValueError("Type what to search for.")
    if not when:
        raise ValueError('Time not understood. Try "daily 09:00", "weekly mon 10:00" or "every 6 hours".')
    item = {"id": uuid.uuid4().hex[:8], "query": query, "when": when,
            "next_run": next_run(when, datetime.now()).isoformat(timespec="minutes")}
    with LOCK:
        _save([*load(store), item], store)
    return item


def remove(reminder_id: str, store=STORE) -> bool:
    with LOCK:
        items = load(store)
        kept = [i for i in items if i["id"] != reminder_id]
        _save(kept, store)
    return len(kept) != len(items)


def take_due(now: datetime, store=STORE) -> list[dict]:
    """Due reminders, each moved to its next time. A missed run happens once."""
    with LOCK:
        items = load(store)
        due = [i for i in items if datetime.fromisoformat(i["next_run"]) <= now]
        for item in due:
            item["next_run"] = next_run(item["when"], now).isoformat(timespec="minutes")
        if due:
            _save(items, store)
    return due


def run_search(query: str) -> None:
    # No shell, and "--" so a search can never be read as an option.
    subprocess.run([sys.executable, str(BASE_DIR / "agent.py"), "--", query],
                   cwd=BASE_DIR, input=b"", timeout=3600, check=False)  # a pipe, so it never prompts


def watch(run=run_search, every: float = 30) -> None:
    while True:
        try:
            for item in take_due(datetime.now()):
                print(f"Reminder: searching for {item['query']}")
                run(item["query"])
        except Exception as e:  # one bad run must not stop later reminders
            logger.warning(f"Reminder failed: {type(e).__name__}: {e}")
        time.sleep(every)

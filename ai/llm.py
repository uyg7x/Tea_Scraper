"""One function to ask an AI model: Groq keys start with gsk_, others are Gemini."""
import json
import time

import requests

from core.config import GEMINI_MODEL, GROQ_MODEL

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"


def is_groq(key: str) -> bool:
    return key.startswith("gsk_")


def html_limit(key: str) -> int:
    """Page characters to send. Groq's free plan allows only about 8,000 tokens a minute."""
    return 14_000 if is_groq(key) else 60_000


def _post(url: str, headers: dict, body: dict) -> dict:
    for attempt in range(3):
        resp = requests.post(url, headers=headers, json=body, timeout=90)
        if resp.status_code != 429 or attempt == 2:
            break
        try:
            wait = float(resp.headers.get("retry-after", 30))
        except ValueError:
            wait = 30
        if wait > 90:  # daily limit used up: waiting will not help
            break
        print(f"AI rate limit, waiting {wait:.0f}s...")
        time.sleep(wait + 1)
    resp.raise_for_status()
    return resp.json()


def generate(prompt: str, api_key: str) -> str:
    if is_groq(api_key):
        body = {"model": GROQ_MODEL, "messages": [{"role": "user", "content": prompt}],
                "max_completion_tokens": 1500}
        if GROQ_MODEL.startswith("openai/gpt-oss"):
            body["reasoning_effort"] = "low"
        data = _post(GROQ_URL, {"Authorization": f"Bearer {api_key}"}, body)
        return data["choices"][0]["message"].get("content") or ""
    data = _post(GEMINI_URL.format(model=GEMINI_MODEL), {"x-goog-api-key": api_key},
                 {"contents": [{"parts": [{"text": prompt}]}]})
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    return "".join(p.get("text", "") for p in candidates[0].get("content", {}).get("parts", []))


def web_search(prompt: str, api_key: str) -> str:
    """Ask with the provider's own web search. Returns all the text, links included."""
    if is_groq(api_key):
        data = _post(GROQ_URL, {"Authorization": f"Bearer {api_key}"}, {
            "model": GROQ_MODEL, "messages": [{"role": "user", "content": prompt}],
            "tools": [{"type": "browser_search"}], "tool_choice": "required",
            "max_completion_tokens": 2048, "reasoning_effort": "low"})
        message = data["choices"][0]["message"]
    else:
        data = _post(GEMINI_URL.format(model=GEMINI_MODEL), {"x-goog-api-key": api_key},
                     {"contents": [{"parts": [{"text": prompt}]}], "tools": [{"google_search": {}}]})
        message = (data.get("candidates") or [{}])[0]
    # The answer comes first, then whatever the search itself returned.
    answer = str(message.get("content") or "")
    return answer + "\n" + json.dumps(message, ensure_ascii=False)

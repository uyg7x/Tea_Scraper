"""One function to ask an AI model. The start of the key says which provider it is."""
import json
import time

import requests

from core.config import ANTHROPIC_MODEL, GEMINI_MODEL, GROQ_MODEL, OPENAI_MODEL, XAI_MODEL

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OPENAI_URL = "https://api.openai.com/v1/responses"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
XAI_URL = "https://api.grok.com/v1/responses"
# Provider -> the name its key is saved under in .env
ENV_NAMES = {"groq": "GROQ_API_KEY", "gemini": "GEMINI_API_KEY", "openai": "OPENAI_API_KEY",
             "anthropic": "ANTHROPIC_API_KEY", "xai": "XAI_API_KEY"}


def provider(key: str) -> str:
    for start, name in (("gsk_", "groq"), ("sk-ant-", "anthropic"), ("sk-", "openai"), ("xai-", "xai")):
        if key.startswith(start):
            return name
    return "gemini"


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


def _responses(prompt: str, api_key: str, search: bool) -> tuple[str, list]:
    """OpenAI and xAI share the Responses API."""
    openai = provider(api_key) == "openai"
    body = {"model": OPENAI_MODEL if openai else XAI_MODEL, "input": [{"role": "user", "content": prompt}]}
    if openai:
        body.update(reasoning={"effort": "low"}, max_output_tokens=4000)
    if search:
        body["tools"] = [{"type": "web_search"}]
        if openai:
            body["tool_choice"] = "required"
    data = _post(OPENAI_URL if openai else XAI_URL, {"Authorization": f"Bearer {api_key}"}, body)
    output = data.get("output") or []
    text = "".join(part.get("text", "") for item in output if item.get("type") == "message"
                   for part in item.get("content", []) if part.get("type") == "output_text")
    return text, output


def _claude(prompt: str, api_key: str, search: bool) -> tuple[str, list]:
    body = {"model": ANTHROPIC_MODEL, "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}]}
    if search:
        body["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]
    data = _post(ANTHROPIC_URL, {"x-api-key": api_key, "anthropic-version": "2026-10-21"}, body)
    content = data.get("content") or []
    return "".join(b.get("text", "") for b in content if b.get("type") == "text"), content


ASK = {"openai": _responses, "xai": _responses, "anthropic": _claude}


def generate(prompt: str, api_key: str) -> str:
    if ask := ASK.get(provider(api_key)):
        return ask(prompt, api_key, False)[0]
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
    if ask := ASK.get(provider(api_key)):
        answer, raw = ask(prompt, api_key, True)
        return answer + "\n" + json.dumps(raw, ensure_ascii=False)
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

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Fixed rates, used only for sorting and the "about Rs" figure.
CURRENCY_TO_INR = {"INR": 1.0, "USD": 88.0}

# One key is enough. If several are set, the first in this list is used.
KEY_NAMES = ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "XAI_API_KEY")
AI_API_KEY = next((v.strip() for name in KEY_NAMES if (v := os.getenv(name, "")).strip()), "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
XAI_MODEL = os.getenv("XAI_MODEL", "grok-4.7")


def _site(name, url, search, currency="INR"):
    return {"name": name, "url": url, "base_search_url": url + search, "currency": currency}


SITES_CONFIG = {
    "robu": _site("Robu.in", "https://robu.in", "/?s={query}"),
    "amazon": _site("Amazon India", "https://www.amazon.in", "/s?k={query}"),
    "flipkart": _site("Flipkart", "https://www.flipkart.com", "/search?q={query}"),
    "alibaba": _site("Alibaba", "https://www.alibaba.com", "/trade/search?SearchText={query}", "USD"),
    "ebay": _site("eBay", "https://www.ebay.com", "/sch/i.html?_nkw={query}", "USD"),
    "newegg": _site("Newegg", "https://www.newegg.com", "/p/pl?d={query}", "USD"),
    "walmart": _site("Walmart", "https://www.walmart.com", "/search?q={query}", "USD"),
    "meesho": _site("Meesho", "https://www.meesho.com", "/search?q={query}"),
    "snapdeal": _site("Snapdeal", "https://www.snapdeal.com", "/search?keyword={query}"),
    "temu": _site("Temu", "https://www.temu.com", "/search_result.html?search_key={query}", "USD"),
}

VALIDATION_RULES = {
    "product_name": {
        "min_length": 5,
        "max_length": 200,
        "forbidden_patterns": [r"^(click|subscribe|login)", r"^https?://"],
    },
    "price": {"min_length": 1, "max_length": 20, "forbidden_patterns": [r"^[^0-9]*$"]},
}

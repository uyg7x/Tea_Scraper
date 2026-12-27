"""Price history built from your saved runs of the same search."""
import re

from ai.reviewer import link_key


def run_time(filename: str) -> str:
    """'agent_tea_20261227_190800.csv' -> '2026-12-27T19:08'."""
    m = re.search(r"_(\d{4})(\d\d)(\d\d)_(\d\d)(\d\d)\d\d\.csv$", filename)
    return f"{m[1]}-{m[2]}-{m[3]}T{m[4]}:{m[5]}" if m else ""


def price(row) -> float | None:
    try:
        return float(row.get("price_inr") or "")
    except ValueError:
        return None


def key(row) -> str:
    return link_key(row.get("link", "")) or f"{row.get('site')}|{row.get('name')}"


def verdict(points: list) -> str:
    """Is today's price really good compared with the prices you saw before?"""
    now, earlier = points[-1][1], [p for _, p in points[:-1]]
    if not earlier:
        return "First time seen"
    if now < min(earlier):
        return "Lowest price so far"
    if now == earlier[-1]:
        return "Same as last time"
    if now > max(earlier):
        return "Highest price so far"
    if now > min(earlier):
        return f"Was Rs {now - min(earlier):,.0f} cheaper before"
    return "Matches the lowest price seen"


def build(runs: list[tuple[str, list[dict]]]) -> dict:
    """runs is [(filename, rows)], oldest first; the last one is on screen."""
    seen: dict[str, list] = {}
    shops: dict[str, list] = {}
    for filename, rows in runs:
        when = run_time(filename)
        lowest_item: dict[str, float] = {}
        lowest_shop: dict[str, float] = {}
        for row in rows:
            value = price(row)
            if value is None:
                continue
            for table, name in ((lowest_item, key(row)), (lowest_shop, row.get("site"))):
                table[name] = min(value, table.get(name, value))
        for name, value in lowest_item.items():
            seen.setdefault(name, []).append([when, value])
        for name, value in lowest_shop.items():
            shops.setdefault(name, []).append([when, value])

    items = []
    on_screen = run_time(runs[-1][0]) if runs else ""
    for row in runs[-1][1] if runs else []:
        points = seen.get(key(row), [])
        current = points and points[-1][0] == on_screen
        items.append({"points": points, "verdict": verdict(points)} if current else None)
    return {"items": items, "shops": shops}

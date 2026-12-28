"""Local dashboard for the result files.  Run:  python -m dashboard.app"""
import csv
import json
import threading
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen

from dotenv import load_dotenv

load_dotenv()

from ai import reminder_agent
from ai.dashboard_agent import compare
from ai.skills import load_skill
from core.news import is_news
from dashboard import history, search

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PAGE = Path(__file__).with_name("index.html")
PORT = 8765
KINDS = {"agent": "shop", "biz": "business", "job": "jobs"}


def list_files() -> list[dict]:
    found = [p for prefix in KINDS for p in DATA_DIR.glob(f"{prefix}_*.csv")]
    files = sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for p in files:
        parts = p.stem.split("_")  # <kind>_<search words>_<date>_<time>
        kind = KINDS[parts[0]]
        out.append({
            "kind": "news" if kind == "shop" and is_news(" ".join(parts[1:-2])) else kind,
            "file": p.name,
            "search": " ".join(parts[1:-2]) or p.stem,
            "when": f"{datetime.fromtimestamp(p.stat().st_mtime).astimezone():%d %b %Y, %H:%M}",
        })
    return out


def read_rows(name: str) -> list[dict] | None:
    """Rows of one listed file. Anything else returns None."""
    if name not in {f["file"] for f in list_files()}:
        return None
    with open(DATA_DIR / name, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    for row in rows:  # the CSV guards "+91..." from spreadsheets with a quote
        if str(row.get("phone") or "").startswith("'+"):
            row["phone"] = row["phone"][1:]
    return rows


def insights(name: str) -> dict | None:
    """Saved summary of one file, plus what changed since the run before it."""
    files = list_files()
    index = next((i for i, f in enumerate(files) if f["file"] == name), None)
    if index is None:
        return None
    this = (files[index]["kind"], files[index]["search"])
    older = next((f for f in files[index + 1:] if (f["kind"], f["search"]) == this), None)
    rows = read_rows(name)
    changes = compare(rows, read_rows(older["file"]) if older else [])
    summary = (DATA_DIR / name).with_suffix(".summary.txt")
    news = bool(rows) and not rows[0].get("price_inr")  # older news runs saved one too
    return {
        "summary": summary.read_text(encoding="utf-8") if summary.exists() and not news else "",
        "changes": changes,
    }


def price_history(name: str) -> dict | None:
    """History from this run and earlier runs of the same search."""
    files = list_files()
    chosen = next((f for f in files if f["file"] == name), None)
    if chosen is None:
        return None
    names = sorted((f["file"] for f in files
                    if (f["kind"], f["search"]) == (chosen["kind"], chosen["search"])), key=history.run_time)
    names = names[: names.index(name) + 1][-60:]
    return history.build([(n, read_rows(n)) for n in names])


def agent_work(name: str) -> list[dict] | None:
    if name not in {f["file"] for f in list_files()}:
        return None
    try:
        work = json.loads((DATA_DIR / name).with_suffix(".work.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        work = {}
    work["reminder"] = [f"{r['query']}: {r['when']}, next {r['next_run'].replace('T', ' ')}"
                        for r in reminder_agent.load()] or ["No reminders set"]
    titles = {"finder": "Finder", "scraper": "Scraper", "reviewer": "Reviewer", "verifier": "Verifier", "dashboard": "Dashboard", "reminder": "Reminder"}
    return [{"agent": title, "did": work.get(k) or ["No record for this run"], "skill": load_skill(k)}
            for k, title in titles.items()]


def delete_file(name: str) -> bool:
    """Remove one saved search and its notes. Only listed result files."""
    if name not in {f["file"] for f in list_files()}:
        return False
    path = DATA_DIR / name
    for extra in (path, path.with_suffix(".summary.txt"), path.with_suffix(".work.json")):
        extra.unlink(missing_ok=True)
    return True


def already_running(address: str) -> bool:
    try:
        with urlopen(f"{address}/api/files", timeout=2) as resp:
            return resp.status == 200
    except OSError:
        return False


class Handler(BaseHTTPRequestHandler):
    def reply(self, status: int, body: bytes, kind: str, disposition: str = ""):
        self.send_response(status)
        self.send_header("Content-Type", f"{kind}; charset=utf-8" if kind != "application/pdf" else kind)
        if disposition:
            self.send_header("Content-Disposition", disposition)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # Only answer requests addressed to this computer (blocks DNS rebinding).
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.reply(403, b"Forbidden", "text/plain")
        url = urlparse(self.path)
        if url.path == "/":
            return self.reply(200, PAGE.read_bytes(), "text/html")
        if url.path == "/api/files":
            return self.reply(200, json.dumps(list_files()).encode(), "application/json")
        if url.path == "/api/rows":
            rows = read_rows(parse_qs(url.query).get("file", [""])[0])
            if rows is not None:
                return self.reply(200, json.dumps(rows).encode(), "application/json")
        if url.path == "/api/insights":
            data = insights(parse_qs(url.query).get("file", [""])[0])
            if data is not None:
                return self.reply(200, json.dumps(data).encode(), "application/json")
        if url.path in ("/api/history", "/api/agents"):
            build = price_history if url.path == "/api/history" else agent_work
            data = build(parse_qs(url.query).get("file", [""])[0])
            if data is not None:
                return self.reply(200, json.dumps(data).encode(), "application/json")
        if url.path == "/api/reminders":
            return self.reply(200, json.dumps(reminder_agent.load()).encode(), "application/json")
        if url.path == "/api/search":
            return self.reply(200, json.dumps(search.status(parse_qs(url.query).get("kind", ["shop"])[0])).encode(), "application/json")
        if url.path == "/pdf":
            return self.send_pdf(parse_qs(url.query))
        return self.reply(404, b"Not found", "text/plain")

    def do_POST(self):
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        # Another website cannot send JSON here without the browser blocking it.
        if (host.split(":")[0] not in ("127.0.0.1", "localhost")
                or origin not in (None, f"http://{host}")
                or self.headers.get("Content-Type") != "application/json"):
            return self.reply(403, b"Forbidden", "text/plain")
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 2000:
                raise ValueError("Bad request.")
            data = json.loads(self.rfile.read(length))
            if self.path == "/api/reminders/add":
                result = reminder_agent.add(str(data["query"]), str(data["when"]))
            elif self.path == "/api/reminders/remove":
                result = {"removed": reminder_agent.remove(str(data["id"]))}
            elif self.path == "/api/search":
                kind = str(data.get("kind", "shop"))
                search.start(str(data["query"]), kind)
                result = search.status(kind)
            elif self.path == "/api/files/delete":
                result = {"removed": delete_file(str(data["file"]))}
            elif self.path == "/api/key":
                search.save_key(str(data["key"]))
                result = {"saved": True}
            else:
                return self.reply(404, b"Not found", "text/plain")
        except (ValueError, KeyError, TypeError) as e:
            return self.reply(400, str(e).encode(), "text/plain")
        return self.reply(200, json.dumps(result).encode(), "application/json")

    def send_pdf(self, query: dict):
        name = query.get("file", [""])[0]
        rows = read_rows(name)
        if rows is None:
            return self.reply(404, b"Not found", "text/plain")
        try:
            from dashboard.pdf import build_pdf
        except ImportError:
            return self.reply(500, b"Run: pip install -r requirements.txt", "text/plain")
        entry = next(f for f in list_files() if f["file"] == name)
        body = build_pdf(f"PJY Org: {entry['search']} ({entry['when']})", rows, entry["kind"])
        # HTTP headers must be plain ASCII, so other letters are replaced in the file name.
        pdf_name = "".join(c if c.isascii() else "_" for c in Path(name).stem) + ".pdf"
        how = "attachment" if query.get("download") else "inline"
        return self.reply(200, body, "application/pdf", f'{how}; filename="{pdf_name}"')

    def log_message(self, *args):  # keep the terminal quiet
        pass


def main():
    address = f"http://127.0.0.1:{PORT}"
    # Windows lets two servers share a port, which would run every reminder twice.
    if already_running(address):
        print(f"The dashboard is already running at {address}")
        webbrowser.open(address)
        return
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Dashboard running at {address}  (press Ctrl+C to stop)")
    webbrowser.open(address)
    threading.Thread(target=reminder_agent.watch, daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

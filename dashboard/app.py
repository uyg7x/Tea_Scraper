"""Local dashboard for the result files.  Run:  python -m dashboard.app"""
import csv
import json
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PAGE = Path(__file__).with_name("index.html")
PORT = 8765


def list_files() -> list[dict]:
    files = sorted(DATA_DIR.glob("agent_*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    out = []
    for p in files:
        parts = p.stem.split("_")  # agent_<search words>_<date>_<time>
        out.append({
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
        return list(csv.DictReader(f))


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
        if url.path == "/pdf":
            return self.send_pdf(parse_qs(url.query))
        return self.reply(404, b"Not found", "text/plain")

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
        body = build_pdf(f"Tea Scraper: {entry['search']} ({entry['when']})", rows)
        # HTTP headers must be plain ASCII, so other letters are replaced in the file name.
        pdf_name = "".join(c if c.isascii() else "_" for c in Path(name).stem) + ".pdf"
        how = "attachment" if query.get("download") else "inline"
        return self.reply(200, body, "application/pdf", f'{how}; filename="{pdf_name}"')

    def log_message(self, *args):  # keep the terminal quiet
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    address = f"http://127.0.0.1:{PORT}"
    print(f"Dashboard running at {address}  (press Ctrl+C to stop)")
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()

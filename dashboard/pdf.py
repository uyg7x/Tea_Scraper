"""Turn one result file into a PDF with a clickable link for every product."""
from functools import partial
from io import BytesIO
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table


def plain(text: str) -> str:
    """The built-in PDF fonts have no rupee sign or Indian scripts."""
    text = (text or "").replace("₹", "Rs ")
    return text.encode("cp1252", "replace").decode("cp1252")


# Pixel art: a tea cup with steam, then the letters PJY.
CUP = ["..#..#....", "...#..#...", "..#..#....", "..........",
       "########..", "########.#", "########.#", "########..", ".######...", "##########"]
WORD = ["####. ..### #...#", "#...# ...#. .#.#.", "####. ...#. ..#..", "#.... #..#. ..#..", "#.... .##.. ..#.."]


def watermark(canvas, doc):
    """A faint pixel 'PJY' mark behind the text of every page."""
    width, height = doc.pagesize
    canvas.saveState()
    canvas.setFillColor(colors.HexColor("#1769b5"))
    canvas.setFillAlpha(0.14)
    for art, size, top in ((CUP, 22, height / 2 + 190), (WORD, 20, height / 2 - 60)):
        left = (width - len(art[0]) * size) / 2
        for row, line in enumerate(art):
            for col, pixel in enumerate(line):
                if pixel == "#":
                    canvas.rect(left + col * size, top - row * size, size - 1.5, size - 1.5, stroke=0, fill=1)
    canvas.restoreState()


def cell_text(row: dict, *keys: str) -> str:
    return "<br/>".join(escape(plain(row.get(k))) for k in keys if row.get(k))


def build_pdf(title: str, rows: list[dict], kind: str = "shop") -> bytes:
    styles = getSampleStyleSheet()
    small = styles["BodyText"]
    news = kind == "news" or (kind == "shop" and bool(rows) and not rows[0].get("price_inr"))
    data = [{"business": ["Name", "Contact", "Address", "Website"],
             "jobs": ["Job", "Company and place", "Salary / posted", "Link"],
             "news": ["Outlet", "Headline", "Published", "Link"]}.get(
                 "news" if news else kind, ["Shop", "Product", "Price", "Source"])]
    for row in rows:
        link = row.get("link") or ""
        source = (f'<link href={quoteattr(link)} color="#1769b5"><u>Open</u></link>'
                  if link.startswith(("http://", "https://")) else "No link")
        join = partial(cell_text, row)
        if kind == "business":
            cells = [join("name", "check"), join("phone", "email"), join("address")]
        elif kind == "jobs":
            cells = [join("name", "check"), join("company", "address"), join("salary", "posted")]
        else:
            cells = [join("site"), join("name"), join("price_text")]
        extra = ["New since last search"] if row.get("new") else []
        if row.get("collected"):
            extra.append(f"Collected {row['collected'][:10]}")
        if extra:
            first = 1 if news else 0
            cells[first] += f'<br/><font size="7" color="#4a6c8c">{escape(" | ".join(extra))}</font>'
        data.append([Paragraph(c, small) for c in [*cells, source]])
    widths = {"business": [130, 170, 170, 50], "jobs": [170, 180, 120, 50]}.get(kind, [80, 310, 80, 50])
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c3dcf3")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e0f0ff")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ])
    out = BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, title=plain(title),
                            leftMargin=30, rightMargin=30, topMargin=36, bottomMargin=36)
    doc.build([Paragraph(escape(plain(title)), styles["Title"]),
               Paragraph(f"{len(rows)} {'headlines' if news else 'results' if kind in ('business', 'jobs') else 'products'}", small), Spacer(1, 10), table],
              onFirstPage=watermark, onLaterPages=watermark)
    return out.getvalue()

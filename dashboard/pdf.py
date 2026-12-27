"""Turn one result file into a PDF with a clickable link for every product."""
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


def build_pdf(title: str, rows: list[dict]) -> bytes:
    styles = getSampleStyleSheet()
    small = styles["BodyText"]
    news = bool(rows) and not rows[0].get("price_inr")
    data = [["Outlet", "Headline", "Published", "Link"] if news else ["Shop", "Product", "Price", "Source"]]
    for row in rows:
        link = row.get("link") or ""
        source = (f'<link href={quoteattr(link)} color="#1f6f4a"><u>Open</u></link>'
                  if link.startswith(("http://", "https://")) else "No link")
        data.append([
            Paragraph(escape(plain(row.get("site"))), small),
            Paragraph(escape(plain(row.get("name"))), small),
            Paragraph(escape(plain(row.get("price_text"))), small),
            Paragraph(source, small),
        ])
    table = Table(data, colWidths=[80, 310, 80, 50], repeatRows=1)
    table.setStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d5d3cb")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eceae3")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ])
    out = BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, title=plain(title),
                            leftMargin=30, rightMargin=30, topMargin=36, bottomMargin=36)
    doc.build([Paragraph(escape(plain(title)), styles["Title"]),
               Paragraph(f"{len(rows)} {'headlines' if news else 'products'}", small), Spacer(1, 10), table])
    return out.getvalue()

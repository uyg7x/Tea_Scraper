from io import BytesIO

import pytest

from dashboard import app
from dashboard.pdf import build_pdf


def test_only_result_files_can_be_read(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DATA_DIR", tmp_path)
    (tmp_path / "agent_assam_tea_20261227_100000.csv").write_text(
        "site,name,price_text,price_inr,link\nFlipkart,Assam Tea,₹100,100,https://x.test/p\n",
        encoding="utf-8-sig")
    (tmp_path / "secret.csv").write_text("a\n1\n")
    [entry] = app.list_files()
    assert entry["search"] == "assam tea"
    assert app.read_rows(entry["file"])[0]["price_text"] == "₹100"
    assert app.read_rows("secret.csv") is None
    assert app.read_rows("../.env") is None


def test_pdf_has_the_product_and_its_link():
    reader = pytest.importorskip("pypdf").PdfReader
    pdf = build_pdf("PJY Org: assam tea", [
        {"site": "Flipkart", "name": "Assam <Gold> Tea", "price_text": "₹100",
         "link": "https://x.test/p?a=1&b=2"}])
    page = reader(BytesIO(pdf)).pages[0]
    assert "Assam <Gold> Tea" in page.extract_text() and "Rs 100" in page.extract_text()
    assert page["/Annots"][0].get_object()["/A"]["/URI"] == "https://x.test/p?a=1&b=2"


def test_only_listed_searches_can_be_deleted(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DATA_DIR", tmp_path)
    (tmp_path / "job_teacher_20261227_100000.csv").write_text("name\nx\n")
    (tmp_path / "secret.csv").write_text("a\n")
    assert not app.delete_file("secret.csv") and (tmp_path / "secret.csv").exists()
    assert app.delete_file("job_teacher_20261227_100000.csv") and not list(tmp_path.glob("job_*"))

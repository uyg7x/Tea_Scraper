from dashboard import app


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

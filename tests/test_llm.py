from ai import llm


def test_key_start_picks_the_provider():
    assert [llm.provider(k) for k in ("gsk_a", "sk-ant-a", "sk-proj-a", "xai-a", "AIzaA")] == \
        ["groq", "anthropic", "openai", "xai", "gemini"]


def test_each_new_provider_reply_is_read(monkeypatch):
    sent = []

    def post(url, headers, body):
        sent.append(url)
        if "anthropic" in url:
            return {"content": [{"type": "text", "text": "https://a.example/1"}]}
        return {"output": [{"type": "web_search_call"}, {"type": "message", "content": [
            {"type": "output_text", "text": "https://a.example/1"}]}]}

    monkeypatch.setattr(llm, "_post", post)
    for key in ("sk-a", "sk-ant-a", "xai-a"):
        assert llm.generate("hi", key) == "https://a.example/1"
        assert llm.web_search("hi", key).startswith("https://a.example/1\n")
    assert len(set(sent)) == 3

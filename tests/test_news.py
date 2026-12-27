from core.news import feed_url, is_news, parse_feed

FEED = b"""<rss><channel>
<item><title>India win the final - The Hindu</title><link>https://news.google.com/a</link>
<pubDate>Sun, 27 Dec 2026 10:00:00 GMT</pubDate><source>The Hindu</source></item>
<item><title>India win the final - NDTV</title><link>https://news.google.com/b</link><source>NDTV</source></item>
<item><title>Bad link</title><link>javascript:alert(1)</link></item>
</channel></rss>"""


def test_search_words_pick_the_feed():
    assert is_news("sports news") and not is_news("sports shoes")
    assert "topic/SPORTS" in feed_url("sports news")
    assert "topic/WORLD" in feed_url("latest international news")
    assert "search?q=cricket" in feed_url("cricket news")
    assert "search" not in feed_url("all news channels")


def test_feed_is_cleaned():
    [item] = parse_feed(FEED)
    assert item["name"] == "India win the final" and item["site"] == "The Hindu"
    assert item["price_text"].startswith("27 Dec 2026")

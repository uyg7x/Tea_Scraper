<img src="assets/logo.png" width="150" alt="Tea Scraper logo">

# Tea Scraper

An AI agent that searches online shops and sends you the products and prices.

1. Opens each shop in a real browser.
2. Reads products with saved CSS selectors.
3. If they fail (new or changed layout), Gemini finds new selectors. Names and prices are always read from the page, never written by the AI.
4. Sends the 5 cheapest per shop by Telegram or email, and saves all to `data/*.csv`.

## Setup (Python 3.12 or 3.13)

```bash
pip install -r requirements.txt
python -m camoufox fetch
cp .env.example .env      # Gemini key (required) and Telegram or email
python agent.py "assam tea" --sites amazon flipkart
```

If a shop asks for cookies or a login, run `python tools/refresh_all.py amazon` once.

## Limits

- Reads the first results page only.
- Shops can block automated visits. A blocked shop is reported as failed.
- The AI can pick the wrong price (for example MRP), so check the link before buying. Delete `data/learned_selectors.json` to make it learn again.
- Check each shop's terms before running it regularly.

## License

MIT, see [LICENSE](LICENSE). By [@uyg7x](https://github.com/uyg7x) and [@pjysupplierr](https://github.com/pjysupplierr).

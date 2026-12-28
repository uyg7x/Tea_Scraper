# PJY Org

An AI agent that searches online shops and sends you the products and prices.

1. Opens each shop in a real browser.
2. Reads products with saved CSS selectors.
3. If they fail (new or changed layout), the AI (Groq, Gemini, OpenAI, Claude or Grok) finds new selectors. Names and prices are always read from the page, never written by the AI.
4. A review agent removes duplicates and unrelated items. It can only remove, never add or change.
5. Sends the 5 cheapest per shop by Telegram or email, and saves all to `data/*.csv`.

## Setup (Python 3.12 or 3.13)

```bash
pip install -r requirements.txt
python -m camoufox fetch
python agent.py           # asks what to search (and your AI API key if not saved)
```

For Telegram or email, copy `.env.example` to `.env` and fill it in. To skip the questions:

```bash
python agent.py "assam tea" --sites amazon flipkart
```

If a shop asks for cookies or a login, run `python tools/refresh_all.py amazon` once.

## AI keys

One key is enough: Groq (`gsk_`), Google Gemini, OpenAI (`sk-`), Anthropic Claude (`sk-ant-`) or xAI Grok (`xai-`). The app sees which one it is from the start of the key. Each provider charges by its own prices, and web search can cost extra.

## Use it without the terminal (Windows)

After setup, double-click `start.bat`. Type what you want in the search box and press **Search**. The first time, paste your API key in the box that appears.

## The six agents

| Agent | Job | Skill file |
|---|---|---|
| Finder | If shops have under 3 results, searches the web for the product's own site | `skills/finder.md` |
| Scraper | Finds products on each shop's page | `skills/scraper.md` |
| Reviewer | Removes duplicates and wrong items | `skills/reviewer.md` |
| Verifier | Marks each result Checked or Check by hand, and suggests one | `skills/verifier.md` |
| Dashboard | Marks new and changed prices, writes a short summary | `skills/dashboard.md` |
| Reminder | Runs searches on a schedule | `skills/reminder.md` |

Edit a skill file to change how that agent behaves.

## Reminders

Set them in the dashboard, or:

```bash
python reminder.py add "assam tea" "daily 09:00"
python reminder.py list
python reminder.py run
```

Reminders run only while the dashboard or `reminder.py run` is open and the computer is on. Use one of the two, not both.

## Price history

The dashboard draws price charts from your saved runs of the same search. "Cheaper" and "dearer" mean compared with prices **you** collected, so more runs give a better picture.

## Start with Windows

With `.venv` active:

```bash
python autostart.py on    # python autostart.py off to undo
```

## Schools, businesses and jobs

Pick the tab in the dashboard and search. Details are read from each organisation's own public pages; empty means the page did not show it. Jobs also come from employers' public job feeds (Greenhouse, Lever); add companies in `ai/job_boards.py`. LinkedIn, Naukri and Unstop are not scraped; the Jobs tab has buttons that open them.

## What every search does
- Reads the site's robots.txt first and skips pages it does not allow.
- Reads up to 3 result pages in each shop, by following the "next" link.
- Writes a run report: pages read, failed and skipped.
- Marks rows that the last run of the same search did not have as "New".
- Puts the date collected on every row and in the PDF.
- Schools and businesses: reads up to 3 contact and about pages on each website.
- Jobs: opens up to 5 job pages from a careers list, and leaves out jobs marked as outside India.
- Shops: opens the 3 cheapest products' own pages to confirm the price.
- Doubtful results are marked "Check by hand". Checks lower mistakes; they cannot remove all.
- Each dashboard tab has its own search, and a saved search can be deleted.

## News

Any search with the word **news** reads Google News instead of shops and needs no AI key: `news`, `sports news`, `international news`, `national news`, `cricket news`.

## Dashboard

```bash
python -m dashboard.app
```

Opens `http://127.0.0.1:8765` with your searches, a filterable table and a link to each product. **View PDF** and **Download PDF** give the whole search as a PDF with clickable links. It runs only on your computer.

## Limits

- Reads the first results page only.
- Shops can block automated visits. A blocked shop is reported as failed.
- The AI can pick the wrong price (for example MRP), so check the link before buying. Delete `data/learned_selectors.json` to make it learn again.
- Check each shop's terms before running it regularly.

## License

MIT, see [LICENSE](LICENSE). By [@uyg7x](https://github.com/uyg7x) and [@pjysupplierr](https://github.com/pjysupplierr).

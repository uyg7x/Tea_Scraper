<p align="center"><img src="media/tea.svg" width="150" alt="A hot cup of tea"></p>

<p align="center"><em>"Make your tea. Let the agents fetch the data."</em></p>

<h1 align="center">PJY Org</h1>

<p align="center">Search once for product prices, news, schools, businesses and jobs.<br>See the results in a dashboard and save them as a PDF.</p>

## Watch the demo

<p align="center"><a href="media/pjy-org-demo.mp4"><img src="media/video-cover.jpg" width="720" alt="Watch the PJY Org demo video"></a></p>

<p align="center">Click the picture to open the video (about 2 minutes). Cover art is an illustration; the screenshots below are from the app.</p>

## How it helps you

| You are | You can |
|---|---|
| A shopper | Compare prices from several shops in one table and watch how they change |
| A news reader | Collect headlines from many outlets, with a link to each story |
| A school supplier | Make a list of schools or businesses with their public contact details |
| A job seeker or placement team | Collect openings and check each one from its link |
| Anyone who shares reports | Download the whole search as a PDF with clickable links |

## Screenshots

**Price history and summary**

![Price chart with product and shop counts](media/dashboard-price-chart.jpg)

**Products, sorted by price, with a source link**

![Product table](media/dashboard-products.jpg)

**News**

![News headlines table](media/dashboard-news.jpg)

## PDF reports

| Products | News |
|---|---|
| ![PDF list of products](media/pdf-products.jpg) | ![PDF list of headlines](media/pdf-news.jpg) |

## How to use it

### 1. Install (once)

You need [Python](https://www.python.org/downloads/) 3.12 or 3.13, [Git](https://git-scm.com/downloads) and one AI API key (news works without a key). In Windows PowerShell:

```powershell
git clone https://github.com/uyg7x/Tea_Scraper.git
cd Tea_Scraper
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m camoufox fetch
```

### 2. Open

Double-click `start.bat`, or run `python -m dashboard.app`. The dashboard opens at `http://127.0.0.1:8765`. It runs only on your computer.

### 3. Add your key

The first time, paste your key in the box. It is saved in `.env` on your computer. Never share that file or show it in a video.

### 4. Search

Pick a tab, type and press **Search**. Most searches take a few minutes.

| Tab | Try |
|---|---|
| Shopping | `Fastrack watch` |
| News | `West Bengal` |
| Schools & business | `CBSE schools in Kolkata` |
| Jobs | `teacher jobs in Kolkata` |

### 5. Check and save

- Rows marked **Check by hand** need a look before you trust them.
- Press **Open** to see the source page.
- Press **View PDF** or **Download PDF**.
- Set a reminder to repeat a search while the dashboard is open.

**Shops searched:** Amazon India, Flipkart, Meesho, Snapdeal, Robu.in, Alibaba, eBay, Newegg, Walmart and Temu. Some may block or skip a search.

## Use it properly

- Follow each website's terms.
- Do not use collected contacts for spam.
- Check prices, dates and jobs at the source before you act. Never pay money for a job offer.

## How a shop search works

1. Opens each shop in a real browser.
2. Reads products with saved CSS selectors.
3. If they fail (new or changed layout), the AI (Groq, Gemini, OpenAI, Claude or Grok) finds new selectors. Names and prices are always read from the page, never written by the AI.
4. A review agent removes duplicates and unrelated items. It can only remove, never add or change.
5. Sends the 5 cheapest per shop by Telegram or email, and saves all to `data/*.csv`.

## Terminal use

```bash
python agent.py "assam tea" --sites amazon flipkart
```

For Telegram or email, copy `.env.example` to `.env` and fill it in. If a shop asks for cookies or a login, run `python tools/refresh_all.py amazon` once.

## AI keys

One key is enough: Groq (`gsk_`), Google Gemini, OpenAI (`sk-`), Anthropic Claude (`sk-ant-`) or xAI Grok (`xai-`). The app sees which one it is from the start of the key. Each provider charges by its own prices, and web search can cost extra.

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

## Limits

- Reads at most 3 result pages per shop, so it can miss items.
- Shops can block automated visits. A blocked shop is reported as failed.
- The AI can pick the wrong price (for example MRP), so check the link before buying. Delete `data/learned_selectors.json` to make it learn again.
- Check each shop's terms before running it regularly.

## License

MIT, see [LICENSE](LICENSE). By [@uyg7x](https://github.com/uyg7x) and [@pjysupplierr](https://github.com/pjysupplierr).

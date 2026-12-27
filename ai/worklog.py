"""A short record of what each agent did in one run, shown in the dashboard."""


def shop_work(results: dict, names: dict) -> dict:
    scraper, reviewer = [], []
    for site, (products, status) in results.items():
        how, _, review = status.partition("; ")
        if products:
            scraper.append(f"{names[site]}: {len(products)} products kept ({how})")
            reviewer.append(f"{names[site]}: {review or 'checked'}")
        else:
            scraper.append(f"{names[site]}: failed, {status}")
    web = results.get("web")
    finder = [f"{len(web[0])} products: {web[1].partition('; ')[0]}"] if web else ["Not needed, the shops had results"]
    return {"finder": finder, "scraper": scraper, "reviewer": reviewer}


def news_work(items: list) -> dict:
    outlets = len({i["site"] for i in items})
    return {"scraper": [f"Read {len(items)} headlines from {outlets} outlets (Google News)"],
            "reviewer": ["Removed repeated headlines and unsafe links"]}

"""Open a shop page in a real browser and return its HTML."""
import asyncio
import logging
import warnings

from core import robots, runlog
from utils.profile_manager import has_profile, profile_path
from utils.url_utils import is_challenge_html

logger = logging.getLogger(__name__)

# Library notices that only clutter the screen.
warnings.filterwarnings("ignore", message="Camoufox is now")
warnings.filterwarnings("ignore", message="Canvas and WebGL")


async def fetch_page(url: str, site_key: str) -> str | None:
    """Open one page, if the website allows it, and write down how it went."""
    if not await asyncio.to_thread(robots.allowed, url):
        runlog.note(url, "not allowed")
        raise robots.NotAllowed("robots.txt of this site does not allow this page")
    try:
        html = await _open(url, site_key)
    except Exception:
        runlog.note(url, "failed")
        raise
    runlog.note(url, "read" if html and not is_challenge_html(html) else "failed")
    return html


async def _open(url: str, site_key: str) -> str | None:
    from camoufox.async_api import AsyncCamoufox

    options = {"headless": True, "humanize": True, "geoip": True}
    if has_profile(site_key):  # cookies saved by tools/refresh_all.py
        options["persistent_context"] = True
        options["user_data_dir"] = str(profile_path(site_key))

    async with AsyncCamoufox(**options) as browser:
        page = await browser.new_page()
        response = await page.goto(url, wait_until="domcontentloaded", timeout=45000)
        if response and response.status >= 400:
            logger.warning(f"[{site_key}] HTTP {response.status}")
            return None
        try:
            for _ in range(4):  # scroll so lazy-loaded products appear
                await page.mouse.wheel(0, 900)
                await page.wait_for_timeout(800)
        except Exception:  # the shop moved to another page while scrolling
            await page.wait_for_load_state("domcontentloaded")
            await page.wait_for_timeout(2000)
        return await page.content()

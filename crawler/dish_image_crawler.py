import asyncio
# pyrefly: ignore [missing-import]
import aiohttp
import logging
from typing import List

from utils.logger import get_logger
from utils.helpers import extract_image_urls, ensure_dir
from utils.config import get_config

logger = get_logger("dish_image_crawler")

class DishImageCrawler:
    """Crawl a restaurant's Foody page to extract dish image URLs.

    The crawler respects the configuration values:
    - `crawler.dish_image_section_selector`: CSS selector for dish images.
    - `crawler.max_dish_images`: Maximum number of dish images to collect.
    - `crawler.dish_request_delay_seconds`: Politeness delay between requests.
    """

    def __init__(self, session: aiohttp.ClientSession, config: dict | None = None):
        self.session = session
        self.config = config or get_config()["crawler"]
        self.selector = self.config.get("dish_image_section_selector", ".menu-gallery img")
        self.max_images = int(self.config.get("max_dish_images", 3))
        self.delay = float(self.config.get("dish_request_delay_seconds", 1))
        self.logger = logger

    async def fetch_html(self, url: str) -> str | None:
        """Download the raw HTML of a page, returning None on failure."""
        try:
            async with self.session.get(url, timeout=15) as response:
                if response.status != 200:
                    self.logger.warning(f"Dish page request failed {url} – status {response.status}")
                    return None
                return await response.text()
        except Exception as e:
            self.logger.error(f"Exception while fetching dish page {url}: {e}")
            return None

    async def get_dish_image_urls(self, restaurant_url: str) -> List[str]:
        """Return a list of dish image URLs for a given restaurant page URL."""
        html = await self.fetch_html(restaurant_url)
        if not html:
            return []
        urls = extract_image_urls(html, self.selector, self.max_images)
        # Ensure we have absolute URLs – Foody often uses relative paths
        if urls and not urls[0].startswith("http"):
            base = self.config.get("base_url", "https://www.foody.vn")
            urls = [base + ("" if u.startswith("/") else "/") + u for u in urls]
        # Respect polite delay before returning
        await asyncio.sleep(self.delay)
        return urls

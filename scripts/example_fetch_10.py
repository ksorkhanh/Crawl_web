
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import sys
from pathlib import Path
import os

sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.dish_image_crawler import DishImageCrawler
from utils.config import get_config
from utils.helpers import save_json, ensure_dir
from utils.logger import get_logger, setup_logger

setup_logger()
logger = get_logger("example_fetch")

SEARCH_URL = "https://www.foody.vn/da-nang/o-dau"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0 Safari/537.36"
    )
}


async def fetch_restaurant_links(session, limit=10):

    try:
        async with session.get(
            SEARCH_URL,
            headers=HEADERS,
            timeout=30
        ) as resp:

            logger.info(f"Status: {resp.status}")

            html = await resp.text()

            print(html[:3000])

            soup = BeautifulSoup(html, "html.parser")

            links = []
            seen = set()

            for a in soup.find_all("a", href=True):

                href = a["href"]

                full_url = urljoin(
                    "https://www.foody.vn",
                    href
                )

                # lọc link nhà hàng
                if (
                    "/da-nang/" in full_url
                    and "/dia-diem/" not in full_url
                    and full_url.count("/") > 3
                ):

                    if full_url not in seen:
                        seen.add(full_url)
                        links.append(full_url)

                        logger.info(f"Found: {full_url}")

                if len(links) >= limit:
                    break

            return links

    except Exception as e:
        logger.exception(e)
        return []


async def main():

    cfg = get_config()

    async with aiohttp.ClientSession() as session:

        restaurant_urls = await fetch_restaurant_links(
            session,
            limit=10
        )

        logger.info(
            f"Found {len(restaurant_urls)} restaurants"
        )

        if not restaurant_urls:
            logger.warning("No restaurant URLs found")
            return

        crawler = DishImageCrawler(session, cfg)

        results = []

        for url in restaurant_urls:

            logger.info(f"Crawling: {url}")

            try:
                dish_urls = await crawler.get_dish_image_urls(url)

                results.append({
                    "restaurant_url": url,
                    "dish_image_urls": dish_urls
                })

            except Exception as e:
                logger.exception(e)

        out_dir = os.path.join(
            os.getcwd(),
            "example_output"
        )

        ensure_dir(out_dir)

        output_file = os.path.join(
            out_dir,
            "restaurants_10.json"
        )

        save_json(results, output_file)

        logger.info(f"Saved to {output_file}")


if __name__ == "__main__":
    asyncio.run(main())

"""
Foody.vn Crawler using Playwright.
Crawls restaurant data from Foody.vn for Da Nang area.

Usage:
    python -m crawler.foody_crawler

Note: This crawler is for educational/demo purposes only.
      Foody.vn may block automated requests.
      Use fallback_generator.py if crawling fails.
"""

import asyncio
import re
import sys
from pathlib import Path
# pyrefly: ignore [missing-import]
from playwright.async_api import async_playwright

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger, get_logger  # noqa: E402
from utils.config import get_config, get_raw_dir  # noqa: E402
from utils.helpers import ensure_dir, save_json  # noqa: E402

# Setup logger
setup_logger()
logger = get_logger("crawler")


class FoodyCrawler:
    """
    Crawl restaurant data from Foody.vn using Playwright.
    
    Strategy:
    1. Navigate to Foody.vn Da Nang restaurant listing
    2. Intercept internal API responses (JSON)
    3. Scroll to trigger lazy loading
    4. Parse and save restaurant data
    """
    
    # Foody internal API endpoints
    BASE_URL = "https://www.foody.vn"
    LISTING_URL = "https://www.foody.vn/da-nang/an-uong"
    
    def __init__(self, config=None):
        self.config = config or get_config()
        self.restaurants = []
        self.max_restaurants = self.config["crawler"]["max_restaurants"]
        self.delay = self.config["crawler"]["delay_seconds"]
        self.output_dir = get_raw_dir()
        ensure_dir(self.output_dir)
    
    async def crawl(self):
        """Main crawl function."""
        logger.info(f"Starting Foody.vn crawler for Da Nang...")
        logger.info(f"Target: {self.max_restaurants} restaurants")
        
        async with async_playwright() as p:
            # Launch browser
            browser = await p.chromium.launch(
                headless=self.config["crawler"]["headless"]
            )
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1920, "height": 1080}
            )
            page = await context.new_page()
            
            # Intercept API responses
            captured_data = []
            
            async def handle_response(response):
                """Capture restaurant data from API responses or any JSON payloads."""
                url = response.url
                # Determine if response is JSON based on Content-Type header
                try:
                    content_type = response.headers.get('content-type', '')
                except Exception:
                    content_type = ''
                is_json = 'application/json' in content_type.lower()
                if ("__get" in url or is_json) and response.status == 200:
                    try:
                        data = await response.json()
                        captured_data.append({
                            "url": url,
                            "data": data
                        })
                    except Exception:
                        pass
            
            page.on("response", handle_response)
            
            try:
                # Navigate to listing page
                logger.info(f"Navigating to {self.LISTING_URL}")
                await page.goto(self.LISTING_URL, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(3)
                
                # Scroll to load more restaurants
                scroll_count = 0
                max_scrolls = self.max_restaurants // 12 + 5  # ~12 per page load
                
                while scroll_count < max_scrolls:
                    # Scroll down
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await asyncio.sleep(self.delay)
                    
                    # Check for "load more" button
                    load_more = page.locator(".btn-load-more, .load-more-btn, [class*='load-more']")
                    if await load_more.count() > 0:
                        try:
                            await load_more.first.click()
                            await asyncio.sleep(self.delay)
                        except Exception:
                            pass
                    
                    scroll_count += 1
                    logger.info(f"Scroll {scroll_count}/{max_scrolls} - Captured {len(captured_data)} API responses")
                
                # Also try to scrape from HTML directly
                await self._scrape_html(page)
                
                # Parse captured API data
                self._parse_api_data(captured_data)
                
            except Exception as e:
                logger.error(f"Crawling error: {e}")
            finally:
                await browser.close()
        
        # Save results
        if self.restaurants:
            output_file = self.output_dir / "foody_raw.json"
            save_json(self.restaurants, output_file)
            logger.info(f"Saved {len(self.restaurants)} restaurants to {output_file}")
        else:
            logger.warning("No restaurants captured. Try using fallback_generator.py instead.")
        
        return self.restaurants
    
    async def _scrape_html(self, page):
        """Fallback: scrape restaurant data from HTML elements."""
        logger.info("Attempting HTML scraping as backup...")
        
        # Common selectors on Foody.vn
        selectors = [
            ".list-restaurant .ldc-item",
            ".content-restaurant-list .item",
            "[class*='restaurant-item']",
            ".microsite-point-list-content .item"
        ]
        
        for selector in selectors:
            items = page.locator(selector)
            count = await items.count()
            
            if count > 0:
                logger.info(f"Found {count} items with selector: {selector}")
                
                for i in range(min(count, self.max_restaurants)):
                    try:
                        item = items.nth(i)
                        
                        # Extract basic info
                        name_el = item.locator("h2, .item-name, .name, [class*='name']").first
                        addr_el = item.locator(".address, .item-address, [class*='address']").first
                        img_el = item.locator("img").first
                        rating_el = item.locator(".point, .rating, [class*='rating']").first
                        
                        name = await name_el.text_content() if await name_el.count() > 0 else ""
                        address = await addr_el.text_content() if await addr_el.count() > 0 else ""
                        # Robust image extraction: src, data-src, srcset fallback
                        img_url = ""
                        if await img_el.count() > 0:
                            src = await img_el.get_attribute('src')
                            if src:
                                img_url = src
                            else:
                                data_src = await img_el.get_attribute('data-src')
                                if data_src:
                                    img_url = data_src
                                else:
                                    srcset = await img_el.get_attribute('srcset')
                                    if srcset:
                                        img_url = srcset.split(',')[0].split()[0]
                        rating = await rating_el.text_content() if await rating_el.count() > 0 else "0"
                        
                        # Capture detail page URL (first anchor inside item)
                        link_el = item.locator('a').first
                        detail_url = ''
                        if await link_el.count() > 0:
                            href = await link_el.get_attribute('href')
                            if href:
                                if href.startswith('http'):
                                    detail_url = href
                                else:
                                    detail_url = self.BASE_URL + href
                        
                        if name and name.strip():
                            self.restaurants.append({
                                "name": name.strip(),
                                "address": address.strip() if address else "",
                                "image_url": img_url or "",
                                "rating": self._parse_rating(rating),
                                "detail_url": detail_url,
                                "source": "html_scrape"
                            })
                    except Exception as e:
                        logger.debug(f"Error parsing item {i}: {e}")
                        continue
                
                break  # Found working selector
    
    def _parse_api_data(self, captured_data):
        """Parse restaurant data from captured API responses."""
        for capture in captured_data:
            data = capture.get("data", {})
            
            # Try different response structures
            items = []
            if isinstance(data, list):
                items = data
            elif isinstance(data, dict):
                # Common keys in Foody API responses
                for key in ["Items", "items", "data", "Data", "searchItems", "restaurants"]:
                    if key in data and isinstance(data[key], list):
                        items = data[key]
                        break
            
            for item in items:
                if not isinstance(item, dict):
                    continue
                
                restaurant = self._extract_restaurant(item)
                if restaurant and restaurant.get("name"):
                    # Avoid duplicates
                    existing_names = {r["name"] for r in self.restaurants}
                    if restaurant["name"] not in existing_names:
                        self.restaurants.append(restaurant)
        
        logger.info(f"Parsed {len(self.restaurants)} unique restaurants from API data")
    
    def _extract_restaurant(self, item):
        """Extract restaurant fields from an API response item."""
        # Foody API uses various field names
        name_keys = ["Name", "name", "RestaurantName", "DisplayName"]
        addr_keys = ["Address", "address", "Street"]
        rating_keys = ["AvgRating", "Rating", "rating", "TotalReview", "AvgRatingText"]
        img_keys = ["PhotoUrl", "Photo", "MainPhoto", "PictureUrl", "photoUrl"]
        
        restaurant = {"source": "api"}
        
        for key in name_keys:
            if key in item:
                restaurant["name"] = str(item[key]).strip()
                break
        
        for key in addr_keys:
            if key in item:
                restaurant["address"] = str(item[key]).strip()
                break
        
        for key in rating_keys:
            if key in item:
                restaurant["rating"] = self._parse_rating(item[key])
                break
        
        for key in img_keys:
            if key in item:
                restaurant["image_url"] = str(item[key])
                break
        
        # Additional fields
        restaurant["foody_id"] = item.get("Id", item.get("id", ""))
        restaurant["category"] = item.get("CategoryName", item.get("Category", ""))
        restaurant["district"] = item.get("District", item.get("DistrictName", ""))
        restaurant["lat"] = item.get("Latitude", item.get("Lat", None))
        restaurant["lng"] = item.get("Longitude", item.get("Lng", None))
        restaurant["review_count"] = item.get("TotalReview", item.get("ReviewCount", 0))
        restaurant["price_range"] = item.get("PriceRange", "")
        
        return restaurant
    
    @staticmethod
    def _parse_rating(value):
        """Parse rating value to float."""
        if isinstance(value, (int, float)):
            return float(value)
        try:
            # Extract number from string like "8.5" or "8.5/10"
            match = re.search(r'(\d+\.?\d*)', str(value))
            if match:
                return float(match.group(1))
        except (ValueError, TypeError):
            pass
        return 0.0


async def main():
    """Run the crawler."""
    crawler = FoodyCrawler()
    restaurants = await crawler.crawl()
    print(f"\nTotal restaurants crawled: {len(restaurants)}")
    return restaurants


if __name__ == "__main__":
    asyncio.run(main())

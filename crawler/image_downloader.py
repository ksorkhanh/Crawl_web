"""
Image Downloader.
Downloads restaurant images from URLs to local dataset directory.
"""

import os
import asyncio
# pyrefly: ignore [missing-import]
import aiohttp
from pathlib import Path
import sys
from io import BytesIO
from PIL import Image

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger, get_logger
from utils.config import get_images_dir, get_config
from utils.helpers import ensure_dir

setup_logger()
logger = get_logger("image_downloader")


class ImageDownloader:
    """Downloads images asynchronously and resizes them."""
    
    def __init__(self, max_concurrent=10):
        self.config = get_config()
        self.images_dir = get_images_dir()
        self.max_size = self.config["dataset"].get("image_max_size", 512)
        self.semaphore = asyncio.Semaphore(max_concurrent)
        ensure_dir(self.images_dir)
        
    async def process_image(self, url, restaurant_id, image_index, subfolder: str | None = None):
        """Download and resize a single image with local URL caching.
        The filename now includes a short hash of the URL to prevent overwriting
        when different URLs resolve to the same image name.
        """
        import hashlib
        import shutil
        import aiohttp
        async with self.semaphore:
            # Setup output path (optional subfolder for dishes)
            rest_dir = Path(self.images_dir) / restaurant_id
            if subfolder:
                rest_dir = rest_dir / subfolder
            ensure_dir(rest_dir)
            # Create unique filename using index and URL hash
            url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()[:6]
            output_path = rest_dir / f"img_{image_index:03d}_{url_hash}.jpg"

            if output_path.exists():
                logger.debug(f"Skip existing: {output_path.name}")
                return str(output_path)

            # Local cache path to avoid redundant downloads
            cache_dir = Path(self.images_dir) / ".cache"
            ensure_dir(cache_dir)
            cache_path = cache_dir / f"{url_hash}.jpg"

            # If cached, copy it directly
            if cache_path.exists():
                try:
                    shutil.copy(cache_path, output_path)
                    logger.debug(f"Loaded from cache: {url_hash}")
                    return str(output_path)
                except Exception as e:
                    logger.warning(f"Failed to copy from cache: {e}")

            try:
                # Need custom headers to avoid some basic blocks
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
                async with aiohttp.ClientSession(headers=headers) as session:
                    async with session.get(url, timeout=15) as response:
                        if response.status != 200:
                            logger.warning(f"Failed to download {url} - Status: {response.status}")
                            return None
                        content = await response.read()
                        # Process image
                        try:
                            img = Image.open(BytesIO(content))
                            if img.mode != 'RGB':
                                img = img.convert('RGB')
                            img.thumbnail((self.max_size, self.max_size), Image.Resampling.LANCZOS)
                            # Save to cache and destination
                            img.save(cache_path, "JPEG", quality=85)
                            shutil.copy(cache_path, output_path)
                            logger.debug(f"Saved {output_path.name} (and cached)")
                            return str(output_path)
                        except Exception as e:
                            logger.error(f"Image processing error for {url}: {e}")
                            return None
            except Exception as e:
                logger.error(f"Download error for {url}: {e}")
                return None


    async def download_all(self, restaurants):
        """Download images for all restaurants, including dish images.
        Dish images are stored under a "dishes" subfolder for each restaurant.
        Duplicate URLs across restaurants are ignored thanks to the cache.
        """
        logger.info(f"Starting image download for {len(restaurants)} restaurants...")

        tasks = []
        for rest in restaurants:
            rest_id = rest.get("restaurant_id")
            if not rest_id:
                continue

            # Gather main image URLs
            main_urls = []
            if rest.get("image_url"):
                main_urls.append(rest["image_url"])
            if rest.get("additional_images"):
                main_urls.extend(rest["additional_images"])
            # Limit images per restaurant
            main_urls = main_urls[:self.config["dataset"].get("max_images_per_restaurant", 5)]

            for i, url in enumerate(main_urls):
                tasks.append(self.process_image(url, rest_id, i + 1))

            # Gather dish image URLs if present
            dish_urls = rest.get("dish_image_urls") or []
            # Remove duplicates within this restaurant
            dish_urls = list(dict.fromkeys(dish_urls))
            for i, url in enumerate(dish_urls):
                # Store dish images in a subfolder "dishes"
                tasks.append(self.process_image(url, rest_id, i + 1, subfolder="dishes"))

        results = await asyncio.gather(*tasks)
        successful = [r for r in results if r]
        logger.info(f"Download complete: {len(successful)} images saved successfully.")
        return successful


if __name__ == "__main__":
    from utils.helpers import load_json
    from utils.config import get_raw_dir
    import os
    
    raw_dir = get_raw_dir()
    file_path = raw_dir / "fallback_restaurants.json"
    
    if file_path.exists():
        data = load_json(file_path)
        downloader = ImageDownloader()
        asyncio.run(downloader.download_all(data))
    else:
        print("No raw data found. Run fallback_generator.py first.")

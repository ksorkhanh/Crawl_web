"""
Script to run data generation/crawling, download images, and process the dataset.
"""

import sys
import asyncio
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from crawler.fallback_generator import generate_data
from crawler.image_downloader import ImageDownloader
from preprocessing.data_pipeline import DataPipeline
from utils.logger import setup_logger, get_logger
from utils.config import get_config

setup_logger()
logger = get_logger("run_crawler")

async def main():
    logger.info("=== STEP 1: Generating Data ===")
    config = get_config()
    max_rest = config["crawler"].get("max_restaurants", 1000)
    restaurants = generate_data(num_restaurants=max_rest)
    
    logger.info("\n=== STEP 2: Downloading Images ===")
    downloader = ImageDownloader(max_concurrent=10)
    await downloader.download_all(restaurants)
    
    logger.info("\n=== STEP 3: Running Preprocessing Pipeline ===")
    pipeline = DataPipeline()
    pipeline.run()
    
    logger.info("\n=== STEP 4: Generating Embeddings ===")
    from scripts.run_embedding import main as run_embedding_main
    run_embedding_main()
    
    logger.info("\n=== DONE ===")
    
if __name__ == "__main__":
    asyncio.run(main())

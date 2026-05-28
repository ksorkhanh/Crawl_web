"""
Data cleaning and preprocessing pipeline.
"""

import pandas as pd
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger, get_logger
from utils.config import get_raw_dir, get_processed_dir, get_images_dir
from utils.helpers import ensure_dir, save_json, load_json, generate_restaurant_id

setup_logger()
logger = get_logger("preprocessing")


class DataPipeline:
    def __init__(self):
        self.raw_dir = get_raw_dir()
        self.processed_dir = get_processed_dir()
        self.images_dir = get_images_dir()
        ensure_dir(self.processed_dir)
        
    def run(self):
        logger.info("Starting data preprocessing pipeline...")
        
        # 1. Find raw data
        raw_files = list(self.raw_dir.glob("*.json"))
        if not raw_files:
            logger.error("No raw data found.")
            return False
            
        # Prioritize fallback data if foody crawler data is empty or missing
        foody_file = self.raw_dir / "foody_raw.json"
        fallback_file = self.raw_dir / "fallback_restaurants.json"
        
        data = []
        if foody_file.exists():
            foody_data = load_json(foody_file)
            if foody_data:
                logger.info(f"Loaded {len(foody_data)} restaurants from Foody crawler")
                data.extend(foody_data)
                
        if fallback_file.exists() and not data:
            fallback_data = load_json(fallback_file)
            logger.info(f"Loaded {len(fallback_data)} restaurants from fallback generator")
            data.extend(fallback_data)
            
        if not data:
            logger.error("No valid data found in raw files.")
            return False
            
        # 2. Clean and format data
        cleaned_data = []
        seen_ids = set()
        
        for item in data:
            name = item.get("name", "").strip()
            address = item.get("address", "").strip()
            
            if not name:
                continue
                
            rest_id = item.get("restaurant_id")
            if not rest_id:
                rest_id = generate_restaurant_id(name, address)
                
            if rest_id in seen_ids:
                continue
            seen_ids.add(rest_id)
            
            # Check local images
            rest_images_dir = self.images_dir / rest_id
            image_paths = []
            if rest_images_dir.exists():
                for img_file in rest_images_dir.glob("*.jpg"):
                    # Store relative path from images_dir
                    rel_path = f"{rest_id}/{img_file.name}"
                    image_paths.append(rel_path)
            
            # If no local images, keep the URL so the app can show it, but warn that CLIP won't be able to encode it unless downloaded.
            # We assume image downloader has been run.
            
            cleaned_item = {
                "restaurant_id": rest_id,
                "name": name,
                "address": address,
                "district": item.get("district", "Đà Nẵng"),
                "category": item.get("category", "Quán ăn"),
                "description": item.get("description", f"{item.get('category', 'Quán ăn')} tại {address}"),
                "rating": float(item.get("rating", 0)),
                "review_count": int(item.get("review_count", 0)),
                "price_range": item.get("price_range", "Đang cập nhật"),
                "image_paths": image_paths,
                # Fallback url if no local image
                "fallback_image_url": item.get("image_url", "")
            }
            
            cleaned_data.append(cleaned_item)
            
        # 3. Save to processed
        df = pd.DataFrame(cleaned_data)
        
        csv_path = self.processed_dir / "restaurants.csv"
        json_path = self.processed_dir / "restaurants.json"
        raw_full_csv_path = self.processed_dir / "restaurants_raw_full.csv"
        
        df.to_csv(csv_path, index=False, encoding='utf-8')
        save_json(cleaned_data, json_path)
        
        # Save raw data with all attributes to a separate CSV
        df_raw = pd.DataFrame(data)
        try:
            df_raw.to_csv(raw_full_csv_path, index=False, encoding='utf-8-sig')
            logger.info(f"Saved to {csv_path}, {json_path}, and {raw_full_csv_path}")
        except PermissionError:
            logger.warning(f"Permission denied for {raw_full_csv_path}. Please close it if it's open in Excel.")
            logger.info(f"Saved to {csv_path} and {json_path} (raw_full_csv skipped)")
        
        return True

if __name__ == "__main__":
    pipeline = DataPipeline()
    pipeline.run()

"""
Script to generate CLIP embeddings for the processed dataset.
Saves individual image embeddings to allow matching specific food images.
"""

import sys
import numpy as np
import pandas as pd
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.clip_encoder import CLIPEncoder
from utils.logger import setup_logger, get_logger
from utils.config import get_processed_dir, get_images_dir, get_embeddings_dir, get_config
from utils.helpers import ensure_dir, load_json, save_json

setup_logger()
logger = get_logger("run_embedding")


def main():
    logger.info("=== Starting Embedding Pipeline ===")
    
    processed_dir = get_processed_dir()
    json_path = processed_dir / "restaurants.json"
    
    if not json_path.exists():
        logger.error(f"Processed dataset not found at {json_path}. Run crawler first.")
        return
        
    data = load_json(json_path)
    logger.info(f"Loaded {len(data)} restaurants.")
    
    encoder = CLIPEncoder()
    images_dir = get_images_dir()
    embeddings_dir = get_embeddings_dir()
    ensure_dir(embeddings_dir)
    
    config = get_config()
    batch_size = config["clip"].get("batch_size", 32)
    
    text_embeddings_list = []
    image_embeddings_list = []
    image_metadata = []
    metadata = []
    
    logger.info("Processing texts and images...")
    
    image_index_counter = 0
    for i in range(0, len(data), batch_size):
        batch = data[i:i+batch_size]
        logger.info(f"Processing batch {i//batch_size + 1}/{(len(data)-1)//batch_size + 1}")
        
        batch_texts = []
        batch_image_paths_for_all = []
        
        for item in batch:
            # 1. Prepare Text (Prompt Ensembling for CLIP)
            text = f"Một bức ảnh về {item['category']} tại quán {item['name']}. " \
                   f"Món ăn đặc trưng: {item['description']}. " \
                   f"Đặc sản ẩm thực Việt Nam tại {item['district']} Đà Nẵng."
            batch_texts.append(text)
            
            # 2. Prepare Images
            rest_image_paths = []
            for rel_path in item.get('image_paths', []):
                full_path = images_dir / rel_path
                if full_path.exists():
                    rest_image_paths.append(str(full_path))
                    
            batch_image_paths_for_all.extend(rest_image_paths)
            
            restaurant_index = len(metadata)
            metadata.append({
                "restaurant_id": item["restaurant_id"],
                "index": restaurant_index
            })
            
            # Save metadata for each image of this restaurant
            for rel_path in item.get('image_paths', []):
                full_path = images_dir / rel_path
                if full_path.exists():
                    image_metadata.append({
                        "restaurant_id": item["restaurant_id"],
                        "restaurant_index": restaurant_index,
                        "image_path": rel_path,
                        "image_index": image_index_counter
                    })
                    image_index_counter += 1
            
        # Encode Texts
        text_feats = encoder.encode_text(batch_texts)
        text_embeddings_list.append(text_feats)
        
        # Encode Images
        if batch_image_paths_for_all:
            all_img_feats = encoder.encode_image_paths(batch_image_paths_for_all)
            image_embeddings_list.append(all_img_feats)
                
    # Combine all batches
    text_embeddings_full = np.vstack(text_embeddings_list)
    
    if image_embeddings_list:
        image_embeddings_full = np.vstack(image_embeddings_list)
    else:
        image_embeddings_full = np.zeros((0, 512))
    
    # Save embeddings
    text_file = embeddings_dir / config["embeddings"]["text_file"]
    image_file = embeddings_dir / config["embeddings"]["image_file"]
    meta_file = embeddings_dir / config["embeddings"]["metadata_file"]
    image_meta_file = embeddings_dir / "image_metadata.json"
    
    np.save(text_file, text_embeddings_full)
    np.save(image_file, image_embeddings_full)
    save_json(metadata, meta_file)
    save_json(image_metadata, image_meta_file)
    
    logger.info(f"Saved text embeddings to {text_file} shape={text_embeddings_full.shape}")
    logger.info(f"Saved image embeddings to {image_file} shape={image_embeddings_full.shape}")
    logger.info(f"Saved restaurant metadata to {meta_file}")
    logger.info(f"Saved image metadata to {image_meta_file}")
    logger.info("=== DONE ===")

if __name__ == "__main__":
    main()

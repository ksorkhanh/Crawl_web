"""
Search Engine for multimodal similarity search using CLIP embeddings.
Supports matching specific food images instead of static storefronts.
"""

import numpy as np
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.clip_encoder import CLIPEncoder
from utils.logger import setup_logger, get_logger
from utils.config import get_embeddings_dir, get_processed_dir, get_config
from utils.helpers import load_json

setup_logger()
logger = get_logger("search_engine")


class SearchEngine:
    def __init__(self):
        self.config = get_config()
        self.embeddings_dir = get_embeddings_dir()
        self.processed_dir = get_processed_dir()
        self.top_k = self.config["search"].get("top_k", 10)
        
        self.encoder = CLIPEncoder()
        
        # Load database
        self._load_database()
        
    def _load_database(self):
        """Load embeddings and metadata into memory."""
        logger.info("Loading search database...")
        
        text_file = self.embeddings_dir / self.config["embeddings"]["text_file"]
        image_file = self.embeddings_dir / self.config["embeddings"]["image_file"]
        meta_file = self.embeddings_dir / self.config["embeddings"]["metadata_file"]
        image_meta_file = self.embeddings_dir / "image_metadata.json"
        json_file = self.processed_dir / "restaurants.json"
        
        if not all(p.exists() for p in [text_file, image_file, meta_file, json_file]):
            logger.error("Missing database files. Run embedding script first.")
            self.ready = False
            return
            
        self.text_embeddings = np.load(text_file)
        self.image_embeddings = np.load(image_file)
        self.metadata = load_json(meta_file)
        self.image_metadata = load_json(image_meta_file) if image_meta_file.exists() else []
        
        # Load full restaurant data for easy retrieval
        restaurants_raw = load_json(json_file)
        self.restaurants_map = {r["restaurant_id"]: r for r in restaurants_raw}
        
        self.ready = True
        logger.info(f"Database loaded successfully. {len(self.metadata)} restaurants, {len(self.image_metadata)} images.")

    def search_by_text(self, query: str, top_k: int = None) -> list:
        """
        Search for restaurants using a text query.
        """
        if not self.ready:
            return []
            
        k = top_k or self.top_k
        
        # 1. Encode query
        query_vec = self.encoder.encode_text([query]) # Shape (1, 512)
        
        # 2. Compute similarity against text embeddings
        text_sim = np.dot(self.text_embeddings, query_vec.T).squeeze()
        
        # 3. Compute similarity against individual image embeddings
        image_sim = np.zeros(len(self.metadata))
        best_image_paths = {}
        
        if len(self.image_embeddings) > 0:
            image_sim_all = np.dot(self.image_embeddings, query_vec.T).squeeze()
            
            # Max-pooling: Find the best matching image for each restaurant
            for img_meta in self.image_metadata:
                rest_idx = img_meta["restaurant_index"]
                img_idx = img_meta["image_index"]
                score = image_sim_all[img_idx]
                
                if score > image_sim[rest_idx]:
                    image_sim[rest_idx] = score
                    best_image_paths[img_meta["restaurant_id"]] = img_meta["image_path"]
        
        # Combined score (weighted average: Text 70%, Image 30%)
        final_scores = 0.7 * text_sim + 0.3 * image_sim
        
        return self._get_top_results(final_scores, best_image_paths, k)

    def search_by_image(self, image, top_k: int = None) -> list:
        """
        Search for restaurants using an uploaded image.
        """
        if not self.ready:
            return []
            
        k = top_k or self.top_k
        
        # 1. Encode image
        query_vec = self.encoder.encode_single_image(image)
        
        # 2. Compute similarity
        text_sim = np.dot(self.text_embeddings, query_vec.T).squeeze()
        
        image_sim = np.zeros(len(self.metadata))
        best_image_paths = {}
        
        if len(self.image_embeddings) > 0:
            image_sim_all = np.dot(self.image_embeddings, query_vec.T).squeeze()
            
            # Max-pooling
            for img_meta in self.image_metadata:
                rest_idx = img_meta["restaurant_index"]
                img_idx = img_meta["image_index"]
                score = image_sim_all[img_idx]
                
                if score > image_sim[rest_idx]:
                    image_sim[rest_idx] = score
                    best_image_paths[img_meta["restaurant_id"]] = img_meta["image_path"]
        
        # For image query, image similarity is highly relevant (Image 85%, Text 15%)
        final_scores = 0.15 * text_sim + 0.85 * image_sim
        
        return self._get_top_results(final_scores, best_image_paths, k)
        
    def _get_top_results(self, scores: np.ndarray, best_image_paths: dict, k: int) -> list:
        """Helper to get top k items sorted by score."""
        top_indices = np.argsort(scores)[::-1][:k]
        
        results = []
        for idx in top_indices:
            meta = self.metadata[idx]
            rest_id = meta["restaurant_id"]
            rest_data = self.restaurants_map.get(rest_id)
            
            if rest_data:
                rest_data_copy = rest_data.copy()
                rest_data_copy["score"] = float(scores[idx])
                # Inject the path of the specific matched image
                rest_data_copy["matched_image_path"] = best_image_paths.get(rest_id)
                results.append(rest_data_copy)
                
        return results

if __name__ == "__main__":
    engine = SearchEngine()
    if engine.ready:
        res = engine.search_by_text("quán cafe view đẹp", top_k=3)
        for r in res:
            logger.info(f"{r['name']} - Score: {r['score']:.4f} - Image: {r.get('matched_image_path')}")

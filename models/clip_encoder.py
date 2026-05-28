"""
CLIP Model Wrapper for generating text and image embeddings.
"""

import torch
import clip
from PIL import Image
import numpy as np
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger, get_logger  # noqa: E402
from utils.config import get_config  # noqa: E402

setup_logger()
logger = get_logger("clip_encoder")


class CLIPEncoder:
    def __init__(self):
        self.config = get_config()
        self.model_name = self.config["clip"].get("model_name", "ViT-B/32")
        
        # Check if CUDA is actually available if requested
        requested_device = self.config["clip"].get("device", "cpu")
        if requested_device == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA requested but not available. Falling back to CPU.")
            self.device = "cpu"
        else:
            self.device = requested_device
            
        logger.info(f"Loading CLIP model '{self.model_name}' on {self.device}...")
        self.model, self.preprocess = clip.load(self.model_name, device=self.device)
        self.model.eval()
        logger.info("CLIP model loaded successfully.")

    @torch.no_grad()
    def encode_text(self, texts: list[str]) -> np.ndarray:
        """
        Encode a list of texts into embeddings.
        Returns normalized numpy array.
        """
        if not texts:
            return np.array([])
            
        # CLIP tokenize truncates to 77 tokens max by default
        text_tokens = clip.tokenize(texts, truncate=True).to(self.device)
        
        features = self.model.encode_text(text_tokens)
        features /= features.norm(dim=-1, keepdim=True)
        
        return features.cpu().numpy()

    @torch.no_grad()
    def encode_image_paths(self, image_paths: list[str]) -> np.ndarray:
        """
        Encode a list of image paths into embeddings.
        Returns normalized numpy array.
        """
        if not image_paths:
            return np.array([])
            
        images = []
        valid_indices = []
        
        for i, path in enumerate(image_paths):
            try:
                img = Image.open(path)
                images.append(self.preprocess(img))
                valid_indices.append(i)
            except Exception as e:
                logger.error(f"Failed to process image {path}: {e}")
                
        if not images:
            logger.error("No valid images to encode.")
            # Return empty array or throw? Empty for now.
            return np.zeros((len(image_paths), 512)) # Assuming ViT-B/32 is 512d
            
        image_input = torch.tensor(np.stack(images)).to(self.device)
        features = self.model.encode_image(image_input)
        features /= features.norm(dim=-1, keepdim=True)
        
        # Map back to original length in case of failures
        result = np.zeros((len(image_paths), features.shape[1]))
        features_np = features.cpu().numpy()
        
        for i, original_idx in enumerate(valid_indices):
            result[original_idx] = features_np[i]
            
        return result
        
    @torch.no_grad()
    def encode_single_image(self, image: Image.Image) -> np.ndarray:
        """
        Encode a single PIL Image.
        Returns normalized numpy array (1, D).
        """
        image_input = self.preprocess(image).unsqueeze(0).to(self.device)
        features = self.model.encode_image(image_input)
        features /= features.norm(dim=-1, keepdim=True)
        return features.cpu().numpy()

if __name__ == "__main__":
    # Test script
    encoder = CLIPEncoder()
    text_feat = encoder.encode_text(["Quán phở bò ngon ở Đà Nẵng", "Cafe view sông Hàn"])
    logger.info(f"Text features shape: {text_feat.shape}")

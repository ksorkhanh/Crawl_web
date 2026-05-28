"""
Configuration loader for DaNang Food Search.
Loads settings from config.yaml and .env files.
"""

import os
import yaml
from pathlib import Path
from dotenv import load_dotenv


# ===== Project root directory =====
PROJECT_ROOT = Path(__file__).parent.parent.resolve()


def load_env():
    """Load environment variables from .env file."""
    env_path = PROJECT_ROOT / ".env"
    load_dotenv(env_path)


def load_yaml_config(config_path=None):
    """
    Load YAML configuration file.
    
    Args:
        config_path: Path to config file. Defaults to configs/config.yaml
    
    Returns:
        dict: Configuration dictionary
    """
    if config_path is None:
        config_path = PROJECT_ROOT / "configs" / "config.yaml"
    
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    return config


def get_config():
    """
    Get merged configuration from .env and config.yaml.
    
    Returns:
        dict: Complete configuration dictionary
    """
    # Load .env first
    load_env()
    
    # Load YAML config
    config = load_yaml_config()
    
    # Override with environment variables if set
    env_overrides = {
        "clip.device": os.getenv("DEVICE", config["clip"]["device"]),
        "clip.model_name": os.getenv("CLIP_MODEL", config["clip"]["model_name"]),
        "crawler.max_restaurants": int(os.getenv("MAX_RESTAURANTS", config["crawler"]["max_restaurants"])),
        "crawler.delay_seconds": int(os.getenv("CRAWL_DELAY_SECONDS", config["crawler"]["delay_seconds"])),
        "search.top_k": int(os.getenv("TOP_K_RESULTS", config["search"]["top_k"])),
    }
    
    # Apply overrides
    config["clip"]["device"] = env_overrides["clip.device"]
    config["clip"]["model_name"] = env_overrides["clip.model_name"]
    config["crawler"]["max_restaurants"] = env_overrides["crawler.max_restaurants"]
    config["crawler"]["delay_seconds"] = env_overrides["crawler.delay_seconds"]
    config["search"]["top_k"] = env_overrides["search.top_k"]
    
    # Add project root for convenience
    config["project_root"] = str(PROJECT_ROOT)
    
    return config


# ===== Quick access paths =====
def get_data_dir():
    """Get dataset directory path."""
    return PROJECT_ROOT / "dataset"


def get_raw_dir():
    """Get raw data directory path."""
    return PROJECT_ROOT / "dataset" / "raw"


def get_processed_dir():
    """Get processed data directory path."""
    return PROJECT_ROOT / "dataset" / "processed"


def get_images_dir():
    """Get images directory path."""
    return PROJECT_ROOT / "dataset" / "images"


def get_embeddings_dir():
    """Get embeddings directory path."""
    return PROJECT_ROOT / "embeddings"

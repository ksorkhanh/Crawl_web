"""
Common helper functions for DaNang Food Search.
"""

import os
import json
import hashlib
from pathlib import Path
from typing import Any


def ensure_dir(path):
    """
    Create directory if it doesn't exist.
    
    Args:
        path: Directory path to create
    
    Returns:
        Path: The created/existing directory path
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_json(data, filepath, indent=2):
    """
    Save data to a JSON file with UTF-8 encoding.
    
    Args:
        data: Data to save (must be JSON serializable)
        filepath: Path to output file
        indent: JSON indentation level
    """
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)


def load_json(filepath):
    """
    Load data from a JSON file.
    
    Args:
        filepath: Path to JSON file
    
    Returns:
        Parsed JSON data
    """
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_image_urls(html: str, selector: str, limit: int = 3) -> list:
    """
    Parse HTML and extract image URLs using a CSS selector.
    Returns a list of absolute URLs.
    """
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, "html.parser")
    elements = soup.select(selector)[:limit]
    return [elem.get("src") or elem.get("data-src") for elem in elements if elem.get("src") or elem.get("data-src")]


def generate_restaurant_id(name, address):
    """
    Generate a unique restaurant ID from name + address.
    
    Args:
        name: Restaurant name
        address: Restaurant address
    
    Returns:
        str: Unique ID like 'dn_a1b2c3d4'
    """
    raw = f"{name.strip().lower()}_{address.strip().lower()}"
    hash_val = hashlib.md5(raw.encode("utf-8")).hexdigest()[:8]
    return f"dn_{hash_val}"


def truncate_text(text, max_length=200):
    """
    Truncate text to max length, adding '...' if needed.
    
    Args:
        text: Input text
        max_length: Maximum character length
    
    Returns:
        str: Truncated text
    """
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def format_price_range(min_price, max_price):
    """
    Format price range in Vietnamese style.
    
    Args:
        min_price: Minimum price (in thousands VND)
        max_price: Maximum price (in thousands VND)
    
    Returns:
        str: Formatted price range like '50k - 150k'
    """
    if min_price and max_price:
        return f"{int(min_price)}k - {int(max_price)}k"
    elif min_price:
        return f"từ {int(min_price)}k"
    elif max_price:
        return f"đến {int(max_price)}k"
    return "Chưa cập nhật"


def get_image_count(restaurant_id, images_dir):
    """
    Count number of images for a restaurant.
    
    Args:
        restaurant_id: Restaurant ID
        images_dir: Base images directory
    
    Returns:
        int: Number of images
    """
    img_dir = Path(images_dir) / restaurant_id
    if not img_dir.exists():
        return 0
    
    extensions = {".jpg", ".jpeg", ".png", ".webp"}
    return sum(1 for f in img_dir.iterdir() if f.suffix.lower() in extensions)

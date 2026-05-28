"""
Streamlit UI Components.
"""
import streamlit as st
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config import get_images_dir

def render_restaurant_card(restaurant: dict):
    """Render a single restaurant card in Streamlit."""
    
    st.markdown(f"### {restaurant['name']}")
    st.caption(f"{restaurant['category']} • {restaurant['district']}")
    
    # Show matched food image or fallback to main image if available
    images_dir = get_images_dir()
    image_paths = restaurant.get("image_paths", [])
    matched_img = restaurant.get("matched_image_path")
    
    img_displayed = False
    
    # Try displaying the specific matched food image first
    if matched_img:
        full_path = Path(images_dir) / matched_img
        if full_path.exists():
            st.image(str(full_path), use_container_width=True)
            img_displayed = True
            
    # Fallback to the first image if matched_img was not found or not provided
    if not img_displayed and image_paths:
        first_img = Path(images_dir) / image_paths[0]
        if first_img.exists():
            st.image(str(first_img), use_container_width=True)
            img_displayed = True
            
    if not img_displayed and restaurant.get("fallback_image_url"):
        try:
            st.image(restaurant["fallback_image_url"], use_container_width=True)
        except Exception:
            st.info("No image available")
    elif not img_displayed:
        st.info("No image available")
        
    st.write(f"📍 **Địa chỉ**: {restaurant['address']}")
    st.write(f"💰 **Giá**: {restaurant.get('price_range', 'Đang cập nhật')}")
    st.write(f"⭐ **Đánh giá**: {restaurant.get('rating', 'N/A')} ({restaurant.get('review_count', 0)} reviews)")
    
    score = restaurant.get("score")
    if score is not None:
        # Convert cosine similarity to a friendly percentage metric
        st.metric("Mức độ phù hợp", f"{score * 100:.1f}%")
        
    with st.expander("Chi tiết"):
        st.write(restaurant.get("description", "Không có mô tả."))

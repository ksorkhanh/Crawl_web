"""
Main Streamlit Application.
"""

import streamlit as st
from PIL import Image
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.search_engine import SearchEngine
from app.components import render_restaurant_card
from utils.config import get_config

# Initialize session state flag for search attempts
if "searched" not in st.session_state:
    st.session_state.searched = False

# Config page
st.set_page_config(
    page_title="DaNang Food Search",
    page_icon="🍜",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Load config
config = get_config()
top_k = config["search"]["top_k"]

@st.cache_resource(show_spinner="Đang tải AI Model (CLIP)... Quá trình này có thể mất chút thời gian.")
def load_search_engine():
    return SearchEngine()

def main():
    st.title("🍜 DaNang Food Search")
    st.markdown("Hệ thống tìm kiếm quán ăn Đà Nẵng bằng AI (Multimodal Search)")
    
    # Ensure database is loaded
    engine = load_search_engine()
    
    if not engine.ready:
        st.error("Chưa có dữ liệu hệ thống. Vui lòng chạy script crawler và embedding trước!")
        return

    # Sidebar
    with st.sidebar:
        st.header("Cài đặt tìm kiếm")
        results_count = st.slider("Số lượng kết quả", min_value=3, max_value=20, value=top_k)
        
        st.markdown("---")
        st.markdown(
            "Hệ thống sử dụng **OpenAI CLIP** để tìm kiếm dựa trên độ tương đồng về ngữ nghĩa giữa "
            "văn bản (hoặc hình ảnh) với dữ liệu quán ăn (text + image)."
        )

    # Search Type Selection
    search_type = st.radio(
        "Chọn phương thức tìm kiếm:",
        ["Tìm bằng văn bản (Text)", "Tìm bằng hình ảnh (Image)"],
        horizontal=True
    )
    
    results = []
    
    if search_type == "Tìm bằng văn bản (Text)":
        query = st.text_input("Bạn muốn ăn gì, ở đâu, quán như thế nào?", placeholder="Vd: bún bò đà nẵng, quán cafe chill view biển...")
        if st.button("🔍 Tìm kiếm", type="primary") and query:
            st.session_state.searched = True
            with st.spinner("Đang tìm quán phù hợp..."):
                results = engine.search_by_text(query, top_k=results_count)
                
    else:
        uploaded_file = st.file_uploader("Tải lên ảnh món ăn / quán ăn bạn muốn tìm", type=["jpg", "jpeg", "png"])
        if uploaded_file is not None:
            image = Image.open(uploaded_file)
            st.image(image, caption="Ảnh bạn tải lên", width=300)
            
            if st.button("🔍 Tìm kiếm quán tương tự", type="primary"):
                st.session_state.searched = True
                with st.spinner("Đang phân tích hình ảnh..."):
                    results = engine.search_by_image(image, top_k=results_count)

    # Display Results
    if results:
        st.markdown(f"### 🏆 Tìm thấy {len(results)} kết quả phù hợp nhất")
        st.markdown("---")
        
        # Grid layout
        cols = st.columns(3)
        for i, res in enumerate(results):
            with cols[i % 3]:
                render_restaurant_card(res)
                st.markdown("---")
    elif st.session_state.get('searched'):
        st.warning("Không tìm thấy quán nào phù hợp. Vui lòng thử lại!")
        
if __name__ == "__main__":
    main()

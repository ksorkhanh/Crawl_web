# 🍜 DaNang Food Search — AI Multimodal Restaurant Finder

Hệ thống tìm kiếm quán ăn Đà Nẵng bằng **ảnh món ăn** hoặc **mô tả text**, sử dụng **CLIP (Contrastive Language-Image Pretraining)** để encode cả text và image vào cùng embedding space.

## 🎯 Features

- **Text Search**: Nhập mô tả như "bún bò ngon", "cafe chill view đẹp" → tìm quán phù hợp
- **Image Search**: Upload ảnh món ăn → tìm quán có món tương tự
- **Rich Results**: Hiển thị ảnh, rating, địa chỉ, category, giá, similarity score

## 🏗️ Tech Stack

| Component | Technology |
|-----------|-----------|
| AI Model | OpenAI CLIP (ViT-B/32) |
| Similarity | Cosine Similarity |
| Data Processing | Pandas, NumPy |
| Crawling | Playwright |
| App | Streamlit |
| Language | Python 3.10+ |

## 📁 Project Structure

```
CUOI_KY/
├── crawler/              # Data crawling from Foody.vn
├── dataset/              # Raw & processed data + images
├── preprocessing/        # Data cleaning pipeline
├── embeddings/           # CLIP embeddings (gitignored)
├── app/                  # Streamlit web app
├── models/               # CLIP encoder module
├── utils/                # Shared utilities
├── notebooks/            # EDA & experiments
├── configs/              # YAML configuration
├── scripts/              # Runner scripts
├── requirements.txt      # Python dependencies
└── .env                  # Environment variables
```

## 🚀 Quick Start

### 1. Setup Environment

```powershell
# Clone & navigate
cd CUOI_KY

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Install Playwright browser
playwright install chromium
```

### 2. Generate Dataset

```powershell
python scripts/run_crawler.py
```

### 3. Generate Embeddings

```powershell
python scripts/run_embedding.py
```

### 4. Launch App

```powershell
streamlit run app/app.py
```

## 📊 Dataset

- **150 quán ăn** tại Đà Nẵng
- **7 quận/huyện**: Hải Châu, Thanh Khê, Sơn Trà, Ngũ Hành Sơn, Liên Chiểu, Cẩm Lệ, Hòa Vang
- **15 categories**: Quán ăn, Cafe, Nhà hàng, Hải sản, Bún/Phở, ...
- **Multimodal data**: Text descriptions + food images

## 🤖 How It Works

1. **CLIP Encoding**: Mỗi quán được encode thành vector 512 chiều (từ text + images)
2. **User Query**: Text hoặc image được encode thành query vector
3. **Cosine Similarity**: So sánh query vector với tất cả restaurant vectors
4. **Top-K Results**: Trả về K quán có similarity cao nhất

## 👤 Author

- Student Project — VKU 2023-2028
- Chuyên đề 2 — Semester 6

## 📄 License

Academic use only. Data crawled for educational purposes.

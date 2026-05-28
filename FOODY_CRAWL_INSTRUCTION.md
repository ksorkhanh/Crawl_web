# Hướng Dẫn Thu Thập Dữ Liệu Foody

## Tổng Quan
Hướng dẫn này mô tả cách **thu thập dữ liệu nhà hàng và ảnh món ăn** từ **Foody.vn** bằng các script có sẵn trong dự án và vị trí lưu trữ dữ liệu thu thập được.

## Yêu Cầu Trước Khi Chạy
1. **Python 3.10+** được cài đặt trên máy Windows.
2. **Môi trường ảo** (virtual environment) – dự án đã có thư mục `venv` sẵn.
3. Cài đặt các thư viện cần thiết – chạy:
   ```bash
   cd "d:/STUDY/23AI VKU 2023-2028/Semester 6 VKU/Chuyên đề 2/CUOI_KY"
   .\venv\Scripts\activate   # kích hoạt môi trường ảo
   pip install -r requirements.txt
   ```
4. **Kết nối Internet** (để truy cập các trang Foody).

## Cấu Hình
Crawler đọc các thiết lập từ `configs/config.yaml`. Các khóa quan trọng:
- `crawler.base_url` – URL cơ sở của Foody (mặc định `https://www.foody.vn`).
- `crawler.max_restaurants` – Số lượng nhà hàng tối đa sẽ crawl (mặc định 1000).
- `crawler.dish_image_section_selector` – CSS selector để lấy ảnh món ăn (mặc định `.menu-gallery img`).
- `crawler.max_dish_images` – Số ảnh món ăn tối đa cho mỗi nhà hàng (mặc định 3).
- `crawler.dish_request_delay_seconds` – Thời gian nghỉ giữa các yêu cầu trang món ăn.

Nếu cần thay đổi bất kỳ giá trị nào, hãy chỉnh sửa `configs/config.yaml` trước khi chạy script.

## Cách Chạy Crawl
Bạn có **hai cách** thực thi:

### 1. Crawl toàn bộ (nhà hàng + ảnh + ảnh món ăn)
Chạy script chính điều khiển toàn bộ pipeline:
```bash
python scripts/run_crawler.py
```
Quy trình thực hiện:
1. **Tạo dữ liệu** – `crawler/fallback_generator.py` tạo danh sách siêu dữ liệu nhà hàng (`fallback_restaurants.json`).
2. **Tải ảnh nhà hàng** – `crawler/image_downloader.py` tải ảnh chính của nhà hàng.
3. **Crawl ảnh món ăn** – `crawler/dish_image_crawler.py` được gọi nội bộ để lấy ảnh món ăn và lưu vào thư mục con `dishes/`.
4. **Tiền xử lý** – `preprocessing/data_pipeline.py` làm sạch và ghi file CSV cuối cùng.

### 2. Chỉ crawl ảnh món ăn (khi đã có dữ liệu nhà hàng)
Nếu bạn đã chạy các bước trên và chỉ muốn cập nhật ảnh món ăn:
```bash
python - <<PY
import asyncio, aiohttp
from crawler.dish_image_crawler import DishImageCrawler
from utils.helpers import load_json, save_json
from utils.config import get_config

async def main():
    cfg = get_config()
    # Đọc danh sách nhà hàng đã có trường "detail_url"
    data = load_json('dataset/raw/fallback_restaurants.json')
    async with aiohttp.ClientSession() as session:
        crawler = DishImageCrawler(session, cfg)
        for rest in data:
            url = rest.get('detail_url')
            if url:
                dish_urls = await crawler.get_dish_image_urls(url)
                rest['dish_image_urls'] = dish_urls
        # Ghi lại dữ liệu đã mở rộng (tuỳ chọn)
        save_json(data, 'dataset/raw/fallback_restaurants_with_dishes.json')

asyncio.run(main())
PY
```

## Vị Trí Lưu Trữ Dữ Liệu
| Loại Dữ Liệu | Đường Dẫn | Mô Tả |
|---------------|-----------|-------|
| **JSON nguyên liệu nhà hàng** | `dataset/raw/fallback_restaurants.json` | Danh sách nhà hàng được tạo ra, chứa các trường cơ bản (`restaurant_id`, `name`, `address`, `image_url`, …). |
| **JSON đã mở rộng (có ảnh món ăn)** | `dataset/raw/fallback_restaurants_with_dishes.json` (nếu chạy script tùy chọn) | Tương tự trên nhưng bổ sung trường `dish_image_urls` cho mỗi nhà hàng. |
| **CSV đã xử lý** | `dataset/processed/restaurants.csv` | Dữ liệu dạng bảng cuối cùng dùng cho công cụ tìm kiếm. |
| **Ảnh nhà hàng** | `dataset/images/<restaurant_id>/` | Ảnh được `ImageDownloader` tải về, đặt tên `img_001.jpg`, `img_002.jpg`, … |
| **Ảnh món ăn** | `dataset/images/<restaurant_id>/dishes/` | Ảnh món ăn do `DishImageCrawler` tải, cùng quy tắc đặt tên trong thư mục `dishes`. |
| **File log** | `logs/app.log` (tạo bởi `utils/logger.py`) | Nhật ký chạy, hữu ích để xác định lỗi tải ảnh. |

## Mẹo & Xử Lý Sự Cố
- **Ảnh bị thiếu** – Kiểm tra `logs/app.log` để xem cảnh báo; thường do giới hạn tần suất (rate‑limiting) hoặc URL hỏng.
- **Thay đổi selector** – Foody có thể thay đổi cấu trúc HTML. Cập nhật `crawler.dish_image_section_selector` trong `config.yaml` cho phù hợp.
- **Tăng `max_restaurants`** – Muốn crawl hơn 1000 nhà hàng? Tăng giá trị này trong `config.yaml`.
- **Chạy trên server không có giao diện** – Crawler không cần trình duyệt, hoạt động bằng các yêu cầu HTTP thuần.

---
**Chúc bạn crawl thành công!** 🎣🚀

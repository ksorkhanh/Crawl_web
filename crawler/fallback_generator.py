"""
Fallback Synthetic Data Generator.
Generates realistic restaurant data for Da Nang algorithmically.
Allows scaling up to thousands of unique restaurants.
"""

import random
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import setup_logger, get_logger  # noqa: E402
from utils.config import get_raw_dir, get_config  # noqa: E402
from utils.helpers import ensure_dir, generate_restaurant_id, save_json  # noqa: E402

setup_logger()
logger = get_logger("generator")

DISTRICTS = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ"]
STREETS = ["Nguyễn Văn Linh", "Lê Duẩn", "Trần Phú", "Bạch Đằng", "Hoàng Diệu", "Điện Biên Phủ", 
           "Trần Hưng Đạo", "Nguyễn Tri Phương", "Hùng Vương", "Phan Châu Trinh", "Ông Ích Khiêm"]

# Combinatorial components
PREFIXES = ["Quán", "Nhà hàng", "Tiệm", "Góc", "Hẻm", "Phố", "Đảo", "Làng"]
ADJECTIVES = ["Ngon", "Rẻ", "Đẹp", "Xưa", "Nay", "Sang", "Chất", "Xanh", "Đỏ", "Mộc", "Chill"]
NAMES = ["Bà Phượng", "Ông Ba", "Cô Hai", "Chú Tư", "Dì Bảy", "Mười", "Tí", "Tèo", "Mai", "Lan", "Hồng"]
CATEGORIES_INFO = [
    {"category": "Bún/Phở", "foods": ["bún bò Huế", "phở bò", "phở gà", "bún chả cá", "bún mắm nêm"]},
    {"category": "Cơm", "foods": ["cơm tấm", "cơm niêu", "cơm gà Hội An", "cơm chiên hải sản", "cơm thố"]},
    {"category": "Hải sản", "foods": ["tôm hùm nướng", "cua rang me", "mực hấp", "ốc hương xả ớt", "cá mú hấp xì dầu"]},
    {"category": "Cafe", "foods": ["cà phê sữa đá", "bạc xỉu", "trà đào cam sả", "cà phê muối", "trà sen vàng"]},
    {"category": "Trà sữa", "foods": ["trà sữa trân châu", "trà oolong", "hồng trà macchiato", "trà matcha"]},
    {"category": "Ăn vặt", "foods": ["bánh xèo", "nem lụi", "bánh tráng cuốn thịt heo", "chè thái", "kem bơ"]},
    {"category": "Nhà hàng", "foods": ["beefsteak", "pizza thủ công", "pasta", "lẩu thái", "BBQ nướng Hàn Quốc"]}
]

# Category-specific Unsplash URLs to ensure images match the restaurant types
CATEGORY_IMAGES = {
    "Bún/Phở": [
        "https://images.unsplash.com/photo-1559314809-0d155014e29e?w=500&q=80", # noodles
        "https://images.unsplash.com/photo-1569718212165-3a8278d5f624?w=500&q=80", # ramen
        "https://images.unsplash.com/photo-1555396273-367ea4eb4db5?w=500&q=80"  # noodle bowl
    ],
    "Cơm": [
        "https://images.unsplash.com/photo-1512058564366-18510be2db19?w=500&q=80", # rice
        "https://images.unsplash.com/photo-1541832676-9b763b0239ab?w=500&q=80"  # fried rice
    ],
    "Hải sản": [
        "https://images.unsplash.com/photo-1565557623262-b51c2513a641?w=500&q=80", # prawns
        "https://images.unsplash.com/photo-1553618551-fba689030290?w=500&q=80"  # crab
    ],
    "Cafe": [
        "https://images.unsplash.com/photo-1541167760496-1628856ab772?w=500&q=80", # coffee cup
        "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=500&q=80", # coffees
        "https://images.unsplash.com/photo-1509042239860-f550ce710b93?w=500&q=80"  # cappuccino
    ],
    "Trà sữa": [
        "https://images.unsplash.com/photo-1576092768241-dec231879fc3?w=500&q=80", # tea
        "https://images.unsplash.com/photo-1556679343-c7306c1976bc?w=500&q=80"  # sweet drinks
    ],
    "Ăn vặt": [
        "https://images.unsplash.com/photo-1563729784474-d77dbb933a9e?w=500&q=80", # sweet cake
        "https://images.unsplash.com/photo-1565958011703-44f9829ba187?w=500&q=80", # cake
        "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?w=500&q=80"  # salad/snack
    ],
    "Nhà hàng": [
        "https://images.unsplash.com/photo-1582878826629-29b7ad1cdc43?w=500&q=80", # steak
        "https://images.unsplash.com/photo-1513104890138-7c749659a591?w=500&q=80", # pizza
        "https://images.unsplash.com/photo-1550547660-d9450f859349?w=500&q=80"  # burger
    ]
}

def generate_name(category_info):
    """Generate a unique sounding restaurant name."""
    cat = category_info["category"]
    if cat in ["Cafe", "Trà sữa"]:
        patterns = [
            f"{random.choice(PREFIXES)} {cat} {random.choice(ADJECTIVES)}",
            f"{cat} {random.choice(NAMES)} - {random.choice(ADJECTIVES)}",
            f"{random.choice(ADJECTIVES)} Coffee & Tea"
        ]
    else:
        patterns = [
            f"{random.choice(PREFIXES)} {cat} {random.choice(NAMES)}",
            f"{cat} {random.choice(NAMES)} {random.choice(ADJECTIVES)}",
            f"{random.choice(PREFIXES)} Đặc sản {random.choice(NAMES)}"
        ]
    return random.choice(patterns)

def generate_data(num_restaurants=1000):
    """Generate large scale synthetic restaurant data."""
    config = get_config()
    target_count = min(num_restaurants, config["crawler"]["max_restaurants"])
    
    logger.info(f"Generating {target_count} synthetic restaurants algorithmically...")
    
    restaurants = []
    seen_names = set()
    
    for i in range(target_count):
        cat_info = random.choice(CATEGORIES_INFO)
        
        # Ensure relatively unique names
        name = generate_name(cat_info)
        attempts = 0
        while name in seen_names and attempts < 10:
            name = generate_name(cat_info) + f" {random.randint(1, 99)}"
            attempts += 1
        seen_names.add(name)
        
        address = f"{random.randint(1, 999)} {random.choice(STREETS)}"
        district = random.choice(DISTRICTS)
        restaurant_id = generate_restaurant_id(name, address)
        
        main_food = random.choice(cat_info["foods"])
        secondary_food = random.choice([f for f in cat_info["foods"] if f != main_food])
        desc = f"Chuyên phục vụ {main_food}, {secondary_food} với hương vị {random.choice(['đậm đà', 'thơm ngon', 'chuẩn vị', 'độc đáo'])}. Không gian {random.choice(['rộng rãi', 'thoáng mát', 'ấm cúng', 'sang trọng'])}."
        
        # Pick 2-3 images specific to this category
        cat_img_urls = CATEGORY_IMAGES[cat_info["category"]]
        num_images = min(random.randint(2, 3), len(cat_img_urls))
        images = random.sample(cat_img_urls, num_images)
        
        restaurant = {
            "restaurant_id": restaurant_id,
            "name": name,
            "address": address,
            "district": district,
            "category": cat_info["category"],
            "description": desc,
            "rating": round(random.uniform(3.0, 9.8), 1),
            "review_count": random.randint(5, 2000),
            "price_range": f"{random.randint(2, 8)*10}k - {random.randint(10, 50)*10}k",
            "image_url": images[0],
            "additional_images": images[1:],
            "source": "synthetic_v2"
        }
        
        restaurants.append(restaurant)
        
    output_dir = get_raw_dir()
    ensure_dir(output_dir)
    
    output_file = output_dir / "fallback_restaurants.json"
    save_json(restaurants, output_file)
    logger.info(f"Generated {len(restaurants)} restaurants -> {output_file}")
    
    return restaurants

if __name__ == "__main__":
    generate_data(1000)

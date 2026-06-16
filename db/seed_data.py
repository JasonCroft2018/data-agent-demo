"""
生成模拟零售销售数据（1000 条）
数据范围：2026-01-01 至 2026-06-15
输出：data/sales.db（SQLite 数据库）
"""
import sqlite3
import random
import os
from datetime import datetime, timedelta

DB_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
DB_PATH = os.path.join(DB_DIR, "sales.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "schema.sql")

# 零售数据配置
STORES = [
    # (门店名称, 区域, 城市)
    ("上海国金中心", "华东", "上海"),
    ("上海恒隆广场", "华东", "上海"),
    ("北京SKP", "华北", "北京"),
    ("北京国贸商城", "华北", "北京"),
    ("广州太古汇", "华南", "广州"),
    ("深圳万象城", "华南", "深圳"),
    ("成都太古里", "西南", "成都"),
    ("重庆万象城", "西南", "重庆"),
    ("武汉国际广场", "华中", "武汉"),
    ("长沙IFS", "华中", "长沙"),
    ("杭州湖滨银泰", "华东", "杭州"),
    ("南京德基广场", "华东", "南京"),
]

CATEGORIES = ["包袋", "鞋履", "成衣", "配饰", "腕表"]

# 各品类的商品名和价格范围
PRODUCTS = {
    "包袋": [("DIOR Book Tote", 35000, 42000), ("DIOR Lady Dior", 38000, 50000),
             ("Coach Tabby", 3500, 6500), ("Coach Empire", 4500, 7500),
             ("DIOR Saddle", 32000, 38000), ("Coach Brooklyn", 3950, 5500)],
    "鞋履": [("DIOR J'Adior 高跟鞋", 8500, 12000), ("DIOR D-CODE 运动鞋", 7800, 9500),
             ("Coach 乐福鞋", 3500, 5200), ("Coach 切尔西靴", 4200, 5800)],
    "成衣": [("DIOR 外套", 35000, 65000), ("DIOR 连衣裙", 28000, 45000),
             ("Coach 夹克", 6500, 12000), ("Coach 针织衫", 3500, 5500)],
    "配饰": [("DIOR 丝巾", 3200, 5500), ("DIOR 太阳眼镜", 4500, 6500),
             ("Coach 皮带", 1800, 3200), ("Coach 围巾", 1500, 2800)],
    "腕表": [("DIOR 腕表", 38000, 85000), ("Coach 腕表", 2800, 4500)],
}

def generate_sales_data(num_records=1000):
    """生成模拟销售数据"""
    records = []
    start_date = datetime(2026, 1, 1)
    end_date = datetime(2026, 6, 15)
    total_days = (end_date - start_date).days

    for _ in range(num_records):
        store_name, region, city = random.choice(STORES)
        category = random.choice(CATEGORIES)
        products = PRODUCTS[category]
        product_name, min_price, max_price = random.choice(products)
        
        # 随机日期（偏重最近两个月）
        if random.random() < 0.6:  # 60% 数据集中在最近2个月
            day_offset = random.randint(total_days - 60, total_days)
        else:
            day_offset = random.randint(0, total_days)
        
        sale_date = start_date + timedelta(days=day_offset)
        # 跳过未来日期
        if sale_date > datetime(2026, 6, 15):
            sale_date = datetime(2026, 6, 15)
        
        # 销售额在价格范围内随机，周末略高
        base_amount = random.uniform(min_price, max_price)
        if sale_date.weekday() >= 5:  # 周末
            base_amount *= random.uniform(1.1, 1.3)
        
        sales_amount = round(base_amount, 2)
        sales_quantity = random.randint(1, 5)
        sku = f"{category[:2].upper()}{sale_date.strftime('%y%m')}{random.randint(1000,9999)}"

        records.append((
            store_name, region, category, sku, product_name,
            sales_amount, sales_quantity, sale_date.strftime("%Y-%m-%d")
        ))
    
    return records

def create_database(records):
    """创建 SQLite 数据库并插入数据"""
    os.makedirs(DB_DIR, exist_ok=True)
    
    # 如果数据库已存在，删除重建（保证数据干净）
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    conn = sqlite3.connect(DB_PATH)
    
    # 执行 Schema
    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())
    
    # 插入数据
    conn.executemany(
        "INSERT INTO sales (store_name, region, category, sku, product_name, sales_amount, sales_quantity, sale_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        records
    )
    
    conn.commit()
    
    # 验证
    cursor = conn.execute("SELECT COUNT(*) FROM sales")
    count = cursor.fetchone()[0]
    cursor = conn.execute("SELECT COUNT(DISTINCT region) FROM sales")
    regions = cursor.fetchone()[0]
    cursor = conn.execute("SELECT MIN(sale_date), MAX(sale_date) FROM sales")
    date_range = cursor.fetchone()
    
    conn.close()
    
    return count, regions, date_range

if __name__ == "__main__":
    print("正在生成模拟数据...")
    records = generate_sales_data(1000)
    count, regions, date_range = create_database(records)
    print(f"✅ 数据库已创建: {DB_PATH}")
    print(f"   记录数: {count}")
    print(f"   区域数: {regions}")
    print(f"   日期范围: {date_range[0]} ~ {date_range[1]}")

-- 数据分析 Agent Demo - 数据库Schema
-- SQLite 兼容

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    store_name TEXT NOT NULL,        -- 门店名称
    region TEXT NOT NULL,            -- 区域
    category TEXT NOT NULL,          -- 品类
    sku TEXT,                        -- 商品编码
    product_name TEXT,               -- 商品名称
    sales_amount REAL NOT NULL,      -- 销售额（元）
    sales_quantity INTEGER NOT NULL, -- 销售数量
    sale_date TEXT NOT NULL          -- 日期 YYYY-MM-DD
);

CREATE TABLE IF NOT EXISTS query_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_input TEXT NOT NULL,         -- 用户原始输入
    intent TEXT,                      -- 识别到的意图
    tool_calls TEXT,                  -- 调用的工具列表 (JSON)
    sql_executed TEXT,                -- 执行的SQL
    result_summary TEXT,              -- 结果摘要
    response_time_ms INTEGER,         -- 响应时间(毫秒)
    success BOOLEAN DEFAULT 1,        -- 是否成功
    created_at TEXT DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_sales_region ON sales(region);
CREATE INDEX IF NOT EXISTS idx_sales_category ON sales(category);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
CREATE INDEX IF NOT EXISTS idx_sales_store ON sales(store_name);

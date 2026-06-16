"""
SQL 查询工具 — 执行 SELECT 查询
v5: 更健壮的 LLM SQL 修复
"""
import sqlite3
import os
import re

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sales.db")


def _clean_sql(sql: str) -> str:
    """清理并修复 LLM 生成的 SQL"""
    sql = re.sub(r'```(?:sql)?\s*\n?', '', sql)
    sql = re.sub(r'\n?```', '', sql)
    sql = sql.strip()
    if sql.startswith('"') and sql.endswith('"'):
        sql = sql[1:-1]
    if sql.startswith("'") and sql.endswith("'"):
        sql = sql[1:-1]
    sql = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', sql)
    sql = re.sub(r'\s+', ' ', sql).strip()
    
    # 将 LIKE 附近的非闭合双引号替换为单引号
    # 处理 LIKE "值 或 LIKE "值" 的情况
    sql = re.sub(r'LIKE\s+"([^"]*)"', r"LIKE '\1'", sql, flags=re.IGNORECASE)
    sql = re.sub(r'LIKE\s+"([^"]*)$', r"LIKE '\1'", sql, flags=re.IGNORECASE)
    
    # 通用双引号值→单引号（在 WHERE 条件中）
    sql = re.sub(r"(=\s*)\"([^\"]*)\"", r"\1'\2'", sql)
    sql = re.sub(r"(=\s*)\"([^\"]*)$", r"\1'\2'", sql)  # 未闭合的
    
    # 自动补全未闭合的单引号
    if sql.count("'") % 2 == 1:
        sql += "'"
    
    # sale_date LIKE 'YYYY-MM%' → BETWEEN
    like_pattern = r"(\w+)\s+LIKE\s+'(\d{4}-\d{2})%'"
    def replace_like(m):
        return f"{m.group(1)} >= '{m.group(2)}-01' AND {m.group(1)} <= '{m.group(2)}-31'"
    sql = re.sub(like_pattern, replace_like, sql, flags=re.IGNORECASE)
    
    return sql


def sql_query(sql: str) -> list[dict]:
    """执行 SQL SELECT 查询"""
    cleaned_sql = _clean_sql(sql)
    
    if not re.match(r'^\s*SELECT\b', cleaned_sql, re.IGNORECASE):
        raise ValueError("只支持 SELECT 查询操作")
    
    dangerous = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'CREATE',
                 'EXEC', 'EXECUTE', 'ATTACH', 'DETACH', 'REINDEX']
    for kw in dangerous:
        if re.search(rf'\b{kw}\b', cleaned_sql, re.IGNORECASE):
            raise ValueError(f"不允许执行 {kw} 操作")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(cleaned_sql)
        return [dict(row) for row in cursor.fetchall()]
    except sqlite3.Error as e:
        raise ValueError(f"SQL 执行错误: {str(e)}")
    finally:
        conn.close()

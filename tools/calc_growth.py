"""
环比计算工具 — 计算两期数据的增长率
"""
from .sql_query import sql_query

def _get_total(results: list[dict]) -> float:
    """从查询结果中安全提取 total 值"""
    if not results:
        return 0.0
    val = results[0].get("total")
    if val is None:
        return 0.0
    return float(val)

def calc_growth(current_sql: str, previous_sql: str) -> dict:
    """
    计算环比增长。
    
    Args:
        current_sql: 当前期的 SQL 聚合查询
        previous_sql: 上一期的 SQL 聚合查询
    
    Returns:
        dict: {"current": 数值, "previous": 数值, "growth": 百分比, "direction": "增长/下降/持平"}
    """
    try:
        current_results = sql_query(current_sql)
    except ValueError:
        current_results = []
    
    try:
        previous_results = sql_query(previous_sql)
    except ValueError:
        previous_results = []
    
    cur_val = _get_total(current_results)
    prev_val = _get_total(previous_results)
    
    if cur_val == 0 and prev_val == 0:
        return {
            "current": 0.0,
            "previous": 0.0,
            "growth": 0.0,
            "direction": "无数据"
        }
    
    if prev_val == 0:
        return {
            "current": cur_val,
            "previous": 0.0,
            "growth": None,
            "direction": "上期数据为 0，无法计算增长率"
        }
    
    growth = (cur_val - prev_val) / prev_val * 100
    
    return {
        "current": round(cur_val, 2),
        "previous": round(prev_val, 2),
        "growth": round(growth, 2),
        "direction": "增长" if growth > 0 else "下降" if growth < 0 else "持平"
    }

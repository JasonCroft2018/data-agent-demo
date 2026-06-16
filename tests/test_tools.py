"""
工具函数单元测试（8 个用例）
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from tools.sql_query import sql_query
from tools.calc_growth import calc_growth

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "sales.db")

# ─── sql_query 测试 ───────────────────────────────────

def test_simple_select():
    """UT-01: 正确 SELECT 语句"""
    results = sql_query("SELECT COUNT(*) as total FROM sales")
    assert len(results) == 1
    assert "total" in results[0]
    assert results[0]["total"] > 0
    print("✅ UT-01 通过: 简单 SELECT 查询")

def test_non_select_rejected():
    """UT-02: 非 SELECT 语句被拒绝"""
    try:
        sql_query("INSERT INTO sales VALUES (1, 'test', 'test', 'test', 'test', 100, 1, '2026-01-01')")
        assert False, "应该抛出异常"
    except ValueError as e:
        assert "只支持 SELECT" in str(e)
    print("✅ UT-02 通过: 非 SELECT 被拒绝")

def test_sql_syntax_error():
    """UT-03: SQL 语法错误 — typo 'SELECTT' 触发非 SELECT 检测"""
    try:
        sql_query("SELECTT * FROM sales")
        assert False, "应该抛出异常"
    except ValueError as e:
        assert True
    print("✅ UT-03 通过: SQL 语法错误处理")

def test_empty_result():
    """UT-04: 空结果查询"""
    results = sql_query("SELECT * FROM sales WHERE region='南极洲'")
    assert isinstance(results, list)
    assert len(results) == 0
    print("✅ UT-04 通过: 空结果查询返回空列表")

# ─── calc_growth 测试 ─────────────────────────────────

def test_growth_normal():
    """UT-05: 正常环比计算"""
    result = calc_growth(
        "SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2026-05%'",
        "SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2026-04%'"
    )
    assert isinstance(result, dict)
    assert "growth" in result
    assert "direction" in result
    assert result["direction"] in ("增长", "下降", "持平")
    print(f"✅ UT-05 通过: 环比计算正常 → {result['direction']} {result.get('growth')}%")

def test_growth_zero_denominator():
    """UT-06: 分母为 0"""
    result = calc_growth(
        "SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2026-05%'",
        "SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2025-01%'"
    )
    assert result["direction"] == "上期数据为 0，无法计算增长率"
    print("✅ UT-06 通过: 分母为 0 处理")

def test_growth_both_empty():
    """UT-07: 两段查询都为空"""
    result = calc_growth(
        "SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2025-01%'",
        "SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2025-02%'"
    )
    assert result["direction"] == "无数据"
    print("✅ UT-07 通过: 两段都为空")

# ─── 运行 ──────────────────────────────────────────────

def run_tests():
    print("=" * 50)
    print("📋 工具函数单元测试")
    print("=" * 50)
    
    # 先验证数据库存在
    if not os.path.exists(DB_PATH):
        print(f"❌ 数据库不存在: {DB_PATH}")
        print("请先运行 python3 db/seed_data.py")
        return False
    
    tests = [
        test_simple_select,
        test_non_select_rejected,
        test_sql_syntax_error,
        test_empty_result,
        test_growth_normal,
        test_growth_zero_denominator,
        test_growth_both_empty,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"❌ {test.__name__} 失败: {e}")
            failed += 1
    
    print("-" * 50)
    print(f"📊 结果: {passed}/{len(tests)} 通过", end="")
    if failed > 0:
        print(f", {failed} 失败 ❌")
    else:
        print(" ✅ 全部通过")

if __name__ == "__main__":
    run_tests()

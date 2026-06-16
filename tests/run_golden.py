"""
Golden Dataset 回归测试
执行 20 条预定义的测试用例，输出测试报告
"""
import os, sys, json, time, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["OLLAMA_HOST"] = "http://127.0.0.1:11434"

from agent import warmup, run_direct_analysis, get_schema, get_date_range
from tools.sql_query import sql_query

# 加载 Golden Dataset
GOLDEN_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "6.过程产出物", "ART_Golden_Dataset.json")

with open(GOLDEN_PATH) as f:
    golden = json.load(f)

def run_test(model_name: str, case: dict) -> dict:
    """运行单个测试用例，返回测试结果"""
    result = {
        "id": case["id"],
        "scenario": case["scenario"],
        "priority": case["priority"],
        "user_input": case["user_input"],
        "status": "❌",
        "response_time_s": 0,
        "error": None,
        "answer_preview": "",
    }
    
    start = time.time()
    try:
        answer = run_direct_analysis(model_name, case["user_input"])
        elapsed = time.time() - start
        result["response_time_s"] = round(elapsed, 1)
        result["answer_preview"] = answer[:120]
        
        # 判断是否通过
        # 检查是否崩溃
        expected_not_crash = case.get("expected_not_crash", False)
        if expected_not_crash and ("抱歉" in answer or "失败" in answer or error_check(answer)):
            result["error"] = "测试期望不崩溃，但返回了错误"
        # 检查是否包含预期关键词
        elif "expected_output_contains" in case:
            keywords = case["expected_output_contains"]
            matched = [kw for kw in keywords if kw in answer]
            if matched:
                result["status"] = "✅"
            else:
                result["error"] = f"未包含预期关键词: {keywords}"
        else:
            # 没有具体关键词要求，只要不崩溃就算通过
            if not error_check(answer):
                result["status"] = "✅"
            else:
                result["error"] = "返回了错误信息"
                
    except Exception as e:
        result["response_time_s"] = round(time.time() - start, 1)
        result["error"] = str(e)[:200]
    
    return result

def error_check(text):
    """检查是否是错误响应"""
    error_phrases = ["抱歉", "没能完成", "失败", "错误"]
    return any(p in text for p in error_phrases)

def main():
    model = os.environ.get("AGENT_MODEL", "qwen2.5:3b")
    print(f"🔧 模型: {model}")
    print(f"📋 Golden Dataset: {len(golden['test_cases'])} 条用例")
    print()
    
    warmup(model)
    print()
    
    results = []
    cases = golden["test_cases"]
    
    for i, case in enumerate(cases):
        print(f"[{i+1}/{len(cases)}] {case['id']}: {case['scenario']}", end=" ")
        sys.stdout.flush()
        
        r = run_test(model, case)
        results.append(r)
        
        print(f"{r['status']} {r['response_time_s']}s")
        if r["error"]:
            print(f"     ⚠️ {r['error']}")
    
    # 生成报告
    print("\n" + "=" * 60)
    print("📊 Golden Dataset 测试报告")
    print("=" * 60)
    
    passed = sum(1 for r in results if r["status"] == "✅")
    failed = sum(1 for r in results if r["status"] == "❌")
    total = len(results)
    
    print(f"通过: {passed}/{total} ({passed/total*100:.0f}%)")
    print(f"失败: {failed}/{total}")
    
    if failed > 0:
        print("\n失败用例:")
        for r in results:
            if r["status"] == "❌":
                print(f"  ❌ {r['id']} [{r['priority']}] {r['scenario']}")
                print(f"     输入: {r['user_input'][:80]}")
                print(f"     回答: {r['answer_preview'][:80]}")
                if r['error']:
                    print(f"     错误: {r['error'][:100]}")
    
    # 按优先级统计
    print("\n按优先级统计:")
    for pri in ["P0", "P1", "P2"]:
        group = [r for r in results if r["priority"] == pri]
        if group:
            p = sum(1 for r in group if r["status"] == "✅")
            print(f"  {pri}: {p}/{len(group)} ({p/len(group)*100:.0f}%)")
    
    # 平均响应时间
    avg = sum(r["response_time_s"] for r in results) / total
    print(f"\n平均响应时间: {avg:.1f}s")
    
    # 输出到文件
    report = {
        "model": model,
        "test_date": "2026-06-16",
        "total": total,
        "passed": passed,
        "failed": failed,
        "pass_rate": round(passed/total*100, 1),
        "avg_response_time_s": round(avg, 1),
        "results": results,
    }
    
    report_path = os.path.join(os.path.dirname(__file__), "..", "..", "..", "6.过程产出物", "QA_log_002_测试执行.md")
    with open(report_path, "w") as f:
        f.write("# QA 日志：Golden Dataset 回归测试\n\n")
        f.write(f"**模型**: {model}\n")
        f.write(f"**测试日期**: 2026-06-16\n")
        f.write(f"**通过率**: {passed}/{total} ({passed/total*100:.0f}%)\n")
        f.write(f"**平均响应**: {avg:.1f}s\n\n")
        f.write("| ID | 场景 | 优先级 | 状态 | 耗时 |\n")
        f.write("|:---|:-----|:------:|:----:|:---:|\n")
        for r in results:
            f.write(f"| {r['id']} | {r['scenario']} | {r['priority']} | {r['status']} | {r['response_time_s']}s |\n")
        
        if failed > 0:
            f.write("\n## 失败详情\n\n")
            for r in results:
                if r["status"] == "❌":
                    f.write(f"### {r['id']}: {r['scenario']}\n")
                    f.write(f"- 输入: `{r['user_input']}`\n")
                    f.write(f"- 回答: {r['answer_preview']}\n")
                    if r['error']:
                        f.write(f"- 错误: {r['error']}\n")
                    f.write("\n")
        
        f.write("\n## 准出判定\n\n")
        if passed/total >= 0.8:
            f.write("✅ **通过** — 通过率 ≥ 80%\n")
        else:
            f.write("❌ **不通过** — 通过率 < 80%\n")
    
    print(f"\n报告已输出: {report_path}")

if __name__ == "__main__":
    main()

"""
真实通过率评测 v2 — 接入课题30 Agent + LLM Judge
"""
import sys, os, json
sys.path.insert(0, "/Users/zhangjie/工作Files/ [张杰]/[课题30 Agent MVP]/5.代码实现/data-agent-demo")
from agent import warmup, run_direct_analysis
from evaluate import run_evaluation, print_report, quality_gate

total_calls = 0

def real_agent_fn(question: str) -> str:
    global total_calls
    total_calls += 1
    try:
        return run_direct_analysis("qwen2.5:3b", question)
    except Exception as e:
        return f"Agent 调用失败: {e}"

def main():
    print("=" * 55)
    print("  真实通过率评测 v2 — LLM Judge")
    print("=" * 55)
    
    golden_path = "/Users/zhangjie/工作Files/ [张杰]/[课题30 Agent MVP]/6.过程产出物/ART_Golden_Dataset.json"
    if not os.path.exists(golden_path):
        print(f"Dataset not found: {golden_path}")
        return
    
    print("\n[1/3] 预热 Agent...")
    warmup("qwen2.5:3b")
    print("✅ 预热完成")
    
    print("\n[2/3] 跑评测（约 5-10 分钟）...")
    report = run_evaluation(golden_path, real_agent_fn)
    
    print("\n[3/3] 结果")
    print_report(report)
    
    out = "/Users/zhangjie/Documents/NextStep/evaluation/real_report.json"
    with open(out, "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\n  总调用: {total_calls} 次 | 报告: {out}")

if __name__ == "__main__":
    main()

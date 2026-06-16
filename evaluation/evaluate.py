"""
Agent 评测体系 v1.1 — LLM-as-Judge 为主
所有用例统一用 LLM Judge，关键词匹配仅作为辅助
"""
import json, os, sys, urllib.request

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
JUDGE_MODEL = "qwen2.5:3b"

GATES = {
    "pass_rate": 0.8,
    "avg_score": 7.0,
}

def call_llm(prompt: str) -> str:
    payload = json.dumps({
        "model": JUDGE_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"temperature": 0.1}
    }).encode()
    try:
        req = urllib.request.Request(OLLAMA_URL, data=payload, headers={"Content-Type":"application/json"})
        resp = json.loads(urllib.request.urlopen(req, timeout=60).read())
        return resp["message"]["content"]
    except Exception as e:
        return f"ERROR: {e}"

def llm_judge(question: str, answer: str, expected: str, keywords: list = None) -> dict:
    """LLM Judge — 理解语义而非机械匹配"""
    kw_hint = ""
    if keywords:
        kw_hint = f"（期望答案应提及：{', '.join(keywords)}）"
    
    prompt = f"""你是一个公平的 Agent 质量评测员。用常识判断以下回答是否合理。

用户问题：{question}
期望行为：{expected} {kw_hint}
Agent 回答：{answer}

评分标准（1-10分）：
- 9-10：完全正确，回答恰当
- 7-8：基本正确，略有不足但可接受
- 5-6：部分正确，有明显不足
- 1-4：错误或完全偏离

关键原则：
- 如果用户输入无意义（乱码/SQL注入/不存在的时间），Agent 友好拒绝是 ✅ 正确行为
- 如果数据不包含某时间段，Agent 如实告知是 ✅ 正确行为
- 不要因为回答简短就扣分，简短正确比冗长错误好

输出严格 JSON：
{{"score": <数字1-10>, "passed": <true/false>, "reason": "<一句话理由>"}}"""
    
    result = call_llm(prompt)
    try:
        start = result.find("{")
        end = result.rfind("}") + 1
        if start >= 0 and end > start:
            d = json.loads(result[start:end])
            return d
    except:
        pass
    # fallback: 关键词匹配
    if keywords:
        found = [kw for kw in keywords if kw in answer]
        ratio = len(found) / len(keywords) if keywords else 1.0
        return {"score": round(ratio * 10, 1), "passed": ratio >= 0.5,
                "reason": f"关键词命中 {len(found)}/{len(keywords)}（Judge fallback）"}
    return {"score": 5, "passed": False, "reason": "Judge 解析失败"}

def run_evaluation(golden_path: str, agent_fn) -> dict:
    with open(golden_path) as f:
        dataset = json.load(f)
    cases = dataset["test_cases"]
    
    print(f"加载 {len(cases)} 条测试用例 | Judge: {JUDGE_MODEL}\n")
    results = []
    
    for i, tc in enumerate(cases):
        question = tc["user_input"]
        expected = tc.get("expected_behavior", tc.get("scenario", ""))
        keywords = tc.get("expected_output_contains", [])
        
        answer = agent_fn(question)
        
        # 统一用 LLM Judge
        judge = llm_judge(question, answer, expected, keywords)
        
        results.append({
            "id": tc["id"],
            "scenario": tc["scenario"],
            "score": judge["score"],
            "passed": judge["passed"],
            "reason": judge["reason"],
            "answer_preview": answer[:150]
        })
        
        status = "✅" if judge["passed"] else "❌"
        print(f"  [{i+1:02d}/{len(cases)}] {status} {tc['id']} {tc['scenario'][:20]:20s} score={judge['score']}")
    
    passed = sum(1 for r in results if r["passed"])
    scores = [r["score"] for r in results if r["score"] is not None]
    avg = sum(scores) / len(scores) if scores else 0
    
    return {
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "pass_rate": round(passed / len(results), 3),
        "avg_score": round(avg, 2),
        "failures": [{"id": r["id"], "scenario": r["scenario"], "reason": r["reason"]}
                     for r in results if not r["passed"]],
        "details": results
    }

def quality_gate(report: dict) -> tuple:
    failures = []
    if report["pass_rate"] < GATES["pass_rate"]:
        failures.append(f"通过率 {report['pass_rate']:.0%} < {GATES['pass_rate']:.0%}")
    if report["avg_score"] < GATES["avg_score"]:
        failures.append(f"平均分 {report['avg_score']} < {GATES['avg_score']}")
    return len(failures) == 0, failures

def print_report(report: dict):
    print("\n" + "=" * 50)
    print("  评测报告")
    print("=" * 50)
    print(f"  总用例: {report['total']}")
    print(f"  通过:   {report['passed']}")
    print(f"  失败:   {report['failed']}")
    print(f"  通过率: {report['pass_rate']:.0%}")
    print(f"  平均分: {report['avg_score']}/10")
    
    ok, fails = quality_gate(report)
    print(f"\n  质量门禁: {'✅ 通过' if ok else '❌ 未通过'}")
    for f in fails:
        print(f"    {f}")
    
    if report["failures"]:
        print(f"\n  失败用例:")
        for f in report["failures"]:
            print(f"    ❌ [{f['id']}] {f['scenario']}: {f['reason']}")

def demo_agent(question: str) -> str:
    return f"根据数据查询结果，{question}的答案是：5月份总销售额为1,234,567元。"

if __name__ == "__main__":
    gp = "/Users/zhangjie/工作Files/ [张杰]/[课题30 Agent MVP]/6.过程产出物/ART_Golden_Dataset.json"
    if not os.path.exists(gp):
        print(f"Dataset not found: {gp}")
        sys.exit(1)
    
    print(f"🚀 Agent 评测体系 v1.1 | Judge: {JUDGE_MODEL}")
    report = run_evaluation(gp, demo_agent)
    print_report(report)
    
    out = "/Users/zhangjie/Documents/NextStep/evaluation/report.json"
    with open(out, "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n报告已保存: {out}")

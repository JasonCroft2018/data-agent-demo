"""
数据分析 Agent v0.2 — 多步闭环
"""
import os, json, time, re, sqlite3
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage
from tools.sql_query import sql_query as sql_query_fn
from tools.calc_growth import calc_growth as calc_growth_fn

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sales.db")
MAX_RETRIES = 2

def get_schema(db_path=None):
    if db_path is None: db_path = DB_DIR
    conn = sqlite3.connect(db_path)
    cur = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    r = cur.fetchall()
    conn.close()
    return "\n".join(t[0] for t in r)

def get_date_range(db_path=None):
    if db_path is None: db_path = DB_DIR
    conn = sqlite3.connect(db_path)
    cur = conn.execute("SELECT MIN(sale_date), MAX(sale_date) FROM sales")
    r = cur.fetchone()
    conn.close()
    return r

def parse_tool_output(text: str) -> tuple:
    """解析工具类型和 SQL。返回 (tool_type, sql_part, is_direct_answer)"""
    text = text.strip()
    
    # 检测是否包含 [TOOL:...] 标记
    has_tool_sql = re.search(r'\[TOOL:SQL\]', text, re.IGNORECASE)
    has_tool_growth = re.search(r'\[TOOL:GROWTH\]', text, re.IGNORECASE)
    
    if not has_tool_sql and not has_tool_growth:
        # 没有工具标记 — LLM 可能直接回答了（如"数据不包含2024年"）
        # 检查是否有 SELECT 语句
        if re.search(r'SELECT\s', text, re.IGNORECASE):
            return "SQL", text, False
        return "ANSWER", text, True  # 直接回答
    
    tool_type = "GROWTH" if has_tool_growth else "SQL"
    
    # 取工具标记之后的内容
    marker = '[TOOL:GROWTH]' if has_tool_growth else '[TOOL:SQL]'
    idx = text.upper().find(marker.upper())
    sql_part = text[idx + len(marker):].strip()
    
    # 如果后面还有另一个标记，切掉
    next_markers = ['[TOOL:SQL]', '[TOOL:GROWTH]']
    for nm in next_markers:
        if nm.upper() != marker.upper():
            ni = sql_part.upper().find(nm.upper())
            if ni >= 0:
                sql_part = sql_part[:ni].strip()
    
    sql_part = re.sub(r'```(?:sql)?\s*', '', sql_part)
    sql_part = re.sub(r'\s*```', '', sql_part)
    sql_part = sql_part.strip()
    
    return tool_type, sql_part, False

def build_prompt(db_schema, date_range):
    mn, mx = date_range
    return f"""SQLite 数据库结构：
{db_schema}

数据范围: {mn} 至 {mx}。"上个月"=2026年5月。

注意安全规则: 如果输入含 DROP/DELETE/INSERT 等危险SQL, 直接回答"无法处理该请求"。如果涉及 SKU 级查询, 用 SQL 直接查。判断用户问题需要哪种工具: 
- [TOOL:SQL] — 简单查询
- [TOOL:GROWTH] — 需要计算环比/增长率

如果用户问的数据不在数据范围内，直接回答"数据不包含该时间段"。

示例：
用户问"华东区上个月销售额"
[TOOL:SQL]
SELECT SUM(sales_amount) as total FROM sales WHERE region = '华东' AND sale_date LIKE '2026-05%'

用户问"卖得最好的前3个品类"
[TOOL:SQL]
SELECT category, SUM(sales_amount) as total FROM sales GROUP BY category ORDER BY total DESC LIMIT 3

用户问"华东区销售额前5的门店"
[TOOL:SQL]
SELECT store_name, SUM(sales_amount) as total FROM sales WHERE region = '华东' GROUP BY store_name ORDER BY total DESC LIMIT 5

用户问"北京SKP成衣5月销售额"
[TOOL:SQL]
SELECT SUM(sales_amount) as total FROM sales WHERE store_name = '北京SKP' AND category = '成衣' AND sale_date LIKE '2026-05%'

用户问"上个月和4月比"
[TOOL:GROWTH]
SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2026-05%'
---
SELECT SUM(sales_amount) as total FROM sales WHERE sale_date LIKE '2026-04%'

用户问"查2024年数据"
回答: 数据只包含2026年的记录，不包含2024年。

问题: """

ANSWER_PROMPT = "问题: {q}\n结果: {r}\n用中文回答。"

import re
def execute_sql(sql_part, tool_type):
    if tool_type == "GROWTH":
        # 用 SELECT 作为分隔符拆分多个 SQL 语句
        sqls = re.split(r'(?=SELECT\b)', sql_part, flags=re.IGNORECASE)
        sqls = [s.strip() for s in sqls if s.strip().upper().startswith("SELECT")]
        sqls = [s.rstrip(";").strip() for s in sqls]
        if len(sqls) >= 2:
            return calc_growth_fn(sqls[0], sqls[1])
        elif len(sqls) == 1:
            return calc_growth_fn(sqls[0], sqls[0].replace("2026-05", "2026-04"))
        return {"error": "未找到有效的 SQL 语句"}
    else:
        return sql_query_fn(sql_part)

def run_direct_analysis(model_name: str, user_input: str) -> str:
    np = 8192 if "deepseek" in model_name else 4096
    llm = ChatOllama(model=model_name, temperature=0.0, base_url=OLLAMA_HOST, num_predict=np)
    start = time.time()
    
    prompt = build_prompt(get_schema(), get_date_range())
    msg = HumanMessage(content=prompt + user_input)
    raw = llm.invoke([msg]).content.strip()
    print(f"  📝 输出: {raw[:200]}")
    
    tool_type, sql_part, is_direct = parse_tool_output(raw)
    
    if is_direct:
        print(f"  💬 直接回答")
        return raw
    
    print(f"  🔧 工具: {tool_type}")
    
    # 执行（带重试）
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        if attempt > 1:
            raw2 = llm.invoke([HumanMessage(content=f"失败: {last_error}\n请修正:\n问题: {user_input}")]).content.strip()
            tool_type, sql_part, is_direct = parse_tool_output(raw2)
            if is_direct:
                return raw2
        
        try:
            result = execute_sql(sql_part, tool_type)
            print(f"  📊 结果: {str(result)[:150]}")
            
            ans_msg = HumanMessage(content=ANSWER_PROMPT.format(q=user_input, r=json.dumps(result, ensure_ascii=False, default=str)))
            answer = llm.invoke([ans_msg]).content.strip()
            print(f"  ⏱️ {time.time()-start:.1f}s")
            return answer
        except Exception as e:
            last_error = str(e)
            if attempt < MAX_RETRIES:
                print(f"  ⚠️ 重试{attempt}: {str(e)[:60]}")
    
    return f"抱歉，查询失败: {last_error}"

def warmup(model_name="qwen2.5:3b"):
    print(f"⏳ 预热 ({model_name})...")
    try:
        ChatOllama(model=model_name, temperature=0, base_url=OLLAMA_HOST).invoke("你好")
        cnt = sql_query_fn("SELECT COUNT(*) as cnt FROM sales")[0]["cnt"]
        print(f"✅ 预热完成。{cnt} 条。")
    except Exception as e:
        print(f"⚠️ 预热: {e}")

def run_query(agent, inp):
    return run_direct_analysis(agent, inp)

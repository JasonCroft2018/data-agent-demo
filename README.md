# DataAgent Demo — 自然语言数据分析助手

> 说人话查数据，秒级出答案。  
> 输入"华东区上个月总销售额"，Agent 自动写 SQL、查数据库、返回中文答案。

---

## 效果

```
👉 华东区上个月总销售额
💎 华东区上个月的总销售额为 2,658,309.48 元
⏱️ 5s

👉 卖得最好的前3个品类
💎 1. 腕表  2. 成衣  3. 包袋
⏱️ 10s

👉 环比上个月增长了多少
💎 环比增长 64.07%，从 4,278,187.13 增长到 7,019,182.35
⏱️ 7s
```

## 快速开始

```bash
# 1. 克隆
git clone https://github.com/<你的用户名>/data-agent-demo.git
cd data-agent-demo

# 2. 安装依赖
pip install -r requirements.txt

# 3. 确保 Ollama 在运行，并已拉取模型
ollama pull qwen2.5:3b

# 4. 生成模拟数据（1000 条零售销售记录）
python3 db/seed_data.py

# 5. 运行单元测试
python3 tests/test_tools.py

# 6. 启动！
python3 main.py
```

## 架构

```
用户（自然语言）
    ↓
LLM（Qwen 2.5:3b）→ 生成 SQL
    ↓
SQL 执行引擎（安全检测 → SQL修复 → 执行）
    ↓
结果 → LLM 组织中文回答
    ↓
答案
```

| 层 | 组件 | 说明 |
|:---|:-----|:------|
| LLM | Qwen 2.5:3b / DeepSeek-r1:14b | Ollama 本地运行，零 API 成本 |
| SQL 引擎 | `sql_query.py` | 内置安全检测只允许 SELECT + 自动修复 LLM 常见错误 |
| 工具 | `calc_growth.py` | 环比计算、聚合统计 |
| 数据库 | SQLite，1000 条模拟零售数据 | 5 个区域、12 个门店、5 个品类 |

## 功能

| 查询类型 | 示例 | 状态 |
|:---------|:-----|:----:|
| 简单查询 | "上个月总销售额" | ✅ |
| 多条件过滤 | "上海国金中心5月包袋销售额" | ✅ |
| TOP N 排行 | "卖得最好的前3个品类" | ✅ |
| 环比计算 | "环比上个月增长了多少" | ✅ |
| 友好报错 | "查一下2024年的数据" | ✅ |
| 模糊查询 | "上个月情况怎么样" | ✅ |

## 模型选择

| 模型 | 速度 | 理解力 | 适用场景 |
|:-----|:----:|:------:|:---------|
| `qwen2.5:3b` | 🟢 5-10s | 🟡 中等 | 开发调试、简单查询（默认） |
| `deepseek-r1:14b` | 🟡 60s+ | 🟢 强 | 复杂查询、最终验证 |

```bash
# 默认使用 Qwen（效率优先）
python3 main.py

# 切换 DeepSeek（深度理解）
AGENT_MODEL=deepseek-r1:14b python3 main.py

# CLI 中输入 model 可实时切换
```

## 测试

```bash
# 单元测试（7 个用例，覆盖工具函数）
python3 tests/test_tools.py

# Golden Dataset 回归测试（20 条用例）
python3 tests/run_golden.py
```

测试通过率：**85%**（17/20），平均响应 **8.9s**。

## 项目结构

```
data-agent-demo/
├── main.py              CLI 入口
├── agent.py             核心逻辑（SQL 生成 → 执行 → 回答）
├── tools/
│   ├── sql_query.py     SQL 执行引擎（安全检测 + 自动修复）
│   └── calc_growth.py   环比计算工具
├── db/
│   ├── schema.sql       数据库结构
│   └── seed_data.py     模拟数据生成器
├── tests/
│   ├── test_tools.py    单元测试
│   └── run_golden.py    回归测试
├── requirements.txt
└── README.md
```

## 自定义

### 用自己的数据

```bash
# 1. 准备你的 CSV 文件
# 2. 修改 db/seed_data.py 或直接替换 data/sales.db
# 3. 数据库需包含字段：store_name, region, category, sales_amount, sales_quantity, sale_date
```

### 替换 LLM 模型

在 `agent.py` 中修改 `run_direct_analysis()` 的模型名参数即可。

## 许可证

MIT © 2026 Jason Croft
# NextStep — Agent 能力构建项目

> 从大数据架构师到 Agent 架构师的 30 天冲刺

## 目录结构

```
NextStep/
├── README.md                     ← 本文档
├── mcp_servers/                  ← MCP Server 实现（事项一）
│   ├── weather_server.py         ─ 天气查询 MCP Server
│   ├── file_search_server.py     ─ 文件搜索 MCP Server
│   ├── test_mcp.py               ─ MCP 连接测试脚本
│   └── mcp_agent_integration.py  ─ MCP + Agent 集成演示
├── evaluation/                   ← 评测体系（事项二 + 事项三）
│   ├── evaluate.py               ─ LLM-as-Judge 评测 + 质量门禁
│   └── report.json               ─ 评测报告输出
└── .venv/                        ─ Python 虚拟环境
```

## 已完成的事项

### ✅ 事项一：MCP 协议实战（2天 → 实际 1 天）

两个 MCP Server + 完整集成演示：

| Server | 工具 | 调用方式 |
|--------|------|----------|
| weather_server.py | get_weather / get_forecast | stdio + jsonrpc |
| file_search_server.py | search_files / count_lines | stdio + jsonrpc |

**验证结果**：
```bash
# 测试 MCP Server
python3.12 mcp_servers/test_mcp.py

# 完整链路：MCP → LLM → 自然语言回答
python3.12 -m evaluation.evaluate  # 包含评测
```

### ✅ 事项二：评测体系搭建（3天 → 实际 1 天）

| 组件 | 说明 |
|------|------|
| 20 条 Golden Dataset | 基于课题30 数据分析 Agent |
| LLM-as-Judge 评测 | Qwen2.5:3b 作为 Judge 模型 |
| 关键词匹配评测 | 快速模式（不需要 LLM） |

### ✅ 事项三：质量门禁 CMMI 代码化（1天 → 实际 0.5 天）

```python
GATES = {
    "pass_rate": 0.8,      # 通过率 ≥ 80%
    "avg_score": 7.0,       # 平均分 ≥ 7/10
    "hallucination": 0.1,   # 幻觉率 ≤ 10%
}
```

质量门禁输出示例：
- ✅ 通过场景：process=True
- ❌ 不通过场景：process=False + 具体原因

## 运行方式

### 环境要求
- Python 3.12
- Ollama (qwen2.5:3b)
- 虚拟环境: `source .venv/bin/activate`

### 启动 Ollama
```bash
open -a Ollama  # 或 ollama serve
```

### 运行评测
```bash
source .venv/bin/activate
python3.12 evaluation/evaluate.py
```

### 测试 MCP
```bash
source .venv/bin/activate
python3.12 mcp_servers/test_mcp.py
```

## 面试话术（三句话）

1. **MCP 标准化接口**：实现了 MCP 协议的天气查询和文件搜索 Server，Agent 通过标准化 jsonrpc 接口调用工具，无需自定义适配层。

2. **LLM-as-Judge 评测体系**：基于 20 条 Golden Dataset + Qwen Judge 自动评分，通过率 + 质量门禁双重保障。

3. **CMMI 质量门禁代码化**：将 CMMI L5 度量思想落地为可自动化执行的代码门禁（通过率 ≥ 80%，平均分 ≥ 7/10）。

## 关联项目
- 课题30 Agent MVP：数据分析 Agent Demo（Golden Dataset 来源）
- 课题32 MCP & 评测体系：本项目的完整日志和过程产出物

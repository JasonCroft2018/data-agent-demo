"""
LangGraph Agent × MCP 集成演示
先通过 MCP 获取数据，再用 LLM 加工
"""
import asyncio, os
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_ollama import ChatOllama

# 强制 ollama 客户端用正确地址
os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"

async def call_mcp_tool(server_cmd, server_args, tool_name, tool_args):
    """通过 MCP 协议调用工具，返回结果文本"""
    server_params = StdioServerParameters(command=server_cmd, args=server_args)
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, tool_args)
            return result.content[0].text

async def main():
    print("=" * 55)
    print("  LangGraph Agent × MCP 集成演示")
    print("=" * 55)
    
    SERVER = ["python3.12", "/Users/zhangjie/Documents/NextStep/mcp_servers/weather_server.py"]
    
    # 1. 通过 MCP 获取天气数据
    print("\n[1/3] 通过 MCP 获取数据...")
    
    weather = await call_mcp_tool("python3.12", SERVER[1:], "get_weather", {"city": "南京"})
    print(f"   🌤 {weather}")
    
    forecast = await call_mcp_tool("python3.12", SERVER[1:], "get_forecast", {"city": "上海", "days": 3})
    print(f"   📅 {forecast.split(chr(10))[0]}...")
    
    # 2. 用 ollama python 库直接调用
    print("\n[2/3] 直接调用 Ollama API...")
    import ollama
    response = ollama.chat(
        model="qwen2.5:3b",
        messages=[{
            "role": "user",
            "content": f"""你是一个天气助手。根据以下数据用自然语言回答。

当前天气：{weather}
未来预报：{forecast}

用户问：南京今天天气怎么样？上海未来几天要带伞吗？"""
        }]
    )
    answer = response["message"]["content"]
    print(f"   🤖 {answer}")
    
    # 3. 用 LangChain ChatOllama 调用
    print("\n[3/3] 用 LangChain ChatOllama 调用...")
    llm = ChatOllama(model="qwen2.5:3b", base_url="http://127.0.0.1:11434", temperature=0.3)
    resp = llm.invoke(f"用一句话总结：{weather}，{forecast.split(chr(10))[0]}")
    print(f"   🤖 {resp.content}")
    
    print(f"\n{'='*55}")
    print("  ✅ MCP + Agent 集成演示完成")
    print(f"{'='*55}")

if __name__ == "__main__":
    asyncio.run(main())

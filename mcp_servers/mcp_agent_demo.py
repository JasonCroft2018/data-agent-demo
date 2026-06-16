"""
LangGraph Agent 通过 MCP 协议调用工具
演示：Agent 通过 MCP Client 调用 MCP Server
"""
import asyncio, json, os
from langgraph.graph import StateGraph, MessagesState
from langgraph.prebuilt import ToolNode
from langchain_ollama import ChatOllama
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# 全局 MCP 客户端
mcp_session = None

async def init_mcp():
    """初始化 MCP 客户端，连接两个 Server"""
    global mcp_session
    
    # 启动 weather_server
    server_params = StdioServerParameters(
        command="python3.12",
        args=["/Users/zhangjie/Documents/NextStep/mcp_servers/weather_server.py"]
    )
    
    transport = await stdio_client(server_params)
    read, write = transport
    session = await ClientSession(read, write).__aenter__()
    await session.initialize()
    mcp_session = session
    print("✅ MCP Client 已连接 weather_server")
    return session

async def get_weather_tool(city: str) -> str:
    """通过 MCP 协议调用天气查询"""
    result = await mcp_session.call_tool("get_weather", {"city": city})
    return result.content[0].text

async def get_forecast_tool(city: str, days: int = 3) -> str:
    """通过 MCP 协议调用天气预报"""
    result = await mcp_session.call_tool("get_forecast", {"city": city, "days": days})
    return result.content[0].text

async def main():
    print("=" * 50)
    print("MCP Agent Demo — 通过 MCP 协议调用外部工具")
    print("=" * 50)
    
    # 1. 初始化 MCP 连接
    session = await init_mcp()
    
    # 2. 获取 MCP 暴露的工具列表
    tools_result = await session.list_tools()
    print(f"\n📋 MCP Server 暴露的工具:")
    for tool in tools_result.tools:
        print(f"   - {tool.name}: {tool.description}")
    
    # 3. 直接调用测试
    print("\n\n🔍 测试调用 get_weather(南京):")
    weather = await get_weather_tool("南京")
    print(f"   → {weather}")
    
    print("\n🔍 测试调用 get_forecast(上海, 2):")
    forecast = await get_forecast_tool("上海", 2)
    print(f"   → {forecast}")
    
    # 4. 用 LLM 通过 MCP 工具回答问题（LangGraph 集成）
    print("\n\n🤖 通过 LangGraph Agent 调用 MCP 工具:")
    llm = ChatOllama(model="qwen2.5:3b", base_url="http://127.0.0.1:11434")
    
    response = llm.invoke(
        f"用户问：南京今天天气怎么样？\n"
        f"工具返回：{weather}\n"
        f"请用自然语言回答用户。"
    )
    print(f"   Agent: {response.content}")
    
    # 5. 清理
    await session.__aexit__(None, None, None)
    print("\n✅ MCP 连接已关闭")

if __name__ == "__main__":
    asyncio.run(main())

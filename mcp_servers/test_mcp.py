"""
MCP 完整链路测试
1. 启动 MCP Server（子进程）
2. MCP Client 连接并初始化
3. 发现工具列表
4. 调用工具
5. 关闭连接
"""
import asyncio, json, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def test_server(name: str, command: str, args: list):
    print(f"\n{'='*50}")
    print(f"测试 MCP Server: {name}")
    print(f"{'='*50}")
    
    server_params = StdioServerParameters(command=command, args=args)
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                print("✅ 连接成功")
                
                # 工具列表
                tools = await session.list_tools()
                print(f"\n📋 暴露 {len(tools.tools)} 个工具:")
                for t in tools.tools:
                    print(f"   - {t.name}: {t.description}")
                
                # 调用第一个工具
                if tools.tools:
                    first = tools.tools[0]
                    params = {}
                    props = first.inputSchema.get("properties", {})
                    for k in props:
                        if isinstance(props[k], dict):
                            params[k] = props[k].get("default", "test")
                        else:
                            params[k] = "test"
                    
                    print(f"\n🔍 调用 {first.name}:")
                    result = await session.call_tool(first.name, params)
                    for c in result.content:
                        print(f"   → {c.text[:200]}")
                
                print("\n✅ 测试完成")
                return True
    except Exception as e:
        print(f"❌ 失败: {e}")
        return False

async def main():
    servers = [
        ("天气查询 Server",
         "python3.12",
         ["/Users/zhangjie/Documents/NextStep/mcp_servers/weather_server.py"]),
        ("文件搜索 Server",
         "python3.12",
         ["/Users/zhangjie/Documents/NextStep/mcp_servers/file_search_server.py"]),
    ]
    
    results = []
    for name, cmd, args in servers:
        ok = await test_server(name, cmd, args)
        results.append((name, ok))
    
    print(f"\n{'='*50}")
    print("测试汇总:")
    for name, ok in results:
        print(f"  {'✅' if ok else '❌'} {name}")

if __name__ == "__main__":
    asyncio.run(main())

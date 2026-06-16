"""
MCP Server — 天气查询服务
Python mcp SDK v1.27.x
"""
import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

app = Server("weather-server")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="get_weather",
            description="获取指定城市的当前天气信息",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名，如 南京、上海"}
                },
                "required": ["city"]
            }
        ),
        Tool(
            name="get_forecast",
            description="获取指定城市未来几天的天气预报",
            inputSchema={
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "城市名"},
                    "days": {"type": "integer", "description": "预报天数", "default": 3}
                },
                "required": ["city"]
            }
        ),
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "get_weather":
        city = arguments.get("city", "南京")
        return [TextContent(type="text", text=f"{city}：晴天，25°C，湿度60%，东南风3级")]
    elif name == "get_forecast":
        city = arguments.get("city", "南京")
        days = min(arguments.get("days", 3), 7)
        forecasts = [
            "6月17日：晴 22-28°C",
            "6月18日：多云 21-27°C",
            "6月19日：小雨 20-25°C",
            "6月20日：阴 19-24°C",
            "6月21日：晴 23-29°C",
        ][:days]
        return [TextContent(type="text", text=f"{city}未来{days}天预报：\n" + "\n".join(forecasts))]
    raise ValueError(f"Unknown tool: {name}")

async def main():
    async with stdio_server() as (read, write):
        await app.run(
            read, write,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())

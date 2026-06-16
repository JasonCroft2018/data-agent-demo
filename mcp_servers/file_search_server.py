"""
MCP Server — 本地文件搜索服务
"""
import asyncio, os, glob
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

app = Server("file-search-server")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_files",
            description="在指定目录中搜索文件名包含关键词的文件",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "directory": {"type": "string", "description": "搜索目录", "default": "."},
                    "pattern": {"type": "string", "description": "文件匹配模式", "default": "*"}
                },
                "required": ["keyword"]
            }
        ),
        Tool(
            name="count_lines",
            description="统计指定文件的行数",
            inputSchema={
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "文件路径"}
                },
                "required": ["filepath"]
            }
        ),
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "search_files":
        keyword = arguments["keyword"]
        directory = arguments.get("directory", ".")
        pattern = arguments.get("pattern", "*")
        search_path = os.path.join(directory, pattern)
        matches = []
        for f in glob.glob(search_path, recursive=True):
            if os.path.isfile(f) and keyword.lower() in os.path.basename(f).lower():
                matches.append(f)
        if not matches:
            return [TextContent(type="text", text=f"未找到包含 '{keyword}' 的文件")]
        result = f"找到 {len(matches)} 个匹配文件：\n" + "\n".join(matches[:20])
        if len(matches) > 20:
            result += f"\n... 及另外 {len(matches)-20} 个"
        return [TextContent(type="text", text=result)]
    elif name == "count_lines":
        filepath = arguments["filepath"]
        if not os.path.exists(filepath):
            return [TextContent(type="text", text=f"文件不存在: {filepath}")]
        with open(filepath, "r") as f:
            lines = f.readlines()
        return [TextContent(type="text", text=f"{filepath}: {len(lines)} 行")]

async def main():
    async with stdio_server() as (read, write):
        await app.run(read, write, app.create_initialization_options())

if __name__ == "__main__":
    asyncio.run(main())

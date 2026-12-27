"""MCP server for a single synthetic customer, connected via stdio."""

import asyncio

from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, ToolAnnotations

from orders import Lookup, Result, lookup

server = Server("aim-orders", version="1.0.0")
tool = Tool(
    name="get_order_status",
    description=(
        "Tra trạng thái và ngày giao dự kiến của một đơn thuộc khách hiện tại. "
        "Chỉ gọi khi có mã đơn và khách yêu cầu tra cứu. "
        "Nếu thiếu mã, hỏi lại. Chuyển yêu cầu sửa, hủy hoặc hoàn tiền cho nhân viên. "
        "Nếu outcome khác found, không suy đoán trạng thái hay ngày giao."
    ),
    inputSchema=Lookup.model_json_schema(),
    outputSchema=Result.model_json_schema(mode="serialization"),
    annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                idempotentHint=True, openWorldHint=False),
)


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [tool]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> dict:
    if name != tool.name:
        raise ValueError("Công cụ không được hỗ trợ")
    # Identity belongs to the demo session, never to caller-supplied arguments.
    result = lookup(Lookup.model_validate(arguments), customer="demo")
    return result.model_dump(mode="json")


async def main():
    async with stdio_server() as streams:
        await server.run(*streams, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())

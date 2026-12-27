"""Launch a local MCP server, discover its tool and request a draft for review."""

import asyncio
import json
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from orders import Lookup, Result
from pydantic import ValidationError


@asynccontextmanager
async def connect():
    params = StdioServerParameters(
        command=sys.executable, args=["-B", str(Path(__file__).with_name("server.py").resolve())]
    )
    async with stdio_client(params) as streams:
        async with ClientSession(*streams, read_timeout_seconds=timedelta(seconds=10)) as session:
            info = await session.initialize()
            print("initialize", info.serverInfo.name, info.serverInfo.version, info.protocolVersion)
            tools = (await session.list_tools()).tools
            print("tools/list", [tool.name for tool in tools])
            yield session, tools


def draft(result: Result) -> str:
    if result.outcome != "found":
        return {
            "unavailable": "Không thể tra cứu đơn này. Vui lòng kiểm tra lại mã đơn.",
            "carrier_down": "Chuyển nhân viên kiểm tra vì hệ thống vận chuyển tạm ngừng.",
            "conflict": "Chuyển nhân viên xác minh vì hai nguồn chưa thống nhất.",
        }[result.outcome]
    if result.status == "delivered":
        return "Đơn đã được giao."
    if result.status != "in_transit":
        raise ValueError("Thiếu trạng thái đã xác minh")
    eta = result.eta
    return "Đơn đang vận chuyển. " + (
        f"Dự kiến giao ngày {eta:%d/%m/%Y}." if eta else "Hiện chưa có ngày giao dự kiến."
    )


async def main(ids):
    async with connect() as (session, tools):
        tool = next(t for t in tools if t.name == "get_order_status")
        for order_id in ids:
            reply = await session.call_tool(tool.name, {"order_id": order_id})
            try:
                logged_id = Lookup(order_id=order_id).order_id
            except ValidationError:
                logged_id = "[invalid]"
            print("tools/call", json.dumps({
                "name": tool.name, "arguments": {"order_id": logged_id},
                "isError": reply.isError, "structuredContent": reply.structuredContent,
            }, ensure_ascii=False))
            if reply.isError:
                print("Không tạo nháp. Chỉ gửi order_id gồm một chữ A-Z và hai số, ví dụ A12.")
                continue
            print("Nháp chờ duyệt ·", draft(Result.model_validate(reply.structuredContent)))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:] or ["A12", "A13", "A14", "A15", "A16", "x"]))

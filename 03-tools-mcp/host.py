"""One bounded Messages API tool turn. Trust the host's scope, never model arguments."""
import asyncio
import json
from collections import Counter

import httpx
from pydantic import ValidationError

from orders import Lookup, Result

NAME = "get_order_status"
INVALID = "Chỉ gửi order_id gồm một chữ A-Z và hai số, ví dụ A12. Bỏ các trường khác."
DENIED = "Chỉ được tra cứu đơn. Chuyển yêu cầu sửa, hủy hoặc hoàn tiền cho nhân viên."
MAX_CALLS = 4
MAX_CHARS = 240


def request(model, messages, tool):
    """Use the audited local schema even if a server proposes extra parameters."""
    if tool.name != NAME or tool.inputSchema != Lookup.model_json_schema():
        raise ValueError("Unexpected MCP contract")
    # Keep provider schema portable. Enforce length and pattern at both trust boundaries.
    schema = Lookup.model_json_schema()
    schema["properties"]["order_id"] = {"type": "string", "description": INVALID}
    return {
        "model": model, "max_tokens": 512, "messages": messages,
        "tools": [{"name": NAME, "description": tool.description,
                   "input_schema": schema, "strict": True}],
        "tool_choice": {"type": "auto"},
    }


def policy(name, args, approved_ids):
    if name != NAME:
        return "deny", DENIED
    try:
        order = Lookup.model_validate(args)
    except ValidationError:
        return "deny", INVALID
    if order.order_id not in approved_ids:
        return "ask", "Hỏi khách xác nhận mã đơn trước khi tra cứu."
    return "allow", order


def result(call_id, text, error=True):
    return {"type": "tool_result", "tool_use_id": call_id, "is_error": error,
            "content": text if len(text) <= MAX_CHARS else text[:MAX_CHARS - 1] + "…"}


async def execute(session, call, approved_ids, counts):
    cid = call["id"]
    decision, value = policy(call["name"], call["input"], approved_ids)
    if decision != "allow":
        return result(cid, f"{decision}: {value}")
    oid = value.order_id
    counts[oid] += 1
    if counts[oid] > 1:
        return result(cid, "Đã tra mã này trong lượt. Dùng kết quả trước.")
    try:
        reply = await session.call_tool(NAME, value.model_dump())
        if reply.isError:
            return result(cid, "Server từ chối. Kiểm tra mã và quyền với nhân viên.")
        order = Result.model_validate(reply.structuredContent)
    except Exception:
        # A broken connection or malformed reply must not drop sibling results.
        return result(cid, "Không xác minh được phản hồi MCP. Chuyển nhân viên kiểm tra.")
    if order.outcome != "found":
        return result(cid, {
            "unavailable": "Không thể tra cứu. Kiểm tra mã với khách, không tự thử lại.",
            "carrier_down": "Hãng tạm ngừng. Dừng thử và chuyển nhân viên.",
            "conflict": "Hai nguồn mâu thuẫn. Chuyển nhân viên xác minh.",
        }[order.outcome])
    return result(cid, json.dumps({"order_id": oid, "status": order.status,
                                   "eta": order.eta}, default=str), False)


async def next_message(session, blocks, approved_ids):
    calls = [b for b in blocks if b["type"] == "tool_use"]
    counts = Counter()
    if len(calls) > MAX_CALLS:
        results = [result(c["id"], "Tối đa 4 lần gọi. Tách yêu cầu.") for c in calls]
    else:
        results = await asyncio.gather(*(execute(session, c, approved_ids, counts)
                                         for c in calls))
    return {"role": "user", "content": list(results)}


async def send(client: httpx.AsyncClient, payload):
    """Caller supplies an authenticated client or an offline test transport."""
    response = await client.post("https://api.anthropic.com/v1/messages",
                                 headers={"anthropic-version": "2023-06-01"},
                                 json=payload, timeout=20)
    response.raise_for_status()
    return response.json()


async def turn(client, model, prompt, session, tool, approved_ids):
    """Allow one tool round and one synthesis request."""
    history = [{"role": "user", "content": prompt}]
    response = await send(client, request(model, history, tool))
    if response["stop_reason"] != "tool_use":
        return response
    blocks = response["content"]
    followup = await next_message(session, blocks, approved_ids)
    response = await send(client, request(model, history + [
        {"role": "assistant", "content": blocks}, followup], tool))
    if response["stop_reason"] == "tool_use":
        raise RuntimeError("Stop for human review: tool turn budget exhausted")
    return response

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import AsyncMock, Mock, patch

import httpx

from client import connect
from host import MAX_CHARS, NAME, next_message, result, turn
from orders import CarrierUnavailable, Lookup, lookup


def call(cid, oid, name=NAME):
    return {"type": "tool_use", "id": cid, "name": name, "input": {"order_id": oid}}


class HostTests(unittest.IsolatedAsyncioTestCase):
    async def test_denied_before_dispatch(self):
        session = AsyncMock()
        blocks = [call("ask", "A16"), call("write", "A12", "delete_order"),
                  call("bad", "A123"), call("spoof", "A12")]
        blocks[-1]["input"]["customer"] = "other"
        results = (await next_message(session, blocks, {"A12"}))["content"]
        self.assertEqual([r["content"].split(":")[0] for r in results], ["ask"] + ["deny"]*3)
        self.assertTrue(all(r["is_error"] for r in results))
        session.call_tool.assert_not_awaited()
        for r in results:
            print(r["tool_use_id"], r["content"], "MCP calls=0")

    async def test_budget_and_bad_reply(self):
        session = AsyncMock()
        session.call_tool.side_effect = TimeoutError("sensitive fixture")
        calls = [call(str(i), "A12") for i in range(5)]
        self.assertEqual(len((await next_message(session, calls, {"A12"}))["content"]), 5)
        session.call_tool.assert_not_awaited()
        items = (await next_message(session, calls[:2], {"A12"}))["content"]
        session.call_tool.assert_awaited_once()
        self.assertTrue(all(r["is_error"] for r in items))
        self.assertNotIn("sensitive fixture", str(items))
        self.assertEqual(len(result("size", "X" * 500)["content"]), MAX_CHARS)

    async def test_parallel_messages(self):
        # Messages API fixture, with actual MCP subprocess and parallel calls.
        blocks = [call("eta", "A16"), call("bad", "x"), call("owner", "A13"),
                  call("down", "A14")]
        requests = []

        def transport(req):
            self.assertEqual(req.url.path, "/v1/messages")
            requests.append(json.loads(req.content))
            if len(requests) == 1:
                return httpx.Response(200, json={"stop_reason": "tool_use", "content": blocks})
            return httpx.Response(200, json={"stop_reason": "end_turn", "content": []})

        async with connect() as (session, tools):
            async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
                await turn(client, "claude-sonnet-5-5", "Tra từng đơn đã xác nhận.",
                           session, tools[0], {"A16", "A13", "A14"})
        self.assertEqual(len(requests), 2)
        for req in requests:
            self.assertEqual(req["tool_choice"], {"type": "auto"})
            self.assertEqual([t["name"] for t in req["tools"]], [NAME])
            self.assertTrue(req["tools"][0]["strict"])
        messages = requests[-1]["messages"]
        self.assertEqual([m["role"] for m in messages], ["user", "assistant", "user"])
        self.assertEqual(messages[1]["content"], blocks)
        items = messages[2]["content"]
        self.assertEqual([r["tool_use_id"] for r in items], [b["id"] for b in blocks])
        self.assertEqual([r["is_error"] for r in items], [False, True, True, True])
        self.assertTrue(all(r["type"] == "tool_result" for r in items))
        self.assertIn("A12", items[1]["content"])
        self.assertEqual(json.loads(items[0]["content"])["eta"], "2030-05-10")
        print("Messages fixture + MCP stdio:", json.dumps(requests[-1], ensure_ascii=False, indent=2))

    async def test_redaction(self):
        marker = "synthetic-private-marker"
        out = StringIO()
        with redirect_stdout(out):
            async with connect() as (session, _):
                reply = await session.call_tool(NAME, {"order_id": "A12", "token": marker})
                self.assertTrue(reply.isError)
                self.assertIn("order_id", reply.content[0].text)
                self.assertNotIn(marker, reply.model_dump_json())
                msg = await next_message(session, [call("invalid", marker)], set())
        self.assertNotIn(marker, out.getvalue() + str(msg))

    @patch("orders.time.sleep")
    def test_retry_after(self, sleep):
        read = Mock(side_effect=[CarrierUnavailable(.3), ("in_transit", None)])
        self.assertEqual(lookup(Lookup(order_id="A12"), customer="demo", read=read).attempts, 2)
        sleep.assert_called_once_with(.3)
        read = Mock(side_effect=CarrierUnavailable(60))
        self.assertEqual(lookup(Lookup(order_id="A12"), customer="demo", read=read).attempts, 1)
        read.assert_called_once()

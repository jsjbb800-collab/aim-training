import asyncio
import unittest
from unittest.mock import Mock, call

from client import connect, draft
from orders import CarrierUnavailable, Lookup, Result, lookup


class BackendTests(unittest.TestCase):
    def test_wrong_owner_and_missing_order_do_not_contact_carrier(self):
        read = Mock()
        for key in ("A13", "Z99"):
            result = lookup(Lookup(order_id=key), customer="demo", read=read)
            self.assertEqual(result, Result(outcome="unavailable", attempts=0))
        read.assert_not_called()

    def test_known_order_also_requires_owner(self):
        read = Mock()
        result = lookup(Lookup(order_id="A12"), customer="other", read=read)
        self.assertEqual(result.outcome, "unavailable")
        read.assert_not_called()

    def test_stop_after_two_503s(self):
        read = Mock(side_effect=CarrierUnavailable)
        result = lookup(Lookup(order_id="A14"), customer="demo", read=read)
        self.assertEqual(result, Result(outcome="carrier_down", attempts=2))
        self.assertEqual(read.call_args_list, [call("A14"), call("A14")])

    def test_retry_recovers(self):
        read = Mock(side_effect=[CarrierUnavailable, ("in_transit", None)])
        result = lookup(Lookup(order_id="A12"), customer="demo", read=read)
        self.assertEqual(result, Result(outcome="found", status="in_transit", attempts=2))
        self.assertEqual(read.call_count, 2)

    def test_delivered_is_not_an_estimate(self):
        read = Mock(return_value=("delivered", None))
        result = lookup(Lookup(order_id="A15"), customer="demo", read=read)
        self.assertEqual(draft(result), "Đơn đã được giao.")
        read.assert_called_once_with("A15")


class ProtocolTests(unittest.TestCase):
    def test_stdio(self):
        asyncio.run(self.check_session())

    async def check_session(self):
        async with connect() as (session, tools):
            self.assertEqual([t.name for t in tools], ["get_order_status"])
            tool = tools[0]
            self.assertTrue(tool.annotations.readOnlyHint)
            self.assertFalse(tool.inputSchema["additionalProperties"])
            self.assertEqual(tool.inputSchema["required"], ["order_id"])
            self.assertIsNotNone(tool.outputSchema)

            cases = [
                ("A12", "found", 1, None, "Hiện chưa có ngày giao"),
                ("A13", "unavailable", 0, None, "Không thể tra cứu"),
                ("Z99", "unavailable", 0, None, "Không thể tra cứu"),
                ("A14", "carrier_down", 2, None, "Chuyển nhân viên"),
                ("A15", "conflict", 1, None, "Chuyển nhân viên"),
                ("A16", "found", 1, "2030-05-10", "10/05/2030"),
            ]
            for key, outcome, attempts, eta, message in cases:
                with self.subTest(order_id=key):
                    reply = await session.call_tool(tool.name, {"order_id": key})
                    self.assertFalse(reply.isError)
                    self.assertEqual(reply.structuredContent, {
                        "outcome": outcome, "attempts": attempts, "eta": eta,
                        "status": "in_transit" if outcome == "found" else None,
                    })
                    self.assertNotIn("hoàn tiền", str(reply.content))
                    self.assertIn(message, draft(Result.model_validate(reply.structuredContent)))
            for name, args in [
                (tool.name, {}),
                (tool.name, {"order_id": 12}),
                (tool.name, {"order_id": "A12\n"}),
                (tool.name, {"order_id": "A12 và hủy đơn"}),
                (tool.name, {"order_id": "A13", "customer": "other"}),
                ("refund_order", {"order_id": "A12"}),
            ]:
                with self.subTest(name=name, arguments=args):
                    reply = await session.call_tool(name, args)
                    self.assertTrue(reply.isError)
                    self.assertIsNone(reply.structuredContent)
                    reason = reply.content[0].text
                    self.assertIn("order_id" if name == tool.name else "get_order_status", reason)
                    print("REJECT", name, repr(args), f"isError={reply.isError}", reason)

import unittest

from agent.search import PolicySearch
from agent.tools import ToolError, Toolbox


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.tools = Toolbox()

    def test_finds_orders_by_first_name(self):
        orders = self.tools.run("find_orders", {"customer": "omar"})
        self.assertEqual([o["id"] for o in orders], ["ORD-1002"])

    def test_reports_what_is_missing(self):
        for name, arguments in [("find_orders", {"customer": "Nobody"}), ("find_orders", {"customer": " "}),
                                ("delete_everything", {}), ("find_orders", {})]:
            with self.subTest(name=name, arguments=arguments), self.assertRaises(ToolError):
                self.tools.run(name, arguments)

    def test_an_order_is_refunded_only_once(self):
        arguments = {"order_id": "ORD-1002", "reason": "Late"}
        self.assertEqual(self.tools.run("refund_order", arguments)["refunded"], 90.0)
        with self.assertRaises(ToolError):
            self.tools.run("refund_order", arguments)

    def test_policy_search_quotes_the_right_document(self):
        search = PolicySearch()
        self.assertEqual(search.search("cancel a booking")[0]["source"], "cancellations.md")
        self.assertEqual(search.search("refund for a delayed order")[0]["source"], "refunds.md")
        self.assertEqual(search.search("zebra"), [])


if __name__ == "__main__":
    unittest.main()

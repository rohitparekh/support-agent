import unittest
from types import SimpleNamespace as Block

from agent.config import MAX_STEPS, VARIANTS
from agent.demo import DemoModel
from agent.loop import Agent


class Looping:
    """A model that never stops asking for a tool."""

    def create(self, variant, messages, tools):
        call = Block(type="tool_use", id=f"t{len(messages)}", name="find_orders", input={"customer": "Omar"})
        return Block(content=[call], stop_reason="tool_use", usage=Block(input_tokens=1, output_tokens=1))


def agent(model=None):
    return Agent(model or DemoModel(), VARIANTS["standard"])


class AgentTests(unittest.TestCase):
    def test_answers_from_a_tool(self):
        self.assertIn("ORD-1002", agent().ask("Where is Omar's order?").text)

    def test_waits_for_approval_before_changing_data(self):
        assistant = agent()
        reply = assistant.ask("Handle Omar's late order.")
        self.assertEqual(reply.pending[0]["tool"], "refund_order")
        self.assertFalse(assistant.toolbox.store.order("ORD-1002")["refunded"])
        with self.assertRaises(ValueError):
            assistant.ask("Something else")

        assistant.decide(True)
        self.assertTrue(assistant.toolbox.store.order("ORD-1002")["refunded"])

    def test_the_log_keeps_what_was_true_at_the_time(self):
        assistant = agent()
        assistant.ask("Handle Omar's late order.")
        assistant.decide(True)
        found = next(e for e in assistant.log.entries if e.get("tool") == "find_orders")
        self.assertFalse(found["output"][0]["refunded"])

    def test_rejecting_changes_nothing(self):
        assistant = agent()
        assistant.ask("Handle Omar's late order.")
        assistant.decide(False)
        self.assertFalse(assistant.toolbox.store.order("ORD-1002")["refunded"])

    def test_stops_after_too_many_steps(self):
        assistant = agent(Looping())
        self.assertIn("too many steps", assistant.ask("Loop").text)
        self.assertEqual(assistant.usage.input_tokens, MAX_STEPS)

    def test_logs_the_work(self):
        assistant = agent()
        assistant.ask("Is Freya's booking confirmed?")
        self.assertEqual([e["kind"] for e in assistant.log.entries], ["question", "tool", "answer"])


if __name__ == "__main__":
    unittest.main()

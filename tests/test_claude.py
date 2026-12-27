"""Checks the request sent to the API, using the real SDK and no network."""

import json
import unittest

try:
    import anthropic
    import httpx2
except ImportError:
    anthropic = None

from agent.config import VARIANTS
from agent.loop import Agent


@unittest.skipIf(anthropic is None, "the anthropic package is not installed")
class ClaudeTests(unittest.TestCase):
    def test_tool_round_trip(self):
        from agent.claude import Claude

        replies = [
            ([{"type": "tool_use", "id": "toolu_1", "name": "find_orders", "input": {"customer": "Omar"}}], "tool_use"),
            ([{"type": "text", "text": "It is delayed."}], "end_turn"),
        ]
        sent = []

        def handle(request):
            sent.append(json.loads(request.content))
            content, stop = replies[len(sent) - 1]
            return httpx2.Response(200, json={
                "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                "content": content, "stop_reason": stop, "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 5},
            })

        client = anthropic.Anthropic(api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(handle)))
        reply = Agent(Claude(client), VARIANTS["standard"]).ask("Where is Omar's order?")

        self.assertEqual(reply.text, "It is delayed.")
        self.assertEqual(sent[1]["messages"][-1]["content"][0]["tool_use_id"], "toolu_1")


if __name__ == "__main__":
    unittest.main()

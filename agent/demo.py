"""A scripted stand-in for the model, so the app can be shown without an API key.

It follows fixed keyword rules. It is not AI and says nothing about how good the real model is.
"""

import json
import re
from types import SimpleNamespace as Block

_NAMES = ("Ines", "Omar", "Freya")


class DemoModel:
    is_demo = True

    def create(self, variant, messages, tools):
        question, results = _current_turn(messages)
        calls = _plan(question, results)
        if calls:
            content = [Block(type="tool_use", id=f"demo_{len(messages)}_{i}", name=name, input=data)
                       for i, (name, data) in enumerate(calls)]
            return _response(content, "tool_use")
        return _response([Block(type="text", text=_summarise(results))], "end_turn")


def _response(content, stop_reason):
    return Block(content=content, stop_reason=stop_reason, usage=Block(input_tokens=0, output_tokens=0))


def _current_turn(messages):
    """The latest question and the tool results gathered for it."""
    results = []
    for index in range(len(messages) - 1, -1, -1):
        content = messages[index]["content"]
        if messages[index]["role"] == "user" and isinstance(content, str):
            names = {}
            for message in messages[index + 1:]:
                for block in message["content"] if isinstance(message["content"], list) else []:
                    if isinstance(block, dict):
                        results.append((names[block["tool_use_id"]], block["content"], block["is_error"]))
                    elif block.type == "tool_use":
                        names[block.id] = block.name
            return content, results
    return "", results


def _plan(question, results):
    text = question.lower()
    name = next((n for n in _NAMES if n.lower() in text), None)
    done = [tool for tool, _, _ in results]

    if name and "late order" in text:
        if "make_plan" not in done:
            return [("make_plan", {"steps": ["Find the order", "Check the refund policy",
                                              "Ask to refund it", "Draft a reply"]})]
        if "find_orders" not in done:
            return [("find_orders", {"customer": name})]
        if "search_policies" not in done:
            return [("search_policies", {"query": "delayed order refund"})]
        delayed = _delayed_order(results)
        if delayed and "refund_order" not in done:
            return [("refund_order", {"order_id": delayed, "reason": "Delayed by more than 7 days"})]
        if "draft_email" not in done:
            return [("draft_email", {"to": name, "subject": "About your delayed order",
                                     "body": f"Hello {name}, we are sorry that your order is late."})]
        return []
    if done:
        return []
    if "policy" in text or "return" in text:
        return [("search_policies", {"query": question})]
    if name and "booking" in text and "cancel" in text:
        return [("find_bookings", {"customer": name})]
    if name and ("booking" in text or "appointment" in text):
        return [("find_bookings", {"customer": name})]
    if name and "email" in text:
        return [("draft_email", {"to": name, "subject": "Following up", "body": f"Hello {name},"})]
    if name:
        return [("find_orders", {"customer": name})]
    return []


def _delayed_order(results):
    for tool, content, failed in results:
        if tool == "find_orders" and not failed:
            return next((o["id"] for o in json.loads(content) if o["status"] == "delayed"), None)
    return None


def _summarise(results):
    lines = []
    for tool, content, failed in results:
        if failed:
            lines.append(content)
            continue
        data = json.loads(content)
        if tool == "find_orders":
            lines += [f"{o['id']}: {o['item']}, {o['status']}." for o in data]
        elif tool == "find_bookings":
            lines += [f"{b['id']}: {b['service']} on {b['date']} at {b['time']}, {b['status']}." for b in data]
        elif tool == "search_policies":
            lines.append(f"Policy ({data[0]['source']}): \"{data[0]['quote']}\"")
        elif tool == "draft_email":
            lines.append(f"Draft, not sent. Subject: {data['subject']}. {data['body']}")
        elif tool == "refund_order":
            lines.append(f"Refunded {data['refunded']:.2f} for {data['order_id']}.")
    return "\n".join(lines) or "I can look up orders, bookings and policies. Try naming a customer."

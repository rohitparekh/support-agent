"""The tools the model can call. Tools that change data need a person's approval."""

from .search import PolicySearch
from .store import Store


class ToolError(Exception):
    """A problem the model should hear about, such as a missing order."""


def _tool(name: str, description: str, **properties) -> dict:
    return {
        "name": name,
        "description": description,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


_TEXT = {"type": "string"}

TOOLS = [
    _tool("make_plan", "Record the steps before a task that needs more than one.",
          steps={"type": "array", "items": _TEXT}),
    _tool("find_orders", "Find a customer's orders by name.", customer=_TEXT),
    _tool("find_bookings", "Find a customer's bookings and their status by name.", customer=_TEXT),
    _tool("search_policies", "Search the refund, cancellation and delivery policies.", query=_TEXT),
    _tool("draft_email", "Write a draft email for a person to review. It is never sent.",
          to=_TEXT, subject=_TEXT, body=_TEXT),
    _tool("refund_order", "Refund an order. A person must approve it first.", order_id=_TEXT, reason=_TEXT),
    _tool("cancel_booking", "Cancel a booking. A person must approve it first.", booking_id=_TEXT, reason=_TEXT),
]

NEEDS_APPROVAL = {"refund_order", "cancel_booking"}


class Toolbox:
    def __init__(self, store: Store | None = None, search: PolicySearch | None = None):
        self.store = store or Store()
        self.policies = search or PolicySearch()

    def run(self, name: str, arguments: dict) -> object:
        schema = next((t["input_schema"] for t in TOOLS if t["name"] == name), None)
        if schema is None:
            raise ToolError(f"There is no tool called {name}.")
        if set(arguments) != set(schema["required"]):
            raise ToolError(f"{name} needs exactly these values: {', '.join(schema['required'])}.")
        return getattr(self, f"_{name}")(**arguments)

    def _make_plan(self, steps):
        return {"steps": steps}

    def _find_orders(self, customer):
        return self._found(self.store.orders_for(customer), "orders", customer)

    def _find_bookings(self, customer):
        return self._found(self.store.bookings_for(customer), "bookings", customer)

    def _search_policies(self, query):
        results = self.policies.search(query)
        if not results:
            raise ToolError("No policy covers that.")
        return results

    def _draft_email(self, to, subject, body):
        return {"status": "draft, not sent", "to": to, "subject": subject, "body": body}

    def _refund_order(self, order_id, reason):
        order = self.store.order(order_id)
        if order is None:
            raise ToolError(f"There is no order {order_id}.")
        if order["refunded"]:
            raise ToolError(f"Order {order['id']} was already refunded.")
        order["refunded"] = True
        return {"order_id": order["id"], "refunded": order["total"]}

    def _cancel_booking(self, booking_id, reason):
        booking = self.store.booking(booking_id)
        if booking is None:
            raise ToolError(f"There is no booking {booking_id}.")
        if booking["status"] != "confirmed":
            raise ToolError(f"Booking {booking['id']} is {booking['status']}, so it cannot be cancelled.")
        booking["status"] = "cancelled"
        return {"booking_id": booking["id"], "status": "cancelled"}

    @staticmethod
    def _found(records, kind, customer):
        if not records:
            raise ToolError(f"No {kind} found for {customer!r}.")
        return records

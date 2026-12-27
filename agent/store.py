"""Sample data read from JSON files. Changes stay in memory and vanish on restart."""

import json
from pathlib import Path

from .config import DATA_DIR


class Store:
    def __init__(self, data_dir: Path = DATA_DIR):
        self.orders = json.loads((data_dir / "orders.json").read_text())
        self.bookings = json.loads((data_dir / "bookings.json").read_text())

    def orders_for(self, customer: str) -> list[dict]:
        return [o for o in self.orders if _matches(o["customer"], customer)]

    def bookings_for(self, customer: str) -> list[dict]:
        return [b for b in self.bookings if _matches(b["customer"], customer)]

    def order(self, order_id: str) -> dict | None:
        return next((o for o in self.orders if o["id"] == order_id.upper()), None)

    def booking(self, booking_id: str) -> dict | None:
        return next((b for b in self.bookings if b["id"] == booking_id.upper()), None)


def _matches(name: str, wanted: str) -> bool:
    wanted = wanted.strip().lower()
    return bool(wanted) and wanted in name.lower()

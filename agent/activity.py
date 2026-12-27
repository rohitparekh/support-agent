"""Records each question, tool call and result."""

import json
import time
from pathlib import Path


class ActivityLog:
    def __init__(self, file: Path | None = None):
        self.file = file
        self.entries: list[dict] = []

    def add(self, kind: str, **details) -> None:
        # A copy, so later changes to the data do not rewrite what was logged.
        entry = json.loads(json.dumps({"time": time.strftime("%H:%M:%S"), "kind": kind, **details}))
        self.entries.append(entry)
        if self.file:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            with self.file.open("a") as handle:
                handle.write(json.dumps(entry) + "\n")

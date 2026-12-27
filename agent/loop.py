"""The agent loop: ask the model, run its tools, repeat until it answers."""

import json
from dataclasses import dataclass, field

from .activity import ActivityLog
from .config import MAX_STEPS, Variant
from .tools import NEEDS_APPROVAL, TOOLS, ToolError, Toolbox


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class Reply:
    text: str = ""
    # Actions waiting for a person to approve or reject them.
    pending: list[dict] = field(default_factory=list)


class Agent:
    def __init__(self, model, variant: Variant, toolbox: Toolbox | None = None, log: ActivityLog | None = None):
        self.model = model
        self.variant = variant
        self.toolbox = toolbox or Toolbox()
        self.log = log or ActivityLog()
        self.messages: list[dict] = []
        self.usage = Usage()
        self._waiting: list = []  # tool calls that need approval
        self._results: list[dict] = []  # results already produced in the same turn
        self._steps = 0

    def ask(self, question: str) -> Reply:
        if self._waiting:
            raise ValueError("Approve or reject the waiting actions first.")
        self.log.add("question", text=question)
        start = len(self.messages)
        self.messages.append({"role": "user", "content": question})
        self._steps = 0
        try:
            return self._run()
        except Exception:
            # Keeps the conversation valid for the next question.
            del self.messages[start:]
            raise

    def decide(self, approved: bool) -> Reply:
        """Runs or rejects every waiting action, then lets the model continue."""
        if not self._waiting:
            raise ValueError("Nothing is waiting for approval.")
        for call in self._waiting:
            self.log.add("approval", tool=call.name, approved=approved)
            if approved:
                self._results.append(self._execute(call))
            else:
                self._results.append(_result(call.id, "The user rejected this action.", error=True))
        self._waiting = []
        self.messages.append({"role": "user", "content": self._results})
        self._results = []
        return self._run()

    def _run(self) -> Reply:
        while self._steps < MAX_STEPS:
            self._steps += 1
            response = self.model.create(self.variant, self.messages, TOOLS)
            self.usage.input_tokens += response.usage.input_tokens
            self.usage.output_tokens += response.usage.output_tokens
            text = "".join(b.text for b in response.content if b.type == "text").strip()

            if response.stop_reason in ("refusal", "max_tokens"):
                # A cut-off or declined reply may hold half a tool call, so it is not replayed.
                if response.stop_reason == "refusal":
                    text = "The AI service declined this request."
                answer = text or "The answer was too long to finish."
                self.messages.append({"role": "assistant", "content": answer})
                return self._answer(answer)

            self.messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason != "tool_use":
                return self._answer(text or "I could not produce an answer.")

            calls = [b for b in response.content if b.type == "tool_use"]
            self._results = [self._execute(c) for c in calls if c.name not in NEEDS_APPROVAL]
            self._waiting = [c for c in calls if c.name in NEEDS_APPROVAL]
            if self._waiting:
                pending = [{"tool": c.name, "input": c.input} for c in self._waiting]
                self.log.add("waiting", actions=pending)
                return Reply(text=text, pending=pending)
            self.messages.append({"role": "user", "content": self._results})
            self._results = []

        answer = "I stopped because this needed too many steps."
        self.messages.append({"role": "assistant", "content": answer})
        return self._answer(answer)

    def _execute(self, call) -> dict:
        try:
            output, failed = self.toolbox.run(call.name, call.input), False
        except ToolError as error:
            output, failed = str(error), True
        self.log.add("tool", tool=call.name, input=call.input, output=output, failed=failed)
        return _result(call.id, output if failed else json.dumps(output), error=failed)

    def _answer(self, text: str) -> Reply:
        self.log.add("answer", text=text)
        return Reply(text=text)


def _result(tool_use_id: str, content: str, error: bool = False) -> dict:
    return {"type": "tool_result", "tool_use_id": tool_use_id, "content": content, "is_error": error}

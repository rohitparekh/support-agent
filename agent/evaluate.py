"""Runs the test questions and measures tool choice, speed and cost."""

import json
import time

from .config import RESULTS_FILE, ROOT, VARIANTS, Variant
from .loop import Agent

QUESTIONS_FILE = ROOT / "eval" / "questions.json"


def evaluate(model, variant: Variant, questions: list[dict]) -> dict:
    rows = []
    for item in questions:
        agent = Agent(model, variant)
        started = time.perf_counter()
        error = None
        try:
            reply = agent.ask(item["question"])
        except Exception as problem:  # One failed question must not stop the run.
            reply, error = None, str(problem)
        seconds = time.perf_counter() - started

        used = [e["tool"] for e in agent.log.entries if e["kind"] == "tool"]
        used += [a["tool"] for a in (reply.pending if reply else [])]
        cost = (agent.usage.input_tokens * variant.input_price
                + agent.usage.output_tokens * variant.output_price) / 1_000_000
        rows.append({
            "question": item["question"],
            "expected": item["tools"],
            "used": used,
            "passed": error is None and set(item["tools"]) == set(used) - {"make_plan"},
            "seconds": round(seconds, 2),
            "cost": round(cost, 5),
            "error": error,
        })

    return {
        "variant": variant.name,
        "model": variant.model,
        "passed": sum(r["passed"] for r in rows),
        "total": len(rows),
        "average_seconds": round(sum(r["seconds"] for r in rows) / len(rows), 2),
        "total_cost": round(sum(r["cost"] for r in rows), 4),
        "rows": rows,
    }


def compare(model) -> dict:
    """Evaluates every variant on the same questions and saves the report."""
    questions = json.loads(QUESTIONS_FILE.read_text())
    report = {"demo": model.is_demo, "runs": [evaluate(model, v, questions) for v in VARIANTS.values()]}
    RESULTS_FILE.write_text(json.dumps(report, indent=2))
    return report

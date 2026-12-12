"""Versioned, replayable reports for fixed numeric proposals."""

from __future__ import annotations

from math import fsum, isfinite
from statistics import median
from typing import Any

from .consensus import choose_consensus
from .engine import run_fixpoint
from .perspectives import Opinion
from .traces import canonical_json_bytes, sha256_hex, trace_from_json, trace_to_json, verify_trace
from .types import ConsensusConfig

FORMAT = "qisa.report/1"
LIMIT = 1_048_576


def _label(value: Any, limit: int) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value.strip()) <= limit
        or not value.isprintable()
    ):
        raise ValueError(f"Expected visible text with 1 to {limit} characters")
    return value.strip()


def _number(value: Any, low=-1e9, high=1e9) -> float:
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"Expected a finite number between {low:g} and {high:g}")
    return float(value)


def _case(case: dict) -> dict:
    if not isinstance(case, dict) or set(case) != {"title", "unit", "initial", "proposals"}:
        raise ValueError("Expected title, unit, initial and proposals")
    rows = case["proposals"]
    if not isinstance(rows, list) or not 2 <= len(rows) <= 32:
        raise ValueError("Use 2 to 32 proposals")
    names = set()
    clean = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"name", "value", "confidence"}:
            raise ValueError("Each proposal needs name, value and confidence")
        name = _label(row["name"], 48)
        if name.casefold() in names:
            raise ValueError("Each perspective needs a unique name")
        names.add(name.casefold())
        clean.append(
            {
                "name": name,
                "value": _number(row["value"]),
                "confidence": _number(row["confidence"], 0, 1),
            }
        )
    if not any(p["confidence"] for p in clean):
        raise ValueError("At least one confidence must be positive")
    return {
        "title": _label(case["title"], 100),
        "unit": _label(case["unit"], 18),
        "initial": _number(case["initial"]),
        "proposals": sorted(clean, key=lambda p: p["name"]),
    }


def run_case(case: dict) -> dict:
    """Use the original QISA selection rule. Compare alternatives without changing the winner."""
    case = _case(case)
    opinions = [
        Opinion(p["name"], {"x_target": p["value"]}, p["confidence"]) for p in case["proposals"]
    ]
    decision = choose_consensus(opinions, key="x_target")
    selected = next(o for o in opinions if o.perspective_id == decision.chosen_perspective_id)
    values = [o.values["x_target"] for o in opinions]
    value = decision.decision["x_target"]
    weighted = fsum(o.confidence * v for o, v in zip(opinions, values)) / fsum(
        o.confidence for o in opinions
    )

    def transition(state, step):
        return {"x": value}, {
            "chosen": selected.name,
            "proposal": {"x_target": value},
            "coherence": decision.coherence,
        }

    result = run_fixpoint(
        run_id=case["title"],
        initial_state={"x": case["initial"]},
        operator=transition,
        config=ConsensusConfig(max_steps=4, stable_steps_required=2),
    )
    report = {
        "format": FORMAT,
        "case": case,
        "trace": trace_to_json(result.trace),
        "result": {
            "winner": selected.name,
            "value": value,
            "confidence": selected.confidence,
            "coherence": decision.coherence,
            "spread": max(values) - min(values),
            "weighted_mean": weighted,
            "median": median(values),
            "tied": sum(o.confidence == selected.confidence for o in opinions) > 1,
            "converged": result.converged,
            "steps": result.steps,
        },
    }
    return {**report, "digest": sha256_hex(report)}


def verify_document(data: Any, expected: str | None = None) -> dict:
    """Check a bare trace or reproduce a complete report from its captured inputs."""
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    report = "format" in data
    if report:
        if data["format"] != FORMAT or "case" not in data or "trace" not in data:
            raise ValueError("Unknown or incomplete report")
        regenerated = run_case(data["case"])
        if canonical_json_bytes(data) != canonical_json_bytes(regenerated):
            raise ValueError("Report does not match replay")
        digest = regenerated["digest"]
    else:
        digest = sha256_hex(data)
    trace = trace_from_json(data["trace"] if report else data)
    if not verify_trace(trace):
        raise ValueError("Trace consistency check failed")
    if expected is not None and digest != expected:
        raise ValueError("Digest does not match the external reference")
    return {
        "valid": True,
        "replayed": report,
        "digest": digest,
        "pinned": expected is not None,
        "steps": len(trace.records),
    }

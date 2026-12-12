"""Versioned, replayable reports for fixed numeric proposals."""

from __future__ import annotations

from math import fsum, isfinite
from statistics import median
from typing import Any, Mapping

from .aggregation import aggregate, number
from .consensus import choose_consensus
from .engine import run_fixpoint
from .perspectives import Opinion
from .traces import canonical_json_bytes, sha256_hex, trace_from_json, trace_to_json, verify_trace
from .types import ConsensusConfig

FORMAT = "qisa.report/1"
POLICY_FORMAT = "qisa.report/2"
LIMIT = 1_048_576


def _label(value: Any, limit: int) -> str:
    if (
        not isinstance(value, str)
        or not 1 <= len(value.strip()) <= limit
        or not value.isprintable()
    ):
        raise ValueError(f"Expected visible text with 1 to {limit} characters")
    return value.strip()


def _number(value: Any, low: float = -1e9, high: float = 1e9) -> float:
    if type(value) not in (int, float) or not low <= value <= high or not isfinite(value):
        raise ValueError(f"Expected a finite number between {low:g} and {high:g}")
    return float(value)


def _case(case: dict[str, Any]) -> dict[str, Any]:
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


def run_case(case: dict[str, Any]) -> dict[str, Any]:
    """Keep report/1 for legacy cases. Explicit policies produce report/2."""
    if isinstance(case, dict) and "policy" in case:
        return _policy_report(case)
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

    def transition(state: Mapping[str, Any], step: int) -> tuple[dict[str, Any], dict[str, Any]]:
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


def verify_document(data: Any, expected: str | None = None) -> dict[str, Any]:
    """Check a bare trace or reproduce a complete report from its captured inputs."""
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    report = "format" in data
    if report:
        if (
            data["format"] not in (FORMAT, POLICY_FORMAT)
            or "case" not in data
            or "trace" not in data
        ):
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


def _policy_report(data: dict[str, Any]) -> dict[str, Any]:
    case = _case({k: v for k, v in data.items() if k != "policy"})
    policy = data["policy"]
    if (
        not isinstance(policy, dict)
        or "method" not in policy
        or set(policy)
        - {"method", "min_coherence", "target", "rankings", "prompt_sha256", "domain"}
    ):
        raise ValueError("Invalid policy fields")
    method = policy["method"]
    normalized = {"method": method, "min_coherence": number(policy.get("min_coherence", 0), 0, 1)}
    if "domain" in policy:
        from .profiles import make_perspective, parse_domain

        if not isinstance(policy["domain"], str):
            raise ValueError("Expected a named domain")
        for row in case["proposals"]:
            make_perspective(**row, domain=parse_domain(policy["domain"]))
        normalized["domain"] = policy["domain"]
    if "target" in policy:
        normalized["target"] = number(policy["target"])
    if "prompt_sha256" in policy:
        import re

        digest = policy["prompt_sha256"]
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Invalid prompt digest")
        normalized["prompt_sha256"] = digest
    opinions = [
        Opinion(p["name"], {"x_target": p["value"]}, p["confidence"]) for p in case["proposals"]
    ]
    if "rankings" in policy and method != "borda":
        raise ValueError("Only ordinal votes can carry rankings")
    outcome = aggregate(
        opinions,
        method=method,
        min_coherence=normalized["min_coherence"],
        rankings=policy.get("rankings"),
    )
    if method == "borda":
        normalized["rankings"] = {
            o.name: [number(v) for v in policy["rankings"][o.name]] for o in opinions
        }
        if "domain" in policy:
            # A consensus can select an alternative that was nobody's first choice.
            for alternative in normalized["rankings"][opinions[0].name]:
                make_perspective(
                    "alternative", alternative, 1, domain=parse_domain(policy["domain"])
                )
    case["policy"] = normalized
    values = [o.values["x_target"] for o in opinions]
    weighted = fsum(o.confidence * v for o, v in zip(opinions, values)) / fsum(
        o.confidence for o in opinions
    )
    choice = outcome.source or method
    case_hash = sha256_hex(case)

    def transition(state: Mapping[str, Any], step: int) -> tuple[dict[str, Any], dict[str, Any]]:
        value = state["x"] if outcome.abstained else outcome.value
        return {"x": value}, {
            "chosen": choice,
            "proposal": {"x_target": outcome.value},
            "case_hash": case_hash,
            "abstained": outcome.abstained,
            "reason": outcome.reason,
            "coherence": outcome.coherence,
        }

    result = run_fixpoint(
        run_id=case["title"],
        initial_state={"x": case["initial"]},
        operator=transition,
        config=ConsensusConfig(max_steps=4),
        measure=True,
        target=None if outcome.abstained else normalized.get("target"),
    )
    metrics = {**(result.quality_metrics or {}), "disagreement": outcome.disagreement}
    report = {
        "format": POLICY_FORMAT,
        "case": case,
        "trace": trace_to_json(result.trace),
        "result": {
            "method": method,
            "value": outcome.value,
            "winner": outcome.source,
            "abstained": outcome.abstained,
            "reason": outcome.reason,
            "confidence": outcome.support,
            "tied": outcome.tied,
            "coherence": outcome.coherence,
            "spread": max(values) - min(values),
            "weighted_mean": weighted,
            "median": median(values),
            "steps": result.steps,
            "converged": result.converged,
            "quality_metrics": metrics,
        },
    }
    return {**report, "digest": sha256_hex(report)}

from __future__ import annotations

from collections import Counter
from math import log2
from typing import Any, Mapping, Sequence

from .types import StepRecord, Trace


def disagreement_entropy(decisions: Sequence[Mapping[str, Any]]) -> float:
    """Shannon entropy in bits, grouped by choice or sorted decision fields."""
    if not decisions:
        return 0.0

    labels: list[str] = []
    for d in decisions:
        if not isinstance(d, Mapping):
            labels.append(str(d))
            continue
        if "choice" in d:
            labels.append(str(d["choice"]))
        else:
            labels.append(str(sorted(d.items(), key=lambda kv: str(kv[0]))))

    c = Counter(labels)
    n = sum(c.values())

    h = 0.0
    for k in c:
        p = c[k] / n
        if p > 0:
            h -= p * log2(p)
    return h


def numeric_variance(values: Sequence[float]) -> float:
    """Population variance. Empty input gives zero."""
    if not values:
        return 0.0
    n = float(len(values))
    mu = sum(values) / n
    return sum((x - mu) ** 2 for x in values) / n


def compute_quality_metrics(
    *,
    trace: Trace | None = None,
    records: Sequence[StepRecord] | None = None,
    decisions: Sequence[Mapping[str, Any]] | None = None,
    final_state: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute diagnostics, using explicit decisions first and then records or trace."""
    if trace is None and records is None and decisions is None and final_state is None:
        return {}

    if records is None and trace is not None:
        records = trace.records

    if decisions is None and records is not None:
        decisions = [r.decision for r in records]

    if decisions is None:
        decisions = []

    ent = disagreement_entropy(decisions)

    x_targets: list[float] = []
    for d in decisions:
        if isinstance(d, Mapping) and "x_target" in d:
            try:
                x_targets.append(float(d["x_target"]))
            except Exception:
                pass

    var = numeric_variance(x_targets)

    out: dict[str, Any] = {
        "disagreement_entropy": float(ent),
        "x_target_variance": float(var),
        "decision_count": int(len(decisions)),
    }

    if final_state is not None:
        out["final_state_keys"] = sorted([str(k) for k in final_state.keys()])

    return out


def trajectory_metrics(
    trace: Trace, *, converged: bool, target: float | None = None, field: str = "x"
) -> dict[str, Any]:
    """Measure immediate A→B→A recurrences over all adjacent transition pairs."""
    hashes = [r.state_hash for r in trace.records] + [trace.output_hash]
    count = sum(a == c and a != b for a, b, c in zip(hashes, hashes[1:], hashes[2:]))
    last = trace.final_state if trace.final_state is not None else trace.records[-1].state
    distance = None
    if target is not None:
        from .aggregation import number

        distance = abs(number(last.get(field)) - number(target))
    return {
        "distance_to_target": distance,
        "oscillation_rate": count / max(1, len(hashes) - 2),
        "steps_to_convergence": len(trace.records) if converged else None,
    }

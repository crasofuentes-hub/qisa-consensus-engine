"""Deterministic adversarial fixtures. Time and memory stay outside the pinned artifacts."""

from __future__ import annotations

import csv
import time
import tracemalloc
import json
from pathlib import Path
from typing import Any

from qisa import ConsensusConfig, Opinion, run_fixpoint, verify_trace
from qisa.consensus import choose_consensus
from qisa.reports import run_case as evaluate, verify_document

CYCLES = {"deadlock_flipflop": 2, "three_cycle": 3, "unbounded_drift": 0}
POLICIES = {
    "decimal_draw": ("weighted_majority", [1, 1, 2], [0.1, 0.2, 0.3], 0, "no_majority"),
    "split_vote": ("weighted_majority", [0, 50, 100], [0.4, 0.3, 0.3], 0, "no_majority"),
    "coalition": ("weighted_majority", [8, 8, 200], [0.6, 0.6, 0.99], 0, 8),
    "outlier": ("median", [-1e9, 0, 1, 2, 1e9], [0.9, 0.8, 0.7, 0.6, 1], 0, 1),
    "coherence_veto": ("confidence", [-1000, 1000], [1, 0.9], 0.5, "below_threshold"),
    "ordinal_deadlock": ("borda", [1, 2], [0.95, 0.1], 0, "ordinal_tie"),
}
CASES = ("choice_conflict_3way", "numeric_spread", *CYCLES, *POLICIES)


def _transition(state, step):
    name = state["case"]
    if name in CYCLES:
        period = CYCLES[name]
        value = state["x"] + 1
        if name == "deadlock_flipflop":
            return {**state, "x": value % period}, {"choice": "flip", "x_target": value % period}
        return {**state, "x": value % period if period else value}, {"choice": name}
    targets = (1, 2, 3) if name == "choice_conflict_3way" else (-1e9, 1, 1e9)
    opinions = [Opinion(name, {"x_target": value}, 0.75) for name, value in zip("ABC", targets)]
    selected = choose_consensus(opinions, key="x_target")
    return {**state, "x": selected.decision["x_target"]}, {
        "choice": selected.chosen_perspective_id,
        "coherence": selected.coherence,
    }


def run_reference(case_name: str) -> dict[str, Any]:
    if case_name not in CASES:
        raise ValueError("Unknown benchmark")
    if case_name in POLICIES:
        method, values, weights, floor, expected = POLICIES[case_name]
        policy = {"method": method, "min_coherence": floor}
        if method == "borda":
            policy["rankings"] = {"A": [1, 2], "B": [2, 1]}
        report = evaluate(
            {
                "title": case_name,
                "initial": 0,
                "unit": "points",
                "policy": policy,
                "proposals": [
                    {"name": chr(i + 65), "value": v, "confidence": w}
                    for i, (v, w) in enumerate(zip(values, weights))
                ],
            }
        )
        answer = report["result"]
        actual = answer["reason"] if answer["abstained"] else answer["value"]
        ok = actual == expected and verify_document(report)["replayed"]
        status = "ABSTAINED" if answer["abstained"] else "OK"
        return {
            "case": case_name,
            "status": status,
            "ok": ok,
            "steps": answer["steps"],
            "stop_reason": answer["reason"] or "converged",
            "oscillation_rate": answer["quality_metrics"]["oscillation_rate"],
            "trace_hash": report["trace"]["trace_hash"],
        }
    result = run_fixpoint(
        run_id=case_name,
        initial_state={"case": case_name, "x": 0},
        operator=_transition,
        config=ConsensusConfig(max_steps=64),
        measure=True,
    )
    expected_failure = case_name in CYCLES
    ok = (
        verify_trace(result.trace)
        and result.converged != expected_failure
        and result.steps == (64 if expected_failure else 3)
    )
    return {
        "case": case_name,
        "status": "OK" if result.converged else "NONCONVERGED",
        "ok": ok,
        "steps": result.steps,
        "stop_reason": result.stop_reason,
        "oscillation_rate": result.quality_metrics["oscillation_rate"],
        "trace_hash": result.trace_hash,
    }


def run_case(case_name: str) -> dict[str, Any]:
    """Keep the historical profiling API separate from portable reference data."""
    started = time.perf_counter()
    owned = not tracemalloc.is_tracing()
    if owned:
        tracemalloc.start()
    try:
        row = run_reference(case_name)
        error = "" if row["ok"] else "Unexpected outcome or invalid trace"
    except Exception as exc:
        row = {
            "case": case_name,
            "status": "ERROR",
            "ok": False,
            "steps": "",
            "stop_reason": "",
            "oscillation_rate": None,
            "trace_hash": "",
        }
        error = f"{type(exc).__name__}: {exc}"
    finally:
        peak = tracemalloc.get_traced_memory()[1]
        if owned:
            tracemalloc.stop()
    if error:
        row["status"] = "ERROR"
    return {
        **row,
        "ms": round((time.perf_counter() - started) * 1000, 3),
        "peak_kb": peak // 1024,
        "error": error,
    }


def write_results(rows: list[dict[str, Any]]) -> tuple[Path, Path]:
    out = Path(__file__).resolve().parent / "_results"
    out.mkdir(exist_ok=True)
    columns = list(rows[0])
    with (out / "results.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    def line(values):
        return "| " + " | ".join(map(str, values)) + " |"

    table = [
        line(columns),
        line(["---"] * len(columns)),
        *(line(row[c] for c in columns) for row in rows),
    ]
    (out / "results.md").write_text("\n".join(table) + "\n", encoding="utf8", newline="\n")
    (out / "results.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n"
    )
    return out / "results.csv", out / "results.md"


def main() -> int:
    profile = [run_case(c) for c in CASES]
    rows = [
        {k: v for k, v in row.items() if k not in {"ms", "peak_kb", "error"}} for row in profile
    ]
    csv_path, md_path = write_results(rows)
    print(f"WROTE: {csv_path}")
    print(f"WROTE: {md_path}")
    with csv_path.with_name("profile.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(profile[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(profile)
    return 0 if all(row["ok"] for row in rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())

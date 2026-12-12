from __future__ import annotations

import csv
import time
import tracemalloc
from pathlib import Path
from typing import Any

from qisa import ConsensusConfig, Opinion, run_fixpoint, verify_trace
from qisa.consensus import choose_consensus


def _transition(state, step):
    if state["case"] == "deadlock_flipflop":
        value = 1 - state["x"]
        return {**state, "x": value}, {"choice": "flip", "x_target": value}

    targets = (1, 2, 3) if state["case"] == "choice_conflict_3way" else (-1e9, 1, 1e9)
    opinions = [Opinion(name, {"x_target": value}, 0.75) for name, value in zip("ABC", targets)]
    selection = choose_consensus(opinions, key="x_target")
    return {**state, "x": selection.decision["x_target"]}, {
        "choice": selection.chosen_perspective_id,
        "coherence": selection.coherence,
    }


def run_case(case_name: str) -> dict[str, Any]:
    status, ok, error = "OK", False, ""
    steps, stop_reason, trace_hash = 0, "", ""
    t0 = time.perf_counter()
    tracemalloc.start()
    try:
        res = run_fixpoint(
            run_id=case_name,
            initial_state={"case": case_name, "x": 0},
            operator=_transition,
            config=ConsensusConfig(max_steps=64),
        )
        steps, stop_reason, trace_hash = res.steps, res.stop_reason, res.trace_hash
        expected_cycle = case_name == "deadlock_flipflop"
        ok = verify_trace(res.trace) and (
            (not res.converged and steps == 64 and stop_reason == "max_steps_exceeded")
            if expected_cycle
            else res.converged
        )
        if not ok:
            status = "ERROR"
            error = "Unexpected convergence status or invalid trace"
        elif expected_cycle:
            status = "NONCONVERGED"
    except Exception as exc:
        status = "ERROR"
        error = f"{type(exc).__name__}: {exc}"
    finally:
        dt_ms = (time.perf_counter() - t0) * 1000.0
        peak_kb = tracemalloc.get_traced_memory()[1] / 1024.0
        tracemalloc.stop()

    return {
        "case": case_name,
        "status": status,
        "ok": ok,
        "ms": round(dt_ms, 3),
        "peak_kb": int(peak_kb),
        "steps": steps if steps is not None else "",
        "stop_reason": stop_reason,
        "trace_hash": trace_hash,
        "error": error,
    }


def write_results(rows: list[dict[str, Any]]) -> tuple[Path, Path]:
    out_dir = Path(__file__).resolve().parent / "_results"
    out_dir.mkdir(parents=True, exist_ok=True)

    csv_path = out_dir / "results.csv"
    md_path = out_dir / "results.md"

    cols = ["case", "status", "ok", "ms", "peak_kb", "steps", "stop_reason", "trace_hash", "error"]

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in cols})

    lines = []
    lines.append("| case | status | ok | ms | peak_kb | steps | stop_reason | trace_hash |")
    lines.append("|---|---|---:|---:|---:|---:|---|---|")
    for r in rows:
        lines.append(
            f"| {r['case']} | {r['status']} | {str(r['ok'])} | {r['ms']} | {r['peak_kb']} | {r['steps']} | {r['stop_reason']} | {r['trace_hash']} |"
        )
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return csv_path, md_path


def main() -> int:
    cases = [
        "choice_conflict_3way",
        "deadlock_flipflop",
        "numeric_spread",
    ]

    rows: list[dict[str, Any]] = []
    for c in cases:
        try:
            rows.append(run_case(c))
        except Exception as e:
            # Include every case in the report.
            rows.append(
                {
                    "case": c,
                    "status": "ERROR",
                    "ok": False,
                    "ms": 0,
                    "peak_kb": 0,
                    "steps": "",
                    "stop_reason": "",
                    "trace_hash": "",
                    "error": f"{type(e).__name__}: {e}",
                }
            )

    csv_path, md_path = write_results(rows)
    print(f"WROTE: {csv_path}")
    print(f"WROTE: {md_path}")

    # Expected non-convergence is a valid result.
    if any(r["status"] == "ERROR" for r in rows):
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

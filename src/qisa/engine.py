from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Mapping

from .traces import hash_step, sha256_hex, zero_hash
from .types import ConsensusConfig, StepRecord, Trace
from .errors import NonConvergentError
from .operators import ConsensusOperator
from .quality import trajectory_metrics


@dataclass(frozen=True, slots=True)
class FixpointResult:
    converged: bool
    steps: int
    final_state: Mapping[str, Any]
    trace_hash: str
    trace: Trace
    stop_reason: str
    quality_metrics: Mapping[str, Any] | None = None


def run_fixpoint(
    *,
    run_id: str,
    initial_state: Mapping[str, Any],
    operator: ConsensusOperator,
    config: ConsensusConfig | None = None,
    measure: bool = False,
    target: float | None = None,
) -> FixpointResult:
    cfg = config or ConsensusConfig()

    if type(cfg.max_steps) is not int or cfg.max_steps <= 0:
        raise ValueError("max_steps must be a positive integer")
    if type(cfg.stable_steps_required) is not int or cfg.stable_steps_required <= 0:
        raise ValueError("stable_steps_required must be a positive integer")
    if not isinstance(run_id, str):
        raise TypeError("run_id must be a string")

    state = deepcopy(dict(initial_state))
    input_hash = sha256_hex(state)
    records: list[StepRecord] = []
    stable = 0
    prev = zero_hash()

    for step in range(cfg.max_steps):
        # A callback may reuse mutable buffers. Never expose a stored snapshot.
        returned_state, returned_decision = operator(deepcopy(state), step)
        next_state = deepcopy(dict(returned_state))
        decision = deepcopy(dict(returned_decision))
        s_hash = sha256_hex(state)
        d_hash = sha256_hex(decision)
        step_hash = hash_step(
            step=step, state_hash=s_hash, decision_hash=d_hash, prev_step_hash=prev
        )
        records.append(StepRecord(step, state, decision, s_hash, d_hash, prev, step_hash))
        prev = step_hash
        stable = stable + 1 if next_state == state else 0
        state = next_state
        if stable >= cfg.stable_steps_required:
            break

    converged = stable >= cfg.stable_steps_required
    if not converged and cfg.on_non_convergence == "raise":
        raise NonConvergentError(
            run_id=run_id,
            max_steps=cfg.max_steps,
            stable_steps_required=cfg.stable_steps_required,
            steps=len(records),
            last_state=state,
            trace_hash=prev,
        )
    output_hash = sha256_hex(state)
    trace = Trace(
        run_id=run_id,
        input_hash=input_hash,
        records=tuple(records),
        output_hash=output_hash,
        trace_hash=prev,
        final_state=deepcopy(state) if output_hash != records[-1].state_hash else None,
    )
    return FixpointResult(
        converged=converged,
        steps=len(records),
        final_state=state,
        trace=trace,
        trace_hash=prev,
        stop_reason="converged" if converged else "max_steps_exceeded",
        quality_metrics=trajectory_metrics(trace, converged=converged, target=target)
        if measure or target is not None
        else (None if converged else {}),
    )

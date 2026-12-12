from typing import Any, Mapping, Protocol, Sequence

from .consensus import choose_consensus
from .perspectives import Perspective


class ConsensusOperator(Protocol):
    def __call__(
        self, state: Mapping[str, Any], step: int
    ) -> tuple[Mapping[str, Any], Mapping[str, Any]]: ...


def make_perspective_operator(
    perspectives: Sequence[Perspective],
    *,
    key: str,
    state_field: str = "x",
    proposal_field: str = "x_target",
) -> ConsensusOperator:
    """
    Build a deterministic ConsensusOperator for run_fixpoint.
    - perspectives are evaluated in deterministic order by perspective_id (stable)
    - decision is derived by choose_consensus
    - new_state updates `state_field` toward proposal_field
    """

    def _sorted_perspectives() -> list[Perspective]:
        def pid(p: Perspective) -> str:
            return getattr(p, "perspective_id", getattr(p, "__name__", type(p).__qualname__))

        return sorted(list(perspectives), key=pid)

    def operator(state: Mapping[str, Any], step: int) -> tuple[dict[str, Any], dict[str, Any]]:
        ops = []
        for p in _sorted_perspectives():
            o = p(state, step)
            ops.append(o)

        dec = choose_consensus(ops, key=key)

        current = state.get(state_field, 0)
        target = dec.decision.get(proposal_field, current)

        new_state = dict(state)
        new_state[state_field] = target

        decision_payload = {
            "chosen": dec.chosen_perspective_id,
            "coherence": dec.coherence,
            "proposal": dict(dec.decision),
        }
        return new_state, decision_payload

    return operator


# Backwards-compatible alias used by property tests and external callers.
# This intentionally points to the canonical builder.
deterministic_consensus_operator = make_perspective_operator


def make_policy_operator(
    perspectives: Sequence[Perspective],
    *,
    method: str,
    min_coherence: float = 0,
    rankings: Mapping[str, Sequence[float]] | None = None,
    state_field: str = "x",
) -> ConsensusOperator:
    """Evaluate pure x_target sources on every step. Abstention preserves the full state."""
    from copy import deepcopy
    from .aggregation import aggregate, number

    sources = tuple(perspectives)
    ballots = deepcopy(dict(rankings)) if rankings is not None else None
    floor = number(min_coherence, 0, 1)

    def operator(state: Mapping[str, Any], step: int) -> tuple[dict[str, Any], dict[str, Any]]:
        opinions = [source(deepcopy(state), step) for source in sources]
        outcome = aggregate(opinions, method=method, min_coherence=floor, rankings=ballots)
        next_state = dict(state)
        if not outcome.abstained:
            next_state[state_field] = outcome.value
        return next_state, {
            "method": method,
            "min_coherence": floor,
            "rankings": ballots,
            "opinions": [o.as_mapping() for o in sorted(opinions, key=lambda o: o.name)],
            "proposal": {"x_target": outcome.value},
            "chosen": outcome.source,
            "abstained": outcome.abstained,
            "reason": outcome.reason,
            "coherence": outcome.coherence,
            "disagreement": outcome.disagreement,
        }

    return operator

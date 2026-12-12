"""Pure, explicit policies for captured numeric proposals and ranked alternatives."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import fsum
from statistics import median
from typing import Sequence, Mapping, Any

from .consensus import choose_consensus
from .perspectives import Opinion

METHODS = ("confidence", "weighted_majority", "median", "borda")


def number(value: Any, low: float = -1e9, high: float = 1e9) -> float:
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"Expected a finite number between {low:g} and {high:g}")
    return float(value) if value else 0.0


@dataclass(frozen=True, slots=True)
class Outcome:
    value: float | None
    coherence: float
    disagreement: float
    reason: str | None = None
    source: str | None = None
    support: float | None = None
    tied: bool = False

    @property
    def abstained(self) -> bool:
        return self.value is None


def _borda(
    opinions: list[Opinion], rankings: Mapping[str, Sequence[float]]
) -> tuple[float | None, float]:
    if not isinstance(rankings, dict) or set(rankings) != {o.name for o in opinions}:
        raise ValueError("One complete ranking per perspective is required")
    positions: list[dict[float, int]] = []
    scores: Counter[float] = Counter()
    for o in opinions:
        ballot = rankings[o.name]
        if not isinstance(ballot, (list, tuple)) or not 2 <= len(ballot) <= 32:
            raise ValueError("Use 2 to 32 ranked alternatives")
        order = [number(v) for v in ballot]
        if order[0] != o.values["x_target"] or len(set(order)) != len(order):
            raise ValueError("A ranking needs distinct choices starting with the proposal")
        if positions and set(order) != set(positions[0]):
            raise ValueError("All rankings must use the same alternatives")
        positions.append({v: i for i, v in enumerate(order)})
        for i, v in enumerate(order):
            scores[v] += len(order) - i - 1
    # Count pairwise reversals without enumerating all pairs of voters.
    inversions = 0
    for a, b in combinations(scores, 2):
        n = sum(pos[a] < pos[b] for pos in positions)
        inversions += n * (len(opinions) - n)
    pairs = len(opinions) * (len(opinions) - 1) // 2
    distance = inversions / (pairs * (len(scores) * (len(scores) - 1) // 2))
    top, second = scores.most_common(2)
    return (None if top[1] == second[1] else top[0]), distance


def aggregate(
    opinions: Sequence[Opinion],
    *,
    method: str,
    min_coherence: float = 0,
    rankings: Mapping[str, Sequence[float]] | None = None,
) -> Outcome:
    """Select a value or explicitly abstain. No model or provider executes here."""
    if method not in METHODS or not 2 <= len(opinions) <= 32:
        raise ValueError("Expected a supported method and 2 to 32 opinions")
    floor = number(min_coherence, 0, 1)
    if len({o.name.strip().casefold() for o in opinions}) != len(opinions) or any(
        not o.name.strip() for o in opinions
    ):
        raise ValueError("Distinct, named opinions are required")
    ordered = sorted(opinions, key=lambda o: o.name)
    values = [number(o.values.get("x_target")) for o in ordered]
    weights = [number(o.confidence, 0, 1) for o in ordered]
    if not any(weights):
        raise ValueError("At least one positive confidence is required")
    source = None
    support = None
    tied = False
    reason = None
    value: float | None
    if method == "borda":
        value, distance = _borda(ordered, rankings if rankings is not None else {})
        coherence = 1.0 - distance
        if value is None:
            tied = True
            reason = "ordinal_tie"
    else:
        if rankings is not None:
            raise ValueError("Rankings can only be used for Borda")
        distance = fsum(abs(x - y) for x, y in combinations(values, 2)) / (
            len(values) * (len(values) - 1) // 2
        )
        coherence = 1 / (1 + distance)
        if method == "confidence":
            chosen = choose_consensus(ordered, key="x_target")
            selected = next(o for o in ordered if o.perspective_id == chosen.chosen_perspective_id)
            value = number(selected.values["x_target"])
            support = selected.confidence
            source = selected.name
            tied = weights.count(support) > 1
        elif method == "median":
            value = median(values)
        else:
            # Exact sums on decimal spellings avoid rounding 0.1 + 0.2 past 0.3.
            votes: dict[float, Fraction] = {}
            for v, w in zip(values, weights):
                votes[v] = votes.get(v, Fraction(0)) + Fraction(str(w))
            total = sum(votes.values(), Fraction(0))
            top = max(votes.values())
            tied = sum(score == top for score in votes.values()) > 1
            support = float(top / total)
            value = next((v for v, w in votes.items() if w * 2 > total), None)
            if value is None:
                reason = "no_majority"
    if coherence < floor:
        return Outcome(None, coherence, distance, "below_threshold", tied=tied)
    return Outcome(value, coherence, distance, reason, source, support, tied)

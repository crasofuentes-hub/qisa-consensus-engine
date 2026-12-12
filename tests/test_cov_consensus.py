from dataclasses import dataclass

from qisa.consensus import choose_consensus


@dataclass(frozen=True)
class _Opinion:
    choice: str
    proposal: dict
    confidence: float = 1.0
    perspective_id: str = "p0"


def test_choose_consensus_ties_and_empty():
    import pytest

    with pytest.raises(ValueError):
        choose_consensus([], key="choice")
    first = _Opinion(choice="a", proposal={"x_target": 1}, perspective_id="p1")
    second = _Opinion(choice="b", proposal={"x_target": 2}, perspective_id="p2")
    for order in ([first, second], [second, first]):
        out = choose_consensus(order, key="x_target")
        assert isinstance(out.decision, dict)
        assert out.decision["x_target"] == 1
        assert out.chosen_perspective_id == "p1"
        assert out.coherence == 0.5

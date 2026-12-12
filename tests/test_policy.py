from copy import deepcopy
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import json

import pytest
from hypothesis import given, strategies as st

from qisa import Opinion, aggregate, run_fixpoint, ConsensusConfig, verify_trace
from qisa.adapters import make_perspective, capture_response, evaluate_responses
from qisa.reports import run_case, verify_document
from qisa.traces import sha256_hex


def votes(values, weights=None):
    return [
        Opinion(chr(65 + i), {"x_target": x}, w)
        for i, (x, w) in enumerate(zip(values, weights or [1] * len(values)))
    ]


def test_legacy_digest():
    result = run_case(json.loads(Path("examples/delivery.json").read_text()))
    assert result["digest"] == "7e980684641db81bd171c8ff497857c6a45464a0d0909b4b4bf970904a68283c"


@pytest.mark.parametrize(
    "method,value", [("confidence", 90), ("median", 10), ("weighted_majority", 10)]
)
def test_distinct_methods(method, value):
    for order in permutations(votes([10, 10, 90], [0.6, 0.6, 0.99])):
        assert aggregate(order, method=method).value == value


def test_abstentions_and_threshold():
    assert aggregate(votes([1, 1, 2], [0.1, 0.2, 0.3]), method="weighted_majority").abstained
    assert aggregate(votes([1, 2, 3]), method="weighted_majority").reason == "no_majority"
    assert aggregate(votes([0, 2]), method="median", min_coherence=1 / 3).value == 1
    assert aggregate(votes([0, 2]), method="median", min_coherence=0.34).reason == "below_threshold"
    assert aggregate(votes([2, 2]), method="confidence").tied


def test_ordinal():
    result = aggregate(
        votes([1, 2, 3]), method="borda", rankings={"A": [1, 2, 3], "B": [2, 1, 3], "C": [3, 2, 1]}
    )
    assert result.value == 2 and result.disagreement == pytest.approx(2 / 3)
    tie = aggregate(votes([1, 2]), method="borda", rankings={"A": [1, 2], "B": [2, 1]})
    assert tie.abstained and tie.reason == "ordinal_tie" and tie.coherence == 0


@pytest.mark.parametrize(
    "rankings",
    [
        None,
        {"A": [], "B": []},
        {"A": [1, 1], "B": [2, 1]},
        {"A": [1, 2], "B": [2, 3]},
        {"A": [2, 1], "B": [2, 1]},
    ],
)
def test_bad_ballots(rankings):
    with pytest.raises(ValueError):
        aggregate(votes([1, 2]), method="borda", rankings=rankings)


def test_rejections():
    for choices, options in [
        (votes([1]), {}),
        (votes([1, 2], [0, 0]), {}),
        (votes([1, 2]), {"rankings": {}}),
        (votes([1, 2]), {"min_coherence": True}),
        (votes([1]) * 2, {}),
    ]:
        with pytest.raises(ValueError):
            aggregate(choices, method="median", **options)
    data = json.loads(Path("examples/delivery.json").read_text())
    for bad in [
        None,
        {},
        {"method": "bad"},
        {"method": "median", "rankings": {}},
        {"method": "median", "domain": None},
        {"method": "confidence", "prompt_sha256": "abc"},
    ]:
        with pytest.raises(ValueError):
            run_case(dict(data, policy=bad))


@given(st.lists(st.integers(-100, 100), min_size=2, max_size=16))
def test_median_order(values):
    a = aggregate(votes(values), method="median")
    b = aggregate(votes(values[::-1]), method="median")
    assert a == b and min(values) <= a.value <= max(values)


def test_replay_and_target():
    data = json.loads(Path("examples/delivery.json").read_text())
    data["policy"] = {
        "method": "borda",
        "target": 15,
        "rankings": {
            "Planning": [18, 14, 12],
            "Logistics": [12, 14, 18],
            "Operations": [14, 18, 12],
        },
    }
    report = run_case(data)
    assert verify_document(report)["replayed"]
    assert report["result"]["quality_metrics"] == {
        "distance_to_target": 1,
        "disagreement": pytest.approx(2 / 3),
        "steps_to_convergence": 3,
        "oscillation_rate": 0,
    }
    modified = deepcopy(report)
    modified["case"]["policy"]["target"] = 14
    modified.pop("digest")
    modified["digest"] = sha256_hex(modified)
    with pytest.raises(ValueError):
        verify_document(modified)
    data["policy"] = {"method": "weighted_majority", "target": 10}
    report = run_case(data)
    assert report["result"]["value"] is None
    assert report["result"]["quality_metrics"]["distance_to_target"] is None
    assert all(r["state"]["x"] == data["initial"] for r in report["trace"]["records"])
    assert verify_document(report)["valid"]


def test_cycles():
    result = run_fixpoint(
        run_id="flip",
        initial_state={"x": 0},
        operator=lambda state, i: ({"x": 1 - state["x"]}, {}),
        config=ConsensusConfig(8),
        target=2,
    )
    assert verify_trace(result.trace)
    assert result.quality_metrics == {
        "oscillation_rate": 1,
        "steps_to_convergence": None,
        "distance_to_target": 2,
    }


def test_fixed_and_captured():
    answer = '{"value":0.8,"confidence":0.65}'
    captured = capture_response("A", "prompt", answer, domain="risk")
    assert captured.opinion.values == {"x_target": 0.8}
    assert captured.prompt_sha256 == sha256(b"prompt").hexdigest()
    assert make_perspective("B", 40, 0.7, domain="scoring")({}, 1).values == {"x_target": 40}
    assert make_perspective("C", 8, 0.5, domain="medical_capacity")({}, 2).values == {"x_target": 8}
    report = evaluate_responses(
        title="Late delivery",
        unit="fraction",
        initial=0,
        prompt="TEST_PRIVATE_PROMPT",
        responses={"A": answer, "B": answer},
        domain="risk",
        method="median",
    )
    assert verify_document(report)["replayed"] and "TEST_PRIVATE_PROMPT" not in json.dumps(report)
    for bad in ["{}", answer[:-1] + ',"name":"spoof"}', '{"confidence":0,"value":2}', "x" * 4097]:
        with pytest.raises(ValueError):
            capture_response("A", "p", bad, domain="risk")
    with pytest.raises(ValueError):
        make_perspective("", 1, 1)
    for domain in ["unknown", "medical_capacity"]:
        with pytest.raises(ValueError):
            make_perspective("A", 0.4, 1, domain=domain)
    with pytest.raises(ValueError):
        evaluate_responses(title="x", unit="y", initial=0, prompt="p", responses={})


def test_adversarial_fixture():
    from benchmarks.bench_adversarial import CASES, run_reference

    rows = [run_reference(c) for c in CASES]
    assert rows == json.loads(Path("bench/adversarial_v1.json").read_text())
    assert all(row["ok"] for row in rows)
    assert sum(row["status"] == "NONCONVERGED" for row in rows) == 3
    assert sum(row["status"] == "ABSTAINED" for row in rows) == 4
    assert len({r["trace_hash"] for r in rows}) == len(CASES)


def test_state_dependent_majority_and_abstention():
    from qisa import make_policy_operator

    def first(state, step):
        return Opinion("A", {"x_target": max(0, state["x"] - 1)}, 0.7)

    sources = [first, make_perspective("B", 20, 0.5)]
    result = run_fixpoint(
        run_id="decrement",
        initial_state={"x": 2, "y": 8},
        operator=make_policy_operator(sources, method="weighted_majority"),
        target=0,
    )
    assert result.final_state == {"x": 0, "y": 8} and result.steps == 4
    assert result.quality_metrics["distance_to_target"] == 0
    assert verify_trace(result.trace)
    operator = make_policy_operator(sources, method="median", min_coherence=0.8)
    state, decision = operator({"x": 2}, 0)
    assert state == {"x": 2} and decision["reason"] == "below_threshold"


def test_ordinal_profile_checks_all_alternatives():
    case = json.loads(Path("examples/ordinal.json").read_text())
    case["policy"]["domain"] = "scoring"
    assert run_case(case)["result"]["value"] == 12
    for ballot in case["policy"]["rankings"].values():
        ballot.insert(1, 101)
    with pytest.raises(ValueError):
        run_case(case)


@pytest.mark.parametrize(
    "name,choice,reason", [("ordinal", 12, None), ("abstain", None, "below_threshold")]
)
def test_documented_policies(name, choice, reason):
    case = json.loads(Path(f"examples/{name}.json").read_text())
    report = run_case(case)
    assert report["result"]["reason"] == reason and report["result"]["value"] == choice
    assert verify_document(report, report["digest"])["pinned"]


def test_benchmark_profiling():
    from benchmarks.bench_adversarial import run_case, run_reference

    row = run_case("deadlock_flipflop")
    assert row["ms"] >= 0 and row["peak_kb"] >= 0 and not row["error"]
    assert row["trace_hash"] == run_reference("deadlock_flipflop")["trace_hash"]
    invalid = run_case("unknown")
    assert invalid["status"] == "ERROR" and not invalid["ok"] and invalid["error"]

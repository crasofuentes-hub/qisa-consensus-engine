"""Properties of fixed policies, the wire encoding and an external reference."""

import json
from hashlib import sha256
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from qisa import make_policy_operator, run_fixpoint, verify_trace
from qisa.aggregation import METHODS
from qisa.profiles import make_perspective
from qisa.reports import run_case, verify_document
from qisa.traces import canonical_json_bytes, sha256_hex


@pytest.mark.parametrize("method", METHODS)
@settings(max_examples=50, deadline=None)
@given(
    initial=st.integers(-100, 100),
    floor=st.sampled_from([0.0, 0.2, 0.5, 1.0]),
    ballots=st.lists(
        st.tuples(st.permutations([-5, 0, 8]), st.integers(1, 10)), min_size=2, max_size=8
    ),
)
def test_fixed_policy_restart(method, initial, floor, ballots):
    rankings = {str(i): order for i, (order, _) in enumerate(ballots)}
    sources = [
        make_perspective(str(i), order[0], weight / 10) for i, (order, weight) in enumerate(ballots)
    ]
    operator = make_policy_operator(
        sources,
        method=method,
        min_coherence=floor,
        rankings=rankings if method == "borda" else None,
    )

    def run(state):
        return run_fixpoint(run_id="property", initial_state=state, operator=operator)

    start = {"x": initial, "context": {"keep": True}}
    first = run(start)
    restart = run(first.final_state)
    assert first.converged and first.steps <= 3 and restart.converged and restart.steps == 2
    assert first.final_state == restart.final_state
    assert first.trace.output_hash == restart.trace.output_hash
    assert restart.trace_hash == run(restart.final_state).trace_hash
    assert verify_trace(first.trace) and verify_trace(restart.trace)
    if first.trace.records[0].decision["abstained"]:
        assert first.final_state == start


def test_canonical_sha256_vector():
    document = {"ñ": "café", "x": [True, None, 1.0], "a": {"z": 1, "b": False}}
    raw = '{"a":{"b":false,"z":1},"x":[true,null,1.0],"ñ":"café"}'.encode("utf-8")
    assert canonical_json_bytes(document) == raw
    assert (
        sha256_hex(document) == "eddf3bbd3031cc339142d89b314641536519bca23e7ce2713da0dc0247f2f6c4"
    )


@given(st.dictionaries(st.text(max_size=12), st.integers(), min_size=2, max_size=12))
def test_mapping_insertion_order(values):
    reversed_values = dict(reversed(values.items()))
    assert sha256_hex({"nested": values}) == sha256_hex({"nested": reversed_values})


def test_replacement_requires_a_separate_reference():
    case = json.loads(Path("examples/delivery.json").read_bytes())
    original = run_case(case)
    case["proposals"][0]["value"] += 1
    replacement = run_case(case)
    assert verify_document(replacement)["valid"]
    with pytest.raises(ValueError, match="external reference"):
        verify_document(replacement, expected=original["digest"])
    # Replacing both the document and its anchor defeats this check.
    assert verify_document(replacement, expected=replacement["digest"])["valid"]


def test_reference_chains_without_engine_helpers():
    """A second implementation for the four fixed examples, including the endpoints."""

    def digest(value):
        wire = json.dumps(
            value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
        )
        return sha256(wire.encode("utf-8")).hexdigest()

    examples = json.loads(Path("bench/results_scenario_v1.json").read_bytes())
    assert len(examples) == 4
    for sample in examples.values():
        trace = sample["trace"]
        prev = "0" * 64
        assert trace["input_hash"] == digest(trace["records"][0]["state"])
        for i, row in enumerate(trace["records"]):
            header = {
                "step": i,
                "prev_step_hash": prev,
                "state_hash": digest(row["state"]),
                "decision_hash": digest(row["decision"]),
            }
            assert all(row[k] == value for k, value in header.items())
            prev = digest(header)
            assert prev == row["step_hash"]
        assert prev == trace["trace_hash"] == sample["trace_hash"]
        assert trace["output_hash"] == digest(sample["final_state"])


def test_high_confidence_can_select_a_wrong_value():
    case = json.loads(Path("examples/delivery.json").read_bytes())
    case["proposals"][1]["confidence"] = 1
    case["policy"] = {"method": "confidence", "target": 14}
    report = run_case(case)
    assert verify_document(report)["replayed"]
    assert report["result"]["value"] == 18
    assert report["result"]["quality_metrics"]["distance_to_target"] == 4


def test_observed_stability_cannot_predict_a_step_dependent_operator():
    def changes_later(state, step):
        return (dict(state) if step < 2 else {"x": 1}), {"step": step}

    result = run_fixpoint(run_id="late", initial_state={"x": 0}, operator=changes_later)
    assert result.converged and result.steps == 2
    assert changes_later(result.final_state, 2)[0] != result.final_state

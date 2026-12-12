from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from itertools import product

import pytest
from hypothesis import given, strategies as st
from bench.run_bench import run_all
from qisa import ConsensusConfig, run_fixpoint, trace_from_json, trace_to_json, verify_trace
from qisa.reports import verify_document
from qisa.traces import canonical_json_bytes, strict_loads, sha256_hex
from tools.export_trace_demo import op


@pytest.fixture
def trace():
    return run_fixpoint(run_id="test", initial_state={"x": 0}, operator=op).trace


@pytest.mark.parametrize(
    "field",
    ["state", "decision", "state_hash", "decision_hash", "step_hash", "prev_step_hash", "step"],
)
@pytest.mark.parametrize("index", [0, 2, -1])
def test_reject_each_field(trace, field, index):
    row = trace.records[index]
    value = {"state": {"x": 93}, "decision": {"choice": "wrong"}, "step": False}.get(
        field, "c" * 64
    )
    records = list(trace.records)
    records[index] = replace(row, **{field: value})
    assert not verify_trace(replace(trace, records=tuple(records)))


@pytest.mark.parametrize("field", ["trace_hash", "input_hash", "output_hash"])
def test_envelope(trace, field):
    assert not verify_trace(replace(trace, **{field: "a" * 64}))


def test_shape(trace):
    for bad in (
        None,
        replace(trace, run_id=1),
        replace(trace, records=()),
        replace(trace, records=trace.records[:-1]),
        replace(trace, records=(None,)),
    ):
        assert not verify_trace(bad)
    payload = trace_to_json(trace)
    for obj in (
        None,
        {},
        dict(payload, extra=2),
        dict(payload, final_state=None),
        dict(payload, records=2),
        dict(payload, records=[{}]),
    ):
        with pytest.raises(ValueError):
            trace_from_json(obj)
    for key, val in product(["decision", "state"], [None, "x", []]):
        row = replace(trace.records[0], **{key: val})
        assert not verify_trace(replace(trace, records=(row,) + trace.records[1:]))
    bad = replace(trace.records[0], state={"x": float("inf")})
    assert not verify_trace(replace(trace, records=(bad,) + trace.records[1:]))


def test_snapshot_mutable_callback():
    external = {"x": [0]}
    decision = {"history": []}

    def mutating(state, step):
        state["x"][0] += 1
        decision["history"].append(step)
        return state, decision

    res = run_fixpoint(
        run_id="change",
        initial_state=external,
        operator=mutating,
        config=ConsensusConfig(3, 2, "last"),
    )
    assert not res.converged
    assert external == {"x": [0]}
    assert res.final_state == {"x": [3]}
    res.final_state["x"].clear()
    decision["history"].clear()
    assert res.trace.records[0].decision["history"] == [0]
    assert res.trace.records[-1].state["x"] == [2]
    assert res.trace.final_state == {"x": [3]}
    data = trace_to_json(res.trace)
    assert verify_trace(trace_from_json(data))
    assert not verify_trace(replace(res.trace, final_state=None))
    data["final_state"]["x"].append(2)
    assert not verify_trace(trace_from_json(data))
    assert verify_trace(res.trace)


def test_original_reference_unchanged():
    original = strict_loads(Path("bench/results_scenario_v1.json").read_bytes())
    assert run_all() == original
    for row in original.values():
        assert verify_document(row["trace"])["valid"]


def test_external_pin(trace):
    data = trace_to_json(trace)
    digest = sha256_hex(data)
    assert verify_document(data, digest)["pinned"]
    changed = deepcopy(data)
    changed["run_id"] = "new"
    assert verify_trace(trace_from_json(changed))
    with pytest.raises(ValueError):
        verify_document(changed, digest)
    changed["records"][0]["decision"]["choice"] = "hold"
    with pytest.raises(ValueError):
        verify_document(changed)


@pytest.mark.parametrize("value", ['{"x":1,"x":2}', '{"x": [NaN]}', "1e999", '"\\udfff"', b"\xff"])
def test_invalid_json(value):
    with pytest.raises(ValueError):
        strict_loads(value)


def test_ambiguous_keys():
    with pytest.raises(ValueError):
        canonical_json_bytes({"1": 0, 1: 0})
    with pytest.raises(TypeError):
        run_fixpoint(run_id=None, initial_state={}, operator=op)


@given(st.lists(st.integers(), max_size=8))
def test_payload_roundtrip(values):
    t = run_fixpoint(run_id="a", initial_state={"x": 0, "extra": values}, operator=op).trace
    data = json.loads(json.dumps(trace_to_json(t)))
    assert verify_trace(trace_from_json(data))
    data["records"][-1]["state"]["extra"].append(0)
    assert not verify_trace(trace_from_json(data))


def test_stress_scenarios():
    from benchmarks.bench_adversarial import run_case

    cases = [run_case(k) for k in ["choice_conflict_3way", "deadlock_flipflop", "numeric_spread"]]
    assert [c["status"] for c in cases] == ["OK", "NONCONVERGED", "OK"]
    assert [c["steps"] for c in cases] == [3, 64, 3]
    assert len({c["trace_hash"] for c in cases}) == 3

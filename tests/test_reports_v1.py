import json
from pathlib import Path
from itertools import permutations
from copy import deepcopy
import pytest

from qisa.agents import collect_case
from qisa.reports import run_case, verify_document
from qisa.traces import sha256_hex
from qisa.cli import main, read_document
from tools import verify_trace_json
from tools.export_trace_demo import op
from qisa import run_fixpoint, trace_to_json


@pytest.fixture
def case():
    return read_document(Path("examples/delivery.json"))


def test_order(case):
    ref = run_case(case)
    assert ref["result"]["value"] == 14 and ref["result"]["median"] == 14
    assert ref["result"]["weighted_mean"] == pytest.approx(14.56916996)
    assert ref["result"]["coherence"] == 0.2
    for order in permutations(case["proposals"]):
        assert run_case(dict(case, proposals=list(order))) == ref


def test_equal_confidence(case):
    for p in case["proposals"]:
        p["confidence"] = 0.5
    a = run_case(case)
    case["proposals"].reverse()
    b = run_case(case)
    assert a == b and a["result"]["tied"] is True
    case["initial"] = a["result"]["value"]
    assert run_case(case)["result"]["steps"] == 2


def test_invalid(case):
    bad = [
        {},
        [],
        dict(case, title=" "),
        dict(case, unit="\n"),
        dict(case, initial=True),
        dict(case, proposals=[{}] * 2),
        dict(case, proposals=[]),
        dict(case, proposals=[{}] * 33),
    ]
    for key, val in [
        ("value", None),
        ("value", float("nan")),
        ("value", float("inf")),
        ("value", 1e10),
        ("confidence", -1),
        ("confidence", 2),
        ("name", " planning "),
    ]:
        copy = deepcopy(case)
        copy["proposals"][0][key] = val
        bad.append(copy)
    zero = deepcopy(case)
    for p in zero["proposals"]:
        p["confidence"] = 0
    for obj in bad + [zero]:
        with pytest.raises(ValueError):
            run_case(obj)


def test_replay(case):
    report = run_case(case)
    assert verify_document(report, report["digest"])["replayed"]
    modified = deepcopy(report)
    modified["result"]["winner"] = "Other"
    modified.pop("digest")
    modified["digest"] = sha256_hex(modified)
    for invalid in [1, {"format": "unsupported"}, modified, dict(report, extra=0)]:
        with pytest.raises(ValueError):
            verify_document(invalid)


def test_provider_capture():
    called = []

    def model(prompt):
        called.append(prompt)
        return '{"value":3,"confidence":0.7}'

    def request(providers):
        return collect_case(title="Demand", unit="items", initial=0, providers=providers)

    report = request({"provider_a": model, "provider_b": model})
    assert verify_document(report)["valid"] and len(called) == 2
    with pytest.raises(ValueError):
        request({})
    with pytest.raises(ValueError):
        request({"A": model, " a ": model})
    for bad in ["x" * 4097, "{}", '{"name":"a"}', '{"confidence":true,"value":false}']:
        with pytest.raises(ValueError):
            request({"a": lambda _, value=bad: value, "b": model})
    assert len(called) == 2


def test_cli(tmp_path, capsys):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert main(["run", "examples/delivery.json", "-o", a]) == 0
    assert main(["verify", a]) == 0
    pin = json.loads(capsys.readouterr().out)["digest"]
    assert main(["replay", a, "--expect", pin, "-o", b]) == 0
    assert a.read_bytes() == b.read_bytes()
    assert main(["run", "examples/delivery.json", "-o", a]) == 2
    assert main(["verify", a, "--expect", "bad"]) == 2
    assert main(["verify", tmp_path / "missing"]) == 2
    b.write_bytes(b" " * (1048576 + 1))
    assert main(["verify", b]) == 2
    b.write_text(
        json.dumps(trace_to_json(run_fixpoint(run_id="x", initial_state={}, operator=op).trace))
    )
    assert main(["replay", b]) == 2


def test_legacy_wrapper(tmp_path, monkeypatch):
    f = tmp_path / "trace.json"
    monkeypatch.setattr("sys.argv", ["verify_trace_json.py", str(f)])
    t = run_fixpoint(run_id="demo", initial_state={"x": 0}, operator=op).trace
    data = trace_to_json(t)
    f.write_text(json.dumps(data))
    assert verify_trace_json.main() == 0
    data["records"][0]["decision"]["choice"] = "hold"
    f.write_text(json.dumps(data))
    assert verify_trace_json.main() == 2
    f.write_text("[]")
    assert verify_trace_json.main() == 2


def test_entry_points(monkeypatch):
    import runpy
    import qisa.fixpoint as fixed
    import qisa.metrics as metrics

    assert fixed.run_fixpoint is run_fixpoint
    assert metrics.numeric_variance([1, 3]) == 1
    monkeypatch.setattr("sys.argv", ["qisa", "--version"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("qisa.__main__", run_name="__main__")
    assert exc.value.code == 0

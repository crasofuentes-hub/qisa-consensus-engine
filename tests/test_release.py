import json
from pathlib import Path
import re
import tomllib
import pytest

import qisa
from qisa.traces import strict_loads, trace_from_json
from qisa.reports import verify_document


def test_release_identity():
    version = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf8"))["project"]["version"]
    assert qisa.__version__ == version
    assert json.loads(Path(".zenodo.json").read_text(encoding="utf8"))["version"] == version
    citation = Path("CITATION.cff").read_text(encoding="utf8")
    assert f"version: {version}" in citation.splitlines()
    assert Path("README.md").read_text(encoding="utf8").splitlines()[0].endswith(" " + version)
    assert (
        re.findall(r"^## \[([^]]+)\]", Path("CHANGELOG.md").read_text(encoding="utf8"), re.M)[0]
        == version
    )
    assert f'class="version">{version}</span>' in Path("src/qisa/web/index.html").read_text(
        encoding="utf8"
    )
    assert Path(f"RELEASE_NOTES_v{version}.md").is_file()


@pytest.mark.parametrize(
    "field,value",
    [
        ("step", False),
        ("step", 1),
        ("step", "0"),
        ("step", 0.0),
        ("state", []),
        ("decision", None),
        ("step_hash", "f"),
        ("state_hash", "Z" * 64),
        ("prev_step_hash", 1),
    ],
)
def test_strict_wire_steps(field, value):
    trace = strict_loads(Path("bench/results_scenario_v1.json").read_bytes())["qisa"]["trace"]
    trace["records"][0][field] = value
    with pytest.raises(ValueError):
        trace_from_json(trace)


def test_invalid_header_and_duplicate():
    trace = strict_loads(Path("bench/results_scenario_v1.json").read_bytes())["qisa"]["trace"]
    for invalid in [dict(trace, run_id=2), dict(trace, input_hash="bad"), dict(trace, records=[])]:
        with pytest.raises(ValueError):
            verify_document(invalid)
    with pytest.raises(ValueError, match="Duplicate"):
        strict_loads('{"records":[{"step":0,"step":1}]}')


def test_stable_restarts():
    def hold(state, step):
        return dict(state), {"choice": "hold"}

    a = qisa.run_fixpoint(run_id="initial", initial_state={"x": 1}, operator=hold)
    b = qisa.run_fixpoint(run_id="restart", initial_state=a.final_state, operator=hold)
    assert a.final_state == b.final_state and a.trace_hash == b.trace_hash

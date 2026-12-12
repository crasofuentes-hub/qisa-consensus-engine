# QISA Consensus Engine 0.3.0

QISA combines numeric proposals and ranked alternatives, can abstain when evidence conflicts and reproduces each saved decision offline. The Python library also supports custom bounded state transitions. It requires Python 3.11 or newer and uses only the standard library at runtime.

**Source version 0.3.0** keeps the previous report format for legacy inputs. The public API is still evolving. See the [quality bar](docs/quality_bar.md) for verified builds and pending distribution checks.

## Try it

The portable bundle includes a Spanish workbench. Extract the entire ZIP and open **ABRIR-QISA.cmd** on Windows. On any supported platform run the following command in the extracted folder.

```sh
python QISA.pyz serve --open
```

The terminal prints a private loopback address. Keep it open during use. Stop with Ctrl+C. The workbench starts with a delivery estimate. Change a proposal, calculate, inspect each step and export a JSON report. Copy the digest to an independent record. You can reopen the report with that digest. Use the print button to save a human-readable PDF.

## Install from source

```sh
python -m pip install .
python -m qisa run examples/delivery.json -o delivery-report.json
python -m qisa verify delivery-report.json
python -m qisa replay delivery-report.json -o reproduced.json
python -m qisa serve --open
```

The same commands work with the installed `qisa` entry point or the portable `python QISA.pyz` prefix. Output paths must be new. To compare an independent report digest, pass `--expect` followed by the 64 hexadecimal digits to verify or replay. Exit code 2 means the input, reference or operation failed.

## How to interpret a decision

In the delivery example Operations proposes 14 days with 91% confidence. Planning proposes 18 at 78%, and Logistics proposes 12 at 84%. QISA selects **14 days**. Each score uses the same positive group coherence factor, so the highest assigned confidence wins under normal numeric precision. A stable identifier resolves equal scores. Confidence is supplied by the caller. It has no built-in calibration.

Choose a decision rule in the workbench or supply a policy in JSON.

| Method | Decision |
|---|---|
| Confidence | Select one source using confidence and a common coherence factor |
| Weighted majority | Require more than half the combined confidence on one value |
| Median | Give each source equal weight and take the central value |
| Borda | Sum rank points and abstain on a tie for first |

The [ordinal example](examples/ordinal.json) selects 12 and reports a distance of 1 from the target. The [conflict example](examples/abstain.json) fails its coherence threshold and returns a null value. A stable state can mean abstention. Inspect the decision before acting. See [metrics and rules](docs/theory.md) for the definition of disagreement, oscillation and convergence.

The workbench shows the median and the confidence-weighted mean alongside the selection. Changing the unit can affect the coherence value. Repetition demonstrates stability of the supplied computation. It cannot establish that the selected estimate is true.

## Integration

```python
from pathlib import Path
from qisa.cli import read_document
from qisa.reports import run_case, verify_document

case = read_document(Path("examples/delivery.json"))
report = run_case(case)
assert report["result"]["value"] == 14
assert verify_document(report)["replayed"]
```

For custom state transitions see [the operator example](examples/audit_demo.py). For captured model outputs see [the callback example](examples/risk_assessment.py). The [integration guide](docs/api.md) covers typed inputs, recorded model responses, the standalone Node.js connector, basic authentication and request limits. The engine never calls a model during iteration or replay.

## Audit and benchmarks

After installing the [development dependencies](docs/reproducibility.md), run the offline checks.

```sh
python -m qisa run examples/ordinal.json -o ordinal-report.json
python -m qisa verify ordinal-report.json
python -m pytest
python -m bench.make_results_table
python benchmarks/bench_adversarial.py
```

The suite regenerates four historical results and [eleven conflict scenarios](bench/adversarial_v1.json). The [technical note](paper/PAPER.md) links each claim to its tests.

| Guide | Scope |
|---|---|
| [API](docs/api.md) | Local HTTP, Python providers and limits |
| [Verification](docs/verification.md) | Hashes, trust boundary and migration |
| [Architecture](docs/architecture.md) | State, reports and interfaces |
| [Decision rule](docs/theory.md) | Scoring and tie-breaking |
| [Testing](docs/reproducibility.md) | Local validation and rebuilding |
| [Release notes](CHANGELOG.md) | Changes from 0.2.4 |

[Release checklist](docs/quality_bar.md) · [MIT license](LICENSE) · Oscar Fuentes Fernández.

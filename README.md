# QISA Consensus Engine 1.0.0

QISA evaluates numeric proposals, records every decision and reproduces a saved case offline. The Python library also supports custom bounded state transitions. It requires Python 3.11 or newer and uses only the standard library at runtime.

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

For custom state transitions see [the operator example](examples/audit_demo.py). For captured model outputs see [the callback example](examples/risk_assessment.py). The CLI and workbench never request credentials or invoke models.

| Guide | Scope |
|---|---|
| [API](docs/api.md) | Local HTTP, Python providers and limits |
| [Verification](docs/verification.md) | Hashes, trust boundary and migration |
| [Architecture](docs/architecture.md) | State, reports and interfaces |
| [Decision rule](docs/theory.md) | Scoring and tie-breaking |
| [Testing](docs/reproducibility.md) | Local validation and rebuilding |
| [Release notes](CHANGELOG.md) | Changes from 0.2.4 |

The sandbox build is based on [8e23c75d](https://github.com/crasofuentes-hub/qisa-consensus-engine/commit/8e23c75d5df10d9d818549220c6ffa5d2bf35ec1). No publication or hosted service is implied. [MIT license](LICENSE) · Oscar Fuentes Fernández.

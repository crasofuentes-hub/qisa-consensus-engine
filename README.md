# QISA Consensus Engine 0.3.0

[![CI on main](https://github.com/crasofuentes-hub/qisa-consensus-engine/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/crasofuentes-hub/qisa-consensus-engine/actions/workflows/ci.yml)
[![Local Python statement coverage 100%](docs/badges/coverage.svg)](docs/quality_bar.md)
[![Python 3.11 or newer](docs/badges/python.svg)](pyproject.toml)
[![MIT license](docs/badges/license.svg)](LICENSE)

**QISA combines numeric proposals and ranked preferences into a decision you can replay offline.** Choose a voting rule and inspect every step. If the proposals fail your threshold, QISA can abstain. Verify a saved report against a digest you kept separately.

**Release status** · **0.3.0** is an unreleased source revision. The published software on [GitHub Releases](https://github.com/crasofuentes-hub/qisa-consensus-engine/releases/tag/v0.2.4) and [PyPI](https://pypi.org/project/qisa-consensus-engine/0.2.4/) is **0.2.4**. Install from this checkout for the examples below. See the [release checklist](docs/quality_bar.md).

## Why QISA

Suppose three teams estimate a delivery at 12, 14 and 18 days. The median gives 14. A strict weighted majority can abstain because no value has more than half the weight. QISA records the inputs, rule and outcome so another person can reproduce the decision.

| Property | Scope | Evidence |
|---|---|---|
| Determinism | Identical inputs, settings and pure operators reproduce the step chain | [Property tests](tests/test_property_determinism.py) |
| Bounded iteration | Fixed reports stabilize in at most three transitions. Custom operators have a step budget | [Proof and counterexamples](docs/convergence.md) |
| Idempotence | A stationary fixed point preserves the output. The trace also depends on the path taken | [Generated restart cases for all four rules](tests/test_audit_properties.py) |
| Tamper evidence | Verification recomputes state and decision hashes, checks links and validates both endpoints | [Integrity tests](tests/test_integrity_v1.py) |

The core runs on the Python standard library. It uses no random sampling or network calls. “Quantum-Inspired System of AI Consensus” is the historical expansion of QISA. The implementation uses classical arithmetic, voting rules and SHA-256. It requires no quantum hardware.

## Installation

Use Python 3.11 or newer. From a fresh terminal, clone the repository and create an isolated environment.

```sh
git clone https://github.com/crasofuentes-hub/qisa-consensus-engine.git
cd qisa-consensus-engine
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux, or `./.venv/Scripts/Activate.ps1` in Windows PowerShell. Then install the package.

```sh
python -m pip install --only-binary=:all: --require-hashes -r uv-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m qisa --version
```

Use `python -m pip install .` for the runtime alone. For local tests with pinned development tools, follow the [reproduction guide](docs/reproducibility.md).

## Quick start

Run [examples/quickstart.py](examples/quickstart.py) or paste this into Python.

```python
from qisa import make_policy_operator, run_fixpoint, verify_trace
from qisa.profiles import make_perspective

sources = [
    make_perspective("Warehouse", 12, 0.8),
    make_perspective("Logistics", 14, 0.9),
    make_perspective("Planning", 18, 0.7),
]
result = run_fixpoint(
    run_id="delivery",
    initial_state={"x": 10},
    operator=make_policy_operator(sources, method="median"),
)
print(result.final_state["x"], result.steps, result.converged)
print(result.trace_hash)
print(verify_trace(result.trace))
```

The output gives the selected delivery time, transition count and convergence flag, followed by the trace hash and verification result.

```text
14.0 3 True
53f2dcac7a96d5f3af5defd395c1751c801d4e2c3e483a06a0a7e66b4d6c6c9e
True
```

To explore the same rules in the Spanish workbench, run `python -m qisa serve --open`. The browser connects to the local process. Choose **Entrega**, change the rule and export the JSON. Stop the process with Ctrl+C. See the [portable build instructions](tools/README.md).

## How it works

```mermaid
flowchart TD
    A[Initial state and perspectives] --> B[Apply the decision rule]
    B --> C[Record state, decision and linked hashes]
    C --> D{Stable twice?}
    D -->|Yes| E[Return stable state and trace]
    D -->|No| F{Step budget left?}
    F -->|Yes| B
    F -->|No| G[Report non-convergence or raise]
```

The diagram uses the default stability window. Each step commits to its index, the preceding step hash and the hashes of the pre-transition state and decision. A changing final transition carries a separate output state.

| Rule | Decision |
|---|---|
| Confidence | Select the highest score, with a stable identifier to break ties |
| Weighted majority | Require strictly more than half the total confidence on one value |
| Median | Take the central value or the average of the middle pair |
| Borda | Sum rank points and abstain on a tie for first |

A minimum coherence threshold can veto any rule. In policy reports check `result.abstained` before consuming the value. See [metrics and policies](docs/theory.md) and the [Python, Node.js and HTTP interfaces](docs/api.md).

## Trace export and verification

Use the CLI for a full report with captured inputs. Choose new paths for output files.

```sh
python -m qisa run examples/ordinal.json -o report.json
python -m qisa verify report.json
python -m qisa replay report.json -o reproduced.json
```

For an independent check, pass `--expect` with the report digest saved in a separate trusted record. For a bare trace, use the [standalone tools](tools/README.md).

```sh
python tools/export_trace_demo.py
python tools/verify_trace_json.py tools/_artifacts/trace_demo.json
```

With Docker, these commands run both tools in one disposable container. The output stays inside the container.

```sh
docker build -t qisa-consensus-engine:dev .
docker run --rm qisa-consensus-engine:dev sh -c "python tools/export_trace_demo.py && python tools/verify_trace_json.py tools/_artifacts/trace_demo.json"
```

## Benchmarks

```sh
python -m bench.make_results_table
python -m bench.compare_forecasts
python benchmarks/bench_adversarial.py
```

| Evaluation | Observed result | Evidence |
|---|---|---|
| Fixed proposals | Confidence selected 2, single source 3, weighted mean 1.717949 and binned voting 0 | [Four historical traces](bench/results_scenario_v1.json) |
| Monthly forecasts | Confidence matched the best individual source in all 120 months. Both had mean absolute error of 0.396250 ppm | [Data, eight methods and error table](docs/comparisons.md) |
| Conflict and stopping | Four selections, four abstentions and three cases stopped at 64 steps | [Eleven results](benchmarks/RESULTS.md) |

Weighted majority made 46 forecasts and abstained on 74. On the same 46 months, its error matched the confidence rule. Compare methods on the same observations and report abstentions alongside error.

## Validation

Verify a reviewed commit from a clean Git checkout with the development tools installed. Choose a new output file.

```sh
python tools/verify_checkout.py --output qisa-check.json
```

The [verifier](tools/verify_checkout.py) exports the committed files twice, compares build hashes, checks the [wheel inventory](sbom/qisa.cdx.json) and runs Ruff, strict mypy and pytest. Its unsigned JSON receipt identifies the commit, Python version, measurements and artifacts. See [how to repeat and compare checks](docs/reproducibility.md) and [how the build is pinned](docs/supply-chain.md).

The [local Linux checks](docs/quality_bar.md) passed **140 tests** and measured **100% Python statement coverage** against a **95% minimum** on Python 3.11, 3.12 and 3.13. The local badge reports this snapshot. [GitHub Actions](https://github.com/crasofuentes-hub/qisa-consensus-engine/actions) and [Codecov](https://codecov.io/gh/crasofuentes-hub/qisa-consensus-engine) track hosted results separately. This revision has no hosted CI result.

## Project layout

| Path | Role |
|---|---|
| [src/qisa](src/qisa/) | Python engine, CLI, local server and browser workbench |
| [examples](examples/) · [integrations](integrations/) | Runnable examples and the standalone Node.js connector |
| [tests](tests/) · [tools](tools/README.md) | Regression tests, trace utilities and portable build |
| [bench](bench/README.md) | Importable reference methods, data and pinned fixtures |
| [benchmarks](benchmarks/README.md) | Adversarial runner and generated report |
| [docs](docs/) | Rules, integration, verification and reproduction instructions |
| [paper](paper/README.md) · [arxiv](arxiv/README.md) | Claims linked to tests and the typeset research note |

## Limitations

- An attacker who can replace both the report and the trusted reference can produce a consistent replacement. See the [threat model](docs/threat-model.md).
- A step limit bounds completed transitions. Custom callbacks can block, cycle or depend on hidden state.
- Confidence comes from the caller. In a [counterexample](tests/test_audit_properties.py), a proposal with confidence 1 wins and misses the target by four days. Replay still succeeds. Validate sources and units separately.

## Citing

Use [CITATION.cff](CITATION.cff) with the exact commit you evaluated. The linked Zenodo record contains the **v0.2.4 archive**. Its version field reads 0.1.1. No DOI is claimed for 0.3.0.

[![Zenodo DOI for the earlier archive](https://zenodo.org/badge/DOI/10.5281/zenodo.18621181.svg)](https://doi.org/10.5281/zenodo.18621181)

## Contributing and security

Oscar Fuentes Fernández maintains QISA. Independent reproductions are welcome. A useful review includes the exact commit, operating system, Python version, receipt and any discrepancies. Omit private inputs and credentials.

Read the [contribution guide](CONTRIBUTING.md), [code of conduct](CODE_OF_CONDUCT.md), [security policy](SECURITY.md) and [changelog](CHANGELOG.md).

## License

[MIT](LICENSE) · Oscar Fuentes Fernández.

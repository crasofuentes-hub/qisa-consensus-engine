# Quality bar for QISA 0.3.0

The checks below distinguish observed local results from external release gates. Follow [the reproduction instructions](reproducibility.md) for the commands and [the technical note](../paper/PAPER.md) for the limits of each claim.

## Engineering

- [x] Ruff lint and formatting checks across the tree. Mypy checks all 21 Python package modules in strict mode. Run the [local hooks](../CONTRIBUTING.md) with the hashed development tools.
- [x] Linux on Python 3.11, 3.12 and 3.13. Each interpreter passed 140 tests with 100% statement coverage of the measured Python package. The gate is 95%.
- [x] Chromium on Linux. Validate imports, independent digest comparison, altered file rejection, all four methods, narrow layouts and PDF printing with [check_workbench.py](../tools/check_workbench.py).
- [x] Exercise Basic authentication and request limits on IPv4 loopback and validate the [OpenAPI 3.1 document](../src/qisa/openapi.json). See [service tests](../tests/test_service.py).
- [x] Run the [standalone Node.js connector check](../integrations/check.mjs) against a wheel installed in an isolated environment.

### Linux validation snapshot

| CPython | Passed | Statements measured in src/qisa | Missed | Coverage |
|---|---:|---:|---:|---:|
| 3.11.18 | 140 | 870 | 0 | 100% |
| 3.12.16 | 140 | 870 | 0 | 100% |
| 3.13.5 | 140 | 870 | 0 | 100% |

The coverage badge is a local measurement. It excludes JavaScript, branch coverage and platform checks. The hosted [CI definition](https://github.com/crasofuentes-hub/qisa-consensus-engine/blob/main/.github/workflows/ci.yml) has two coverage checks, an initial 70% threshold followed by a 95% gate. The stricter 95% is used for local qualification. A workflow definition alone supplies no evidence of a successful run.

## Computation and audit

- [x] Bounded iteration, convergence and explicit termination policies. See [convergence](../tests/test_convergence.py) and [non-convergence](../tests/test_nonconvergence_policy.py).
- [x] Hypothesis exercises [determinism](../tests/test_property_determinism.py), [mutation detection](../tests/test_property_trace_tamper.py) and [stable restart across all four fixed policies](../tests/test_audit_properties.py). Identical records reproduce the step chain. See [idempotence](../tests/test_idempotence.py) and [release checks](../tests/test_release.py).
- [x] Check a fixed Unicode digest vector, key reordering and all four historical chains with a second calculation. Test a replaced anchor, a late change and a confident but wrong decision in [audit properties](../tests/test_audit_properties.py).
- [x] Trace export, state and decision hash recomputation, chain validation, strict JSON decoding and malformed step rejection. See [integrity](../tests/test_integrity_v1.py) and [release checks](../tests/test_release.py).
- [x] Offline reproduction with a trusted reference and negative cases in [report tests](../tests/test_reports_v1.py). Verify both report formats in [policy tests](../tests/test_policy.py).
- [x] Regenerate the full [historical fixture](../bench/results_scenario_v1.json), validate its schema and generate the comparison table. See [schema checks](../tests/test_bench_artifact.py).
- [x] Regenerate [eleven adversarial outcomes](../bench/adversarial_v1.json) including two cycles, drift and four abstentions. Compare JSON, CSV and Markdown across runs.
- [x] Compare eight [forecast methods](comparisons.md) on 120 months and report errors for the 46 common decisions. See [input checks and regression tests](../tests/test_forecasts.py).

## Documentation and packaging

- [x] Check the README example, its output, local Markdown links, balanced code blocks and regenerated adversarial results with [documentation tests](../tests/test_documentation.py).
- [x] Installation, offline audit, [contract](api.md), [baselines and failure cases](comparisons.md), reproducibility, evidence and [changelog](../CHANGELOG.md).
- [x] Source, package, citation, Zenodo metadata, OpenAPI, workbench and CLI agree on 0.3.0.
- [x] Check both distributions with Twine. Install the wheel in isolation, rebuild from the source archive and verify the portable application.
- [x] Compare hashes across two clean exports and check the wheel contents against the [CycloneDX inventory](../sbom/qisa.cdx.json). See [build scope](supply-chain.md).

## External verification still required

- [ ] Independent reproduction with a second reviewer and a comparison of receipts.
- [ ] Docker builds and image comparison on a fixed platform.
- [ ] Release owner signature and independent verification of the distribution manifest.

- [ ] Native Windows validation of the launcher and workbench.
- [ ] Hosted CI on Linux and Windows for Python 3.11 and 3.12 for this revision.
- [ ] Hosted CI artifact upload of benchmark CSV and Markdown.
- [ ] Remote Git tag v0.3.0 resolves to the reviewed commit.
- [ ] GitHub Release for v0.3.0 with verified downloadable files.
- [ ] Published PyPI 0.3.0 hashes match the reviewed distributions.
- [ ] Zenodo version record and DOI identify the 0.3.0 software archive.

Local checks establish the tested behavior only. They do not certify remote publication, platform compatibility beyond those tests, predictive accuracy or arbitrary user-supplied operators.

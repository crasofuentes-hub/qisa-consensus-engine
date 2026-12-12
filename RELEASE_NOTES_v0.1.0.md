# QISA Consensus Engine — v0.1.0

## Scope
First reference release of a **deterministic, auditable consensus engine** with explicit fixpoint semantics.

## Historical scope
- Deterministic bounded iteration for the included examples. See the [current proof and limits](docs/convergence.md).
- Tamper-evident trace hashing (hash chain per step)
- Verifiable trace export and verification
- Reproducible benchmark harness with pinned results

## What is included
- Multi-perspective opinions + deterministic consensus operator
- Trace export (`trace_to_json`) and verification (`verify_trace`)
- Benchmark harness (`bench.run_bench`) with baselines
- Auto-generated comparison table from pinned JSON results
- Tests covering convergence, idempotence, tamper-evidence, and benchmarks

## Runtime scope

The core performs deterministic aggregation offline. Model inference remains external.

## Reproducibility

```bash
python -m bench.run_bench
python -m bench.make_results_table
```


## Status
These notes describe the historical release. For current verification behavior and migration guidance, see [Verification](docs/verification.md).

# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog and the project follows Semantic Versioning (major.minor.patch) as an operational convention.

## [1.0.0] — Sandbox build

- Recompute every decision and state digest during verification and validate both ends of a trace.
- Snapshot nested callback data. Add an optional final state for changing terminal transitions.
- Reject ambiguous JSON, malformed step records and invalid iteration bounds. Older incomplete outputs require recovery.
- Add portable CLI, local HTTP endpoints and a Spanish workbench for comparing numeric proposals and replaying exported reports.
- Add an independent digest check, an opt-in model callback bridge, examples and regression tests.
- Preserve the four pinned benchmark outputs across tested Python versions and exercise a bounded two-state cycle.

## [0.1.0] - 2026-02-08
### Added
- Deterministic fixpoint engine with convergence and idempotence tests.
- Tamper-evident trace hash chain with offline verification.
- Trace export (`trace_to_json`) and verification (`verify_trace`).
- Multi-perspective opinions and deterministic consensus operator.
- Reproducible benchmark harness with baselines and pinned results artifact.
- Auto-generated comparisons table from pinned benchmark JSON.
- CI for Windows/Linux and Python 3.11/3.12, plus Ruff formatting/linting.
- Reference paper mapping claims to repository verification artifacts.

### Notes
- Release tag: `v0.1.0`

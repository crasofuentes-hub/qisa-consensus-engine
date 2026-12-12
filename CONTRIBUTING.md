# Contributing to QISA

Start with a small case someone else can reproduce. Describe the expected decision, what happened and why the difference matters. Before sharing a security concern, read [SECURITY.md](SECURITY.md). Follow the [code of conduct](CODE_OF_CONDUCT.md) in project spaces.

## Development environment

Use Python 3.11 or newer in a fresh virtual environment. Activate it as described in the [installation instructions](README.md#installation), then run the following from the repository root.

```sh
python -m pip install --only-binary=:all: --require-hashes -r uv-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m ruff check .
python -m ruff format --check .
python -m mypy --strict src/qisa
python tools/build_sbom.py --check
python -m pytest -ra --cov=src/qisa --cov-report=term-missing --cov-fail-under=95
```

Run `python -m pre_commit run --all-files` to run the four local hooks. To opt in to automatic local checks, use `python -m pre_commit install` in your own clone with the environment active. The hooks use its tools. If you change package files, review the contents and refresh the [inventory](docs/supply-chain.md) with `python tools/build_sbom.py`.

See [reproduction instructions](docs/reproducibility.md) for type checks, cross-version testing, connector checks and optional browser validation. Record what you actually ran, including any skipped environments.

## Review expectations

- Keep public inputs, return types and historical reports compatible. Propose a migration and regression cases before changing a wire format.
- Keep the core deterministic. Capture model output before iteration. Use synthetic inputs in tests unless a benchmark identifies its public source and extraction method.
- For a new rule, describe tie handling, abstention, invalid input and the limits of any convergence claim. Include an example where the method struggles.
- For benchmark changes, compare the same inputs and report abstentions. Discuss expected differences before changing pinned JSON. Keep timing and memory out of exact comparisons.
- For documentation, run the examples and verify local links. The quick start and forecast table are checked against live output.
- Keep changes focused and use the pull request checklist. The [repository owner](https://github.com/crasofuentes-hub/qisa-consensus-engine/blob/main/.github/CODEOWNERS) reviews changes. Release tags, publishing and workflow changes are separate maintenance tasks.

## Language

Write documentation, source comments, tests, benchmark descriptions, release notes and package metadata in English. Preserve localized user-interface text and its test fixtures. The Spanish workbench is an intentional localization.

# Local validation

From the repository root, create a fresh virtual environment, activate it and run these commands. The development lock is a pip requirements file.

```sh
python -m pip install -r uv-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m ruff check .
python -m ruff format --check .
python -m pytest -ra --cov=src/qisa --cov-report=term-missing --cov-fail-under=95
python -m bench.make_results_table
python -m bench.compare_forecasts
python benchmarks/bench_adversarial.py
python tools/export_trace_demo.py
python tools/verify_trace_json.py tools/_artifacts/trace_demo.json
python tools/build_portable.py
python -m hatchling build
```

Run the tests under Python 3.11, 3.12 and 3.13 independently. Use `python -m mypy --check-untyped-defs --python-version 3.11 src/qisa` with mypy installed separately. Statement coverage concerns measured Python lines. It excludes the browser, operating system and model providers.

## Reference data

The [monthly benchmark](comparisons.md) uses a [fixed extract](../bench/data/README.md). Run `python -m bench.compare_forecasts` to regenerate both error columns. The common-month comparison includes only months with a decision from every rule. The test suite checks the normalized CSV digest, method outputs and the entire printed table.

The suite compares all four historical results including every step against `bench/results_scenario_v1.json`. It checks each adversarial row against `bench/adversarial_v1.json`. The runner writes JSON, CSV and Markdown under `benchmarks/_results`. Keep the pinned inputs unchanged during checks. Only the CSV and Markdown paths are configured for hosted artifact upload. No hosted execution is needed for local checks.

Expect eleven cases with four selections, four abstentions, two cycles and one drift. The last three stop at 64 steps and carry NONCONVERGED. Repeated local runs should produce identical files. The profiling interface run_case also records time and peak memory in a separate profile.csv. Exclude that machine-dependent file from comparisons.

## Package and connector

Check distribution metadata with `python -m twine check --strict dist/*.whl dist/*.tar.gz` and the API with `python -m openapi_spec_validator src/qisa/openapi.json`. These optional checks require Twine and openapi-spec-validator separately. In a second, clean environment, install the built wheel and run the following from the checkout.

```sh
python -I -m qisa --version
node integrations/check.mjs python
python -I -S dist/QISA.pyz run examples/ordinal.json -o ordinal.json
python -I -S dist/QISA.pyz verify ordinal.json
```

The connector test runs a local interpreter, verifies a reference digest, compares replay bytes, rejects a changed document and checks abstention. Use the full path to the second environment's Python if needed. To compare builds, extract the source distribution to a fresh directory, repeat the Hatchling and portable builds with identical tooling and compare SHA-256 checksums.

## Browser

Start the local workbench with `python -m qisa serve --port 8765`. Open the printed URL. Edit a proposal and calculate, switch methods, download a report and load it with an independent digest. Check that an edited report fails. Inspect narrow and wide layouts and print a Letter page. Repeat on native Windows before claiming validation there.

For optional automation install Playwright and Chromium in a separate test environment. Run `python tools/check_workbench.py http://127.0.0.1:8765/` against the running server. The environment variable QISA_CHROMIUM can select an installed Chromium binary. The script writes a fresh test folder with desktop and mobile views, downloaded JSON and a printed PDF.

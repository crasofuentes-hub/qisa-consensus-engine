# Local validation

From the repository root, create a fresh virtual environment, activate it and run these commands. The development lock is a pip requirements file.

```sh
python -m pip install -r uv-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m ruff check .
python -m ruff format --check .
python -m pytest -ra --cov=src/qisa --cov-report=term-missing --cov-fail-under=95
python -m bench.make_results_table
python benchmarks/bench_adversarial.py
python tools/export_trace_demo.py
python tools/verify_trace_json.py tools/_artifacts/trace_demo.json
python tools/build_portable.py
python -m hatchling build
```

The optional type check uses `python -m mypy --check-untyped-defs --python-version 3.11 src/qisa` with mypy installed separately. Statement coverage concerns measured Python lines. It excludes the browser, operating system and model providers.

The regression test compares all four reference results including every step. The stress script exercises equal-confidence proposals, a true two-state cycle and widely spaced proposals. A cycle stopped after 64 steps must be reported as NONCONVERGED. Elapsed time and memory are observations and can vary.

Use the browser to change a proposal, recalculate, switch methods, download a report and load it with an independent digest. Check that an edited report fails. Inspect both the narrow and wide layouts and print a Letter page. Repeat on a native Windows installation before distribution there.

For optional browser automation install Playwright and its Chromium browser in a separate test environment. Start the workbench, then run `python tools/check_workbench.py http://127.0.0.1:8765/` with the port printed by the server. QISA_CHROMIUM can select an installed Chromium binary. The script writes a fresh local test folder with the desktop and mobile views, downloaded JSON and printed PDF.

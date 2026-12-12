# Reference benchmarks

The importable Python package `bench` holds the baseline implementations, fixed inputs and regression fixtures. Run these commands from the repository root.

| Command | Result |
|---|---|
| `python -m bench.run_bench` | Regenerate four complete results on standard output |
| `python -m bench.make_results_table` | Print a summary of the pinned historical traces |
| `python -m bench.compare_forecasts` | Score eight numeric methods on 120 months from the [frozen series](data/README.md) |

Keep [the historical fixture](results_scenario_v1.json) and [adversarial reference](adversarial_v1.json) unchanged when validating behavior. See the [methodology](../docs/comparisons.md). The separate [adversarial runner](../benchmarks/README.md) retains its original path for scripts and CI.

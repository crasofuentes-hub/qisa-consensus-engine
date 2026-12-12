# Comparison methods

The pinned [numeric benchmark](../bench/results_scenario_v1.json) contains four results. Each method uses the same iteration harness. The QISA operator selects by confidence and group coherence. The single baseline takes the first stable perspective. The weighted baseline uses a confidence-weighted average. The binned baseline counts rounded votes and breaks ties by the smallest value.

The test suite regenerates and compares the full JSON object. The weighted calculation uses math.fsum to avoid an observed rounding difference between Python 3.11 and 3.12. Do not overwrite the pinned JSON when validating a change.

The workbench displays a median and a weighted average alongside QISA. These are separate from the four historical test cases. Their differences describe the supplied data. The benchmark has no independent truth labels or measure of predictive accuracy.

## Conflict scenarios

The [adversarial reference](../bench/adversarial_v1.json) fixes eleven outcomes and their step hashes. The cases exercise three distinct categories.

| Expected outcome | Scenarios |
|---|---|
| Selection | Equal confidence, extreme spread, weighted coalition, median with outliers |
| Abstention | Exact decimal tie, split vote, coherence veto, ordinal tie |
| Non-convergence at 64 steps | Two-state cycle, three-state cycle, monotone drift |

An expected abstention or bounded failure counts as a successful test when its reason and trace match. The [metric definitions](theory.md) explain why only the two-state cycle has an oscillation rate of one. Latency, memory and model accuracy are outside this fixture. These tests give no ranking against external products.

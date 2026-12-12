# Comparison methods

The pinned [numeric benchmark](../bench/results_scenario_v1.json) contains four results. Each method uses the same iteration harness. The QISA operator selects by confidence and group coherence. The single baseline takes the first stable perspective. The weighted baseline uses a confidence-weighted average. The binned baseline counts rounded votes and breaks ties by the smallest value.

The test suite regenerates and compares the full JSON object. The weighted calculation uses math.fsum to avoid an observed rounding difference between Python 3.11 and 3.12. Do not overwrite the pinned JSON when validating a change.

The workbench displays a median and a weighted average alongside QISA. These are separate from the four historical test cases. Their differences describe the supplied data. The benchmark has no independent truth labels or measure of predictive accuracy.

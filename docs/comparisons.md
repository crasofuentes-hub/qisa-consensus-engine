# What the benchmarks measure

QISA has three independent checks. A historical example isolates the decision rule. A monthly series tests numeric error and abstention against observed values. Conflict scenarios test stopping and replay. All three run offline after installation.

## Forecast comparison

The [frozen observations](../bench/data/README.md) are monthly mean CO₂ at Mauna Loa in parts per million (ppm). Each method predicts the next month using only earlier observations. The first 25 months initialize the forecasts and their past errors. The 120 evaluation months run from January 2012 through December 2021.

Run `python -m bench.compare_forecasts` from the repository root. The [implementation](../bench/compare_forecasts.py) uses the following inputs.

| Source | Information available at the start of month t | Why include it |
|---|---|---|
| last | The value at t−1 | Checks whether carrying the latest observation forward is sufficient |
| seasonal | The value at t−12 | Preserves annual seasonality |
| adjusted | Value at t−1 plus the change from t−13 to t−12 | Combines the latest level with last year's monthly change |

For each source, confidence is 1 / (1 + MAE) over its preceding 12 completed one-month forecasts, using ppm. This is a weighting convention. It has no probabilistic calibration. The simple mean gives each proposal equal weight. The weighted mean uses the same confidence values as QISA. The QISA rules use a zero coherence floor. Ranked Borda requires ballots and is evaluated separately.

Mean absolute error (MAE) is the sum of absolute errors divided by the number of decisions. An abstention contributes neither a zero error nor a prediction. The rightmost column restricts every method to the same months where all methods returned values.

| Method | Decisions | Abstentions | MAE (ppm) | MAE on 46 common months (ppm) |
|---|---:|---:|---:|---:|
| `last` | 120 | 0 | 1.224583 | 1.226957 |
| `seasonal` | 120 | 0 | 2.456333 | 2.596957 |
| `adjusted` | 120 | 0 | 0.396250 | 0.391304 |
| `mean` | 120 | 0 | 0.915833 | 0.917246 |
| `weighted_mean` | 120 | 0 | 0.648916 | 0.602397 |
| `confidence` | 120 | 0 | 0.396250 | 0.391304 |
| `median` | 120 | 0 | 0.814583 | 0.796087 |
| `weighted_majority` | 46 | 74 | 0.391304 | 0.391304 |

**The confidence rule selected the adjusted forecast in all 120 months.** They achieved the same error. Weighted majority made 46 decisions and abstained 74 times. Its error on those 46 months equals that of the adjusted forecast. Its smaller error on the selected subset gives no evidence of an accuracy gain. Compare coverage alongside error.

This series has a strong seasonal component. Results depend on the sources, scale, retrospective data revision and weighting rule. It is one benchmark with correlated inputs. No other consensus product was run.

## Historical regression

Run `python -m bench.make_results_table` to inspect [the complete reference](../bench/results_scenario_v1.json). Starting at x = 1, the [three fixed inputs](../bench/scenarios/scenario_numeric_target.py) propose 2, 0 and 3 with confidences 0.70, 0.60 and 0.65. All methods reach the configured stability window in three transitions.

| Method | Output | Interpretation |
|---|---:|---|
| qisa | 2 | Common coherence preserves the highest confidence on these inputs |
| single | 3 | The first source in identifier order tests the effect of ignoring the others |
| weighted_avg | 1.717949 | Averaging allows an estimate that no source supplied |
| majority_binned | 0 | Each rounded value has one vote. A deterministic minimum breaks the tie |

The historical binned baseline chooses a plurality with a tie-break. The newer weighted majority requires strictly more than half of total weight. The [regression test](../tests/test_integrity_v1.py) compares the entire historical object including every record. This example contains no independent target label.

## Conflict scenarios

Run `python benchmarks/bench_adversarial.py`. The [adversarial reference](../bench/adversarial_v1.json) fixes eleven outcomes and step hashes.

| Expected outcome | Scenarios |
|---|---|
| Selection | Equal confidence, extreme spread, weighted coalition, median with outliers |
| Abstention | Exact decimal tie, split vote, coherence veto, ordinal tie |
| Non-convergence at 64 steps | Two-state cycle, three-state cycle, monotone drift |

An expected abstention or bounded failure passes when its reason and trace match. The [diagnostics](theory.md) explain why only the two-state cycle has a reversal rate of one. Timing and memory are machine-dependent and excluded from the pinned comparison.

## Sources and implementation choices

- Xin Lan and Ralph Keeling, [Trends in Atmospheric Carbon Dioxide](https://gml.noaa.gov/ccgg/trends/data.html). The [data note](../bench/data/README.md) gives dates, extraction rules and checksums.
- Hyndman and Athanasopoulos, [Forecasting: Principles and Practice, Chapter 5](https://otexts.com/fpp3/toolbox.html), sections 5.2 and 5.8. These cover naïve forecasts and error measurement. The adjusted source and confidence rule above are choices for this experiment.
- NIST, [Measures of Location](https://www.itl.nist.gov/div898/handbook/eda/section3/eda351.htm) and [Weighted Mean](https://www.itl.nist.gov/div898/software/dataplot/refman2/ch2/weigmean.pdf). These provide the definitions of the central tendency baselines.
- Stanford Encyclopedia of Philosophy, [Voting Methods](https://plato.stanford.edu/entries/voting-methods/). QISA applies Borda scores from m−1 down to zero and explicitly abstains on a tie for first. See [the ordinal case](../examples/ordinal.json).

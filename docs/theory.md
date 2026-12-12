# Decision rules and diagnostics

A fixed case has 2–32 named perspectives. Confidence is supplied by the caller in [0, 1]. At least one confidence must be positive. The historical rule applies when the case omits `policy`. A policy selects exactly one method.

| Method | Calculation | Ties and limits |
|---|---|---|
| `confidence` | Maximize the source confidence times the same group coherence for each source | Equal scores use the smallest stable source identifier |
| `weighted_majority` | Sum confidence by identical numeric value. Require strictly more than half the total weight | Otherwise abstain with `no_majority` |
| `median` | Sort values and take the middle value or the mean of the middle pair | Every row counts equally, including zero-confidence rows. The result can be fractional |
| `borda` | Each voter ranks the same 2–32 numeric alternatives. Award m−1 down to 0 points in preference order | Equal voting power. A tie for first yields `ordinal_tie` |

Each Borda ballot must start with the corresponding proposal value and contain each alternative exactly once. The winner can be a compromise that nobody ranked first. Use [the ordinal case](../examples/ordinal.json) to see a complete example.

For numeric methods, disagreement is the mean absolute distance over all unordered pairs. Coherence is 1 / (1 + disagreement). The values 12, 14 and 18 give distances 2, 6 and 4, disagreement 4 and coherence 0.2. Units matter. For Borda, disagreement is the fraction of reversed alternative pairs averaged across unordered voter pairs. Coherence is one minus that fraction.

The group factor preserves the confidence ranking except for floating-point ties. A stable identifier consists of the first 16 hex digits of SHA-256 of the UTF-8 name. Renaming sources can change ties. Weighted majority uses exact rational sums of the decimal representations of the normalized Python floats. Weights 0.1 and 0.2 together tie 0.3. Values are compared after binary64 conversion, without binning.

Any method abstains with `below_threshold` when coherence is strictly below `min_coherence` (default 0). This reason takes precedence. Abstention leaves the state unchanged. A stable state can therefore coexist with an abstention. Check `result.abstained` before using the value.

## Report diagnostics

| Field in result.quality_metrics | Interpretation |
|---|---|
| disagreement | Numeric distance or normalized ordinal disagreement defined above |
| distance_to_target | Absolute difference from the supplied target. Null on abstention or absent target |
| oscillation_rate | Fraction of consecutive three-state windows A, B, A with A different from B, using state digests including the final output. Zero for fewer than three states |
| steps_to_convergence | Number of transitions including stability checks. Null when the bound is exhausted without convergence |

The oscillation metric detects immediate reversals. A three-state cycle can score zero. Inspect convergence separately. Fixed reports cannot oscillate because proposals are frozen. Use `run_fixpoint(measure=True, ...)` for state-dependent trajectories. That function reports the three trajectory fields, with optional distance against final state field `x`. A policy operator records disagreement per step in its decision. The target is diagnostic and never influences the vote.

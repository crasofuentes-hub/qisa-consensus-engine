# QISA Consensus Engine 0.3.0

**Oscar Fuentes Fernández**

## Abstract

QISA combines numeric proposals or ordered alternatives using a deterministic rule. The engine records its initial state, each pre-transition state and decision, and the final output digest. Reports include enough input data to repeat the built-in rules offline. The experiments below test bounded stopping, agreement between runs and detection of changes to recorded data.

## Model

A pure operator takes a state and a step index and returns the next state and a decision. QISA counts consecutive transitions whose output is equal to their input under mapping equality. It stops when this count reaches the configured window or the run exhausts its step budget. A fixed report selects one value or abstains before iteration. A selection sets the state to a constant, while abstention preserves the current state. With a stability window of two, these reports take at most three transitions.

For general operators the step budget bounds the number of completed calls. A callback can still block or raise. Observed stability does not guarantee that a step-dependent operator would remain stationary indefinitely.

Read the [fixed-report proof and counterexamples](../docs/convergence.md) for the precise assumptions.

## Verifiable claims

| Claim | Conditions and evidence |
|---|---|
| Bounded stopping | The included stable operators converge. Two cycles and a drift stop at the bound. The exception policy exposes the final state. See [convergence](../tests/test_convergence.py), [non-convergence](../tests/test_nonconvergence_policy.py) and [scenarios](../tests/test_policy.py). |
| Idempotence | Restarting the tested stationary operator at its fixed point preserves the output digest. Identical records also reproduce the chain. A different path to the same state can change the chain. See [idempotence](../tests/test_idempotence.py) and [stable restart](../tests/test_release.py). |
| Trace consistency | The verifier recomputes state and decision hashes, predecessor links, indices and both endpoint digests. Alterations with stale hashes fail. See [integrity](../tests/test_integrity_v1.py) and [strict decoding](../tests/test_release.py). |
| Offline replay | Changing the winner, target or case invalidates a saved report even when the report digest alone is recomputed. See [version 1](../tests/test_reports_v1.py) and [version 2](../tests/test_policy.py). |
| Reproducibility | The suite regenerates all four historical method results and eleven adversarial outcomes. See [reference equality](../tests/test_integrity_v1.py), [schema](../tests/test_bench_artifact.py) and [adversarial regression](../tests/test_policy.py). |

## Observations and limits

The [adversarial suite](../bench/adversarial_v1.json) contains four selections, four deliberate abstentions and three non-convergent trajectories stopped at 64 transitions. The two-state cycle has an immediate reversal rate of one. Both drift and the three-state cycle score zero on that metric. A zero reversal rate is insufficient to establish convergence.

These synthetic inputs allow exact regression checks. The separate [monthly forecast comparison](../docs/comparisons.md) uses observed values. Confidence matched one individual forecast throughout that period. The comparison found no accuracy gain over that source. The results apply to this single series. An independent trusted digest is needed to distinguish an entire replacement from the original. A bare trace cannot authenticate its author or establish the semantics of a custom transition.

See [reproduction instructions](../docs/reproducibility.md), [aggregation rules](../docs/theory.md) and [the verification boundary](../docs/verification.md). The software is distributed under the MIT license.

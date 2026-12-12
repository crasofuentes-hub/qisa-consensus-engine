# Convergence and its limits

## Fixed reports

**Claim.** For a valid numeric or ordinal case with fixed inputs, QISA reaches its configured stability window in at most three transitions. This statement concerns [run_case](../src/qisa/reports.py) with two required stable steps and a budget of four. It assumes the input has passed validation and each operation completes.

**Proof.** The aggregate is evaluated once before the first transition. A selected value c gives the map F(x) = c. Abstention gives F(x) = x. In either case F(F(x)) = F(x). The state after one transition is therefore fixed. The next two transitions preserve it. If the initial state was already fixed, the first two transitions are sufficient. The four-step budget covers both cases. This proves the bound for the fixed reports and output idempotence for these maps.

Stability here means equality of Python state mappings. An abstention is stable and has a null result value. Check the decision before acting. Restarting a run at its final state can shorten the trace. Identical state and decision records reproduce the same chain. Equality of final states alone does not imply equality of trace hashes.

## Custom operators

**Bound.** For a positive integer budget M, the [engine](../src/qisa/engine.py) visits each index in 0 through M−1 at most once. With terminating callbacks, successful serialization and finite operations, the iteration completes within M calls. A blocking callback still needs its own timeout. The default policy returns the last state on exhaustion and marks it unconverged. The raise policy raises NonConvergentError.

**Counterexamples.** On {0, 1}, the map F(x) = 1−x changes the state on every step. A budget limits the number of changes but cannot produce a fixed point. An index-dependent operator can also return its input twice and then change it on a third call. The default stability test would already have stopped. These examples limit what a finite observation can establish.

See the [report checks](../tests/test_reports_v1.py), [policy cases](../tests/test_policy.py), [termination tests](../tests/test_nonconvergence_policy.py) and [conflict results](../bench/adversarial_v1.json). The arguments above are written proofs for the specified maps and loop bound. They have no machine-checked proof certificate.

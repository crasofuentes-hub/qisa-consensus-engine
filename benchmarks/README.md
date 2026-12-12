# Adversarial runner

Run `python benchmarks/bench_adversarial.py` after installing QISA. This command checks eleven named scenarios and returns a nonzero status on an unexpected result. An expected abstention or an expected stop at the step limit counts as success.

The [checked-in results](RESULTS.md) are a snapshot of the generated Markdown. The runtime directory `benchmarks/_results/` is ignored by Git. Its results.json, results.csv and results.md files describe the same cases. The separate profile.csv includes elapsed time and peak memory and can vary by machine.

See [bench](../bench/README.md) for importable reference methods and fixtures and [comparisons](../docs/comparisons.md) for the scope and interpretation of the results.

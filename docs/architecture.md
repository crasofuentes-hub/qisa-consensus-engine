# Architecture

The Python package owns case validation, aggregation, fixed-point iteration and replay. The browser and local HTTP API share the CLI implementation of these operations. The Node.js connector passes original document text to the installed CLI. No interface accepts executable code in a case.

1. A case supplies the initial value, unit and named proposals. Optional response adapters validate captured answers before evaluation.
2. The engine sorts fixed proposals by name, evaluates the configured [rule](theory.md) and records either a selected value or an abstention.
3. Each transition receives an isolated state snapshot. The engine records state and decision digests and links each step to its predecessor. It stops on consecutive unchanged states or the configured bound.
4. A report binds its schema, normalized case, decision, reference statistics and trace. Version 2 adds diagnostics and includes the case digest in each decision.
5. Verification recalculates the trace. For reports it also runs the entire case again and compares canonical bytes. A separately stored reference supports an independent identity check.

Custom Python operators can use state-dependent perspectives. Their bare traces have no portable executable semantics. Repeating a custom computation requires the trusted implementation and environment. For model-assisted workflows freeze responses before calling the operator.

See the [API](api.md) for the loopback service and the offline connector.

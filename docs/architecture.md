# Architecture

The workbench, CLI and HTTP routes share one implementation in Python. The browser edits inputs and draws the results returned by the engine. JSON downloads preserve the original response bytes to avoid a change in number representation.

1. The case boundary validates numeric ranges, names and units. It sorts proposals by name. The optional Python callback bridge collects finite answers once.
2. The selection layer evaluates the historical score and stable identifier. It calculates a median, a weighted mean and a range for comparison.
3. The engine snapshots the state before every transition, isolates the callback from those snapshots and records a hash of the state and decision. It stops on consecutive unchanged states or a configured bound.
4. The report binds the normalized proposals, title, unit, baseline, result, steps and format version. A replay runs the numeric decision again from the recorded inputs and compares canonical bytes.
5. A single-user HTTP server serves three bundled assets and four routes on IPv4 loopback. The process keeps no case database. Exporting is explicit.

Custom Python operators can be state-dependent. The numeric report interface intentionally freezes proposals. A bare trace from a custom operator has no portable executable semantics. Replaying custom code requires its original implementation and environment.

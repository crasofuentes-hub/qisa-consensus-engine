# Integration guide

## Offline contract

Use the CLI as the reference implementation for offline audits. A case supplies an initial state, perspectives and an optional policy. QISA normalizes the input, computes a decision, iterates to a stable state and emits the case, result, trace and digest. Store the original JSON and keep the digest independently. Inspect abstention before consuming the result. A successful verification establishes consistency within the [documented limits](verification.md).

```sh
qisa run examples/ordinal.json -o report.json
qisa verify report.json
qisa replay report.json -o copy.json
```

Use `--expect` with an independent lowercase SHA-256 digest on verify and replay. Each command accepts `-` as its input path for standard input. Output files must be new. Exit code 2 indicates a rejected operation. Bare traces support verification only. The portable prefix is `python QISA.pyz`.

A case contains a title (1–100 printable characters), unit (1–18), initial and 2–32 proposals. Use unique names (1–48 characters, trimmed and compared case-insensitively). Provide a finite numeric value and confidence from 0 through 1. At least one confidence must be positive. The editor displays percentages. Values, initial and optional target must lie between −1 billion and 1 billion. Unknown fields, duplicate JSON keys, NaN and infinity fail validation.

Cases without a policy produce `qisa.report/1`. For `qisa.report/2`, supply `policy.method` and optionally `min_coherence`, `target`, `domain` or `prompt_sha256`. Borda requires `rankings` by source name. See [rules and metrics](theory.md). A v2 abstention has a null value and a reason. Confidence represents the selected source confidence or the leading weight share. It can be null for methods without weights or a coherence veto.

## Node.js connector

Use [integrations/qisa.mjs](../integrations/qisa.mjs) with an installed QISA wheel. Run the [contract check](../integrations/check.mjs) with `node integrations/check.mjs /path/to/venv/bin/python`. The interpreter must be trusted and able to import QISA in isolated mode. The connector runs a local subprocess without a shell, sends input on stdin and defaults to a 15 second timeout.

```js
import { readFile } from "node:fs/promises";
import { audit } from "./integrations/qisa.mjs";

const input = await readFile("examples/ordinal.json", "utf8");
const report = await audit("run", input, { python: "python" });
const check = await audit("verify", report.raw, { expected: report.data.digest });
if (check.data.valid && !report.data.result.abstained) {
  console.log(report.data.result.value);
}
```

Pass the original text to verify and replay. JSON stringification in another language can change numeric spellings. The example checks a round trip. For an independent audit, load the reference from a trusted record. The connector has no host application or remote service dependency.

## Python perspectives and model outputs

```python
from qisa import make_policy_operator, run_fixpoint
from qisa.profiles import make_perspective

sources = [make_perspective("A", 70, 0.8, domain="scoring"),
           make_perspective("B", 80, 0.6, domain="scoring")]
result = run_fixpoint(run_id="sample", initial_state={"x": 0},
                      operator=make_policy_operator(sources, method="median"), target=78)
assert result.final_state["x"] == 75
assert result.quality_metrics["distance_to_target"] == 3
```

A pure source accepts state and step and returns an Opinion with `x_target`. For a single round use `aggregate`. The policy operator reevaluates pure sources on each step. The existing `make_perspective_operator` remains available. Profiles constrain inputs. Numeric uses the standard bounds, risk uses [0, 1], scoring uses [0, 100] and medical_capacity represents whole administrative slot counts from 0 to a billion. No clinical predictions are provided. Check output constraints separately if the median of two integers is fractional.

```python
from qisa.adapters import evaluate_responses
from qisa.reports import verify_document

report = evaluate_responses(
    title="Delivery risk", unit="fraction", initial=0, domain="risk", method="median",
    prompt="Estimate late delivery risk",
    responses={"A": '{"value":0.2,"confidence":0.8}',
               "B": '{"value":0.4,"confidence":0.6}'},
)
assert verify_document(report)["replayed"]
```

`capture_response` converts one recorded JSON response (up to 4,096 characters, exactly value and confidence) into an Opinion with a separate SHA-256 of the exact UTF-8 prompt. `evaluate_responses` accepts a shared prompt and 2–32 responses. The report stores the digest and numeric proposals. The prompt digest alone cannot prove who generated an answer and may be guessable for short prompts. The workbench preserves captured reports during verification. Manual recalculation produces a new case without model provenance.

The older callback interface `qisa.agents.collect_case` calls each supplied provider once in name order until failure. See [the offline example](../examples/risk_assessment.py). Keep live calls, credentials, timeouts and budgets outside the deterministic loop.

## Local HTTP service

Start with `python -m qisa serve --port 8765`. The origin is `http://127.0.0.1:8765`. This single-user server binds to IPv4 loopback. It has no TLS, tenant isolation, or persistent case store. Keep it local.

| Verb | Route | Input | Response |
|---|---|---|---|
| GET | /openapi.json | None | OpenAPI 3.1 contract |
| GET | /api/v1/health | None | Package version |
| POST | /api/v1/run | [Case](../examples/delivery.json) | Complete report |
| POST | /api/v1/verify | Report or trace | valid, replayed, digest, pinned, steps |
| POST | /api/v1/replay | Complete report | Regenerated report after an exact comparison |

Set both `QISA_BASIC_USER` and `QISA_BASIC_PASSWORD` in the server environment to require HTTP Basic on all routes. Leave both unset for the default local mode. Incomplete credentials prevent startup. Set `QISA_REQUESTS_PER_MINUTE` to 1–100000 (default 120). The rolling 60-second budget counts API calls, POSTs and failed authentication attempts across the process. A full budget returns 429 with Retry-After. Restarting clears the counter.

Send UTF-8 JSON with a single Content-Length and application/json. Limit requests and CLI input to 1 MiB. For verification or replay send one optional X-Qisa-Digest header. Success returns 200. Errors include invalid length (400), missing or invalid credentials (401), disallowed origin or host (403), unknown route (404), oversized data (413), unsupported media (415) and invalid document or mismatch (422).

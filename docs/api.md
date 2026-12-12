# Integration guide

Start with `python -m qisa serve --port 8765`. Use the origin `http://127.0.0.1:8765`. The server binds only to IPv4 loopback. It is intended for a trusted single-user environment. Keep it behind a separately reviewed authenticated service if integrating with a shared host. It provides no tenant isolation, user management or TLS.

| Verb | Route | Input | Response |
|---|---|---|---|
| GET | /api/v1/health | None | Package version |
| POST | /api/v1/run | [Case](../examples/delivery.json) | Complete report |
| POST | /api/v1/verify | Report or trace | valid, replayed, digest, pinned, steps |
| POST | /api/v1/replay | Complete report | Regenerated report after an exact comparison |

Send UTF-8 JSON with Content-Length and application/json. Limit requests and CLI input files to 1 MiB. For verify or replay, pass a trusted lowercase SHA-256 digest in the optional X-Qisa-Digest header. Successful requests return 200. Errors return a JSON error code for invalid length (400), disallowed origin or host (403), unknown route (404), oversized data (413), unsupported media (415) or invalid document or mismatch (422). A missing independent reference leaves pinned false.

A case has title (1–100 visible characters), unit (1–18), initial and proposals. Provide 2–32 proposals with unique names ignoring case and surrounding whitespace (1–48 characters), numeric value and confidence from 0 through 1. At least one confidence must be positive. The Spanish editor displays percentages. Numeric values and initial must be finite in the interval from −1 billion through 1 billion. Undefined fields, duplicate keys, NaN and infinity are rejected.

## External models

Use `qisa.agents.collect_case` from a trusted Python process. Pass a mapping from stable source names to functions that accept a text prompt and return a JSON string up to 4,096 characters, such as `{"value": 14, "confidence": 0.91}`. Each function can wrap a distinct service or local model. Configure timeouts, consent, output constraints, data handling, budgets and secrets in your own client. Each function is called once in name order until a failure. An invalid answer ends the request. Avoid automatically retrying a paid request. Review proposals before using results. Replay uses the recorded numbers without requesting fresh answers.

The offline example in [risk_assessment.py](../examples/risk_assessment.py) runs with recorded responses. Live model calls need separate validation.

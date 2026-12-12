# Security policy

## Reporting a concern

Keep vulnerability details, private cases, prompts, keys and credentials out of public issues, discussions and pull requests.

1. Open [Security advisories](https://github.com/crasofuentes-hub/qisa-consensus-engine/security/advisories). If GitHub offers **Report a vulnerability**, submit a private report there.
2. If the private option is unavailable, open a [contact request](https://github.com/crasofuentes-hub/qisa-consensus-engine/issues/new) addressed to @crasofuentes-hub with the title “Private security contact requested”. Include only a request for a private channel. Wait for a verified maintainer response before sharing details.
3. In the private channel, include the affected version or commit, Python version, operating system, an explanation of impact and a minimal synthetic reproduction. Redact all personal data and credentials.

Reports about the current development branch and published releases are welcome. Include the exact version because the trace verifier changed after 0.2.4. This project has no guaranteed response time or backport schedule.

## Review boundaries

Treat exported reports as readable data. Keep their reference digests separately. Only execute trusted Python operators and keep the HTTP service on loopback. See the [threat model](docs/threat-model.md) and [historical trace migration](docs/verification.md) before relying on verification results.

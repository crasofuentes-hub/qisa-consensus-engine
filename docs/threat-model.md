# Threat model for offline review

QISA handles two documents. A bare trace records a computation. A report also includes the normalized case needed to repeat a built-in rule. Anyone who receives an export can read its inputs and results.

## What an auditor must trust

Use a known interpreter, a reviewed QISA build and a separately protected digest from the original run. Keep the original document bytes. A reviewer of a custom operator also needs its implementation, configuration and dependencies. A caller that controls the input can choose misleading numbers or manufacture a coherent run.

| Event | What the verifier checks | Residual risk |
|---|---|---|
| A field changes while stored hashes remain | Recompute state and decision hashes and check the chain | An author can recalculate hashes |
| A record is reordered, removed or malformed | Validate indices, links, required fields and endpoints | A newly consistent document requires a trusted external reference to distinguish it |
| The final transition changes the state | Check the final state witness against the output digest | The chain alone omits that witness and the run identifier |
| A report's result differs from its inputs | Replay the recorded case and compare the complete canonical document | False proposals can still replay exactly |
| The entire file and internal digest are replaced | Compare against an independently retained digest with `--expect` | Replacing that reference too defeats the comparison |

## Review procedure

1. At creation, save the original report and record its digest separately with the version, date and case identifier. Protect this record from whoever can edit the report.
2. Review with `python -m qisa verify report.json --expect "$EXPECTED_DIGEST"` in a shell where EXPECTED_DIGEST comes from that record. Require exit code zero and `pinned: true`.
3. For a report also require `replayed: true`. Review the rule, abstention and source assumptions. For a bare trace, verification checks internal consistency only.
4. If a document or reference fails verification, preserve both originals and investigate the discrepancy. Never replace the reference with a digest taken from the suspect file.

## Boundaries

The format has no signature, confidentiality or proof of author identity. A prompt digest can disclose a guessable prompt. Remove sensitive inputs before creating shareable examples. The loopback service has optional Basic authentication and process-local rate limits. Keep it on a trusted machine. Use the CLI for offline review and keep model credentials outside exported cases.

The [audit counterexamples](../tests/test_audit_properties.py) demonstrate how a replacement can verify under its own new reference, a late change can escape a finite stability check and a high-confidence proposal can miss its target.

See [serialization and migration](verification.md), [trace tests](../tests/test_integrity_v1.py), [report checks](../tests/test_reports_v1.py) and [private reporting](../SECURITY.md).

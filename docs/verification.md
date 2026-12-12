# Verification and migration

## Bare traces

A step captures its zero-based index, the pre-transition state, the decision and their SHA-256 digests. The first previous hash is 64 zeroes. Each step links its index, state and decision digests to its predecessor. The last step hash is the historical trace_hash. The run identifier remains outside that chain so identical computations with different labels retain identical step hashes.

The verifier recalculates both payload digests, contiguous indices, links, input digest and output digest. The exported state following the final step is only needed when its digest differs from the final pre-transition state. Such traces carry a final_state witness. With a stable final step the last pre-transition state already supplies the output.

Version 0.2.4 could accept changed content when stored digests remained intact. Version 0.3.0 rejects those documents. Stable historical traces retain the previous wire format. If a historical run ended while still changing and omitted its final state, recover the original output from a trusted source or repeat the original computation. The verifier rejects an uncheckable output.

## Replayable reports

The report digest covers the report excluding its own digest field. A report must match a complete replay of the captured case, including proposals that did not win. For a bare trace the independent digest covers the whole JSON document, including run_id, output and any witness. A report digest, a trace_hash and a checksum of a downloaded file serve different purposes.

Use the CLI or the workbench to compare an independently stored digest. Anyone able to replace both a document and its local digest can regenerate a consistent pair. The package does not sign records, authenticate an author, prove a custom operator's transitions, or validate the truth of an input.

## Serialization

Canonical bytes use UTF-8, sorted keys, compact separators, unescaped Unicode and finite Python JSON numbers. Python tuples normalize to arrays. Numeric keys become strings and collisions fail. Keep exported files intact when passing between languages. Reserializing 14.0 as 14 can change the canonical bytes. Report inputs normalize to binary64 numbers. Use JSON-compatible data and deep-copyable values in operator callbacks.

## Report migration

A case without a policy continues to generate qisa.report/1. An explicit policy generates qisa.report/2. The latter binds method, threshold, optional target, rankings and any captured prompt digest. The verifier dispatches from the saved case and checks the complete regenerated document. Editing a case invalidates its previous digest. Keep the original bytes for audit, especially when moving JSON across Python and JavaScript.

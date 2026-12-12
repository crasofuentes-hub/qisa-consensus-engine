# QISA Consensus Engine 0.3.0

**Unreleased source revision.** The [build review guide](docs/supply-chain.md) tracks verification and external publication separately.

The 0.3 line keeps the Python operator and historical four-method benchmark from 0.2.4. It adds separately checked payloads, explicit terminal witnesses for changing final steps, replayable numeric reports, a local browser interface and offline audit commands. Input validation now rejects duplicated keys, invalid hashes, non-object payloads and non-contiguous or non-integer steps.

## Decision tools

- Select confidence, weighted majority, median or Borda. Set a coherence floor to allow abstention.
- Review target distance, disagreement, immediate reversals and steps to convergence.
- Capture numeric responses outside the loop, keep the prompt digest, or use state-dependent Python perspectives.
- Use the standalone Node.js connector or the loopback API with optional Basic authentication, rate limiting and OpenAPI 3.1.

The [eleven adversarial cases](bench/adversarial_v1.json) exercise selections, abstentions and controlled failure to converge. These fixtures support repeatable checks of the implementation.

## Migration

An earlier development snapshot used a higher, unpublished version number. In a new virtual environment install the wheel from this build. If reusing that environment, explicitly install the local wheel with pip's --force-reinstall option. Confirm the selected interpreter and version with python -m qisa --version.

Existing qisa.report/1 exports retain their original schema and digest. Explicit policies produce qisa.report/2. Check result.abstained before consuming a numeric output. See [verification](docs/verification.md) for historical traces whose last output cannot be checked.

## Distribution

A source version identifies the code. Consult [the quality bar](docs/quality_bar.md) for independent checks of the tag, external distribution and CI. No new DOI is asserted by these notes.

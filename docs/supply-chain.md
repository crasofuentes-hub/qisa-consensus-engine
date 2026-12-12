# Build inputs and release review

## Inspect the inputs

QISA has no third-party Python runtime dependencies. The build backend is Hatchling 1.28.0. Development requirements in [pyproject.toml](../pyproject.toml) describe compatible tools. The committed [uv lock](../uv.lock) records resolved versions, sources and hashes. [uv-dev.lock](../uv-dev.lock) is its pip-compatible export, including transitive dependencies and platform markers.

Use a fresh virtual environment. Install with hash checking and wheels only. Where a matching wheel is unavailable the installation should stop. Review platform support before changing the lock.

```sh
python -m pip install --only-binary=:all: --require-hashes -r uv-dev.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pip check
```

To check the export with uv 0.13.13 and a POSIX shell, run the following. To update, review each new source and version, regenerate both files and repeat the [clean checkout checks](reproducibility.md) before release.

```sh
uv lock --check
uv export --locked --extra dev --no-emit-project --no-annotate --no-header | cmp - uv-dev.lock
```

A hash pins selected bytes. A reviewer still needs to evaluate the supplier and contents of each update. The interpreter, bootstrap installer and operating system are outside the Python lock.

## Inventory and checksums

The [CycloneDX 1.6 SBOM](../sbom/qisa.cdx.json) covers the files under `qisa/` in the wheel. It records SHA-256 for each file and an empty runtime dependency graph. It excludes distribution metadata, the standard library, development tools and the container base. The wheel checksum also covers distribution metadata. Run the generator without arguments only after reviewing a package change.

From a clean source copy with the development tools installed, use a POSIX shell with sha256sum.

```sh
python -m hatchling build
python tools/build_portable.py
python tools/build_sbom.py --check --wheel dist/*.whl
cp sbom/qisa.cdx.json dist/
(cd dist && sha256sum *.whl *.tar.gz QISA.pyz qisa.cdx.json > SHA256SUMS)
```

Compare these values with a [local verification receipt](reproducibility.md) for the same commit. The receipt records two builds on the same machine and captures the versions of the main tools. It carries no signature or independent CI attestation.

## Optional detached signatures

The release owner can sign a reviewed manifest with an Ed25519 private key held outside the repository. The following commands use OpenSSL 3. Keep the private key on the signing system. Distribute the public key fingerprint through an independent, authenticated channel.

```sh
cd dist
openssl pkeyutl -sign -rawin -inkey "$SIGNING_KEY" -in SHA256SUMS -out SHA256SUMS.sig
```

A reviewer should authenticate the public key first. Inspect the manifest for the exact files expected in the download directory. Stop if either check fails.

```sh
openssl pkeyutl -verify -rawin -pubin -inkey "$TRUSTED_PUBLIC_KEY" -in SHA256SUMS -sigfile SHA256SUMS.sig && sha256sum --check --strict SHA256SUMS
```

These commands describe a procedure. This checkout makes no claim of an official release signature. A signed distribution does not sign reports produced with that software.

## Container targets

The [Dockerfile](https://github.com/crasofuentes-hub/qisa-consensus-engine/blob/main/Dockerfile) pins a Python base manifest by digest and installs hashed development wheels. The default target runs local checks. The optional runtime target installs only the built wheel, uses a non-root UID and accepts CLI input on stdin.

```sh
docker build --pull --target dev -t qisa:dev .
docker run --rm qisa:dev
docker build --target runtime -t qisa:runtime .
docker run --rm -i --network none qisa:runtime run - < examples/ordinal.json
```

Use a fixed target platform for image comparisons. The initial build requires access to the base and build wheels. Running the installed CLI needs neither. Pinning inputs leaves image creation times, builder configuration, target architecture and image attestations to the builder. Image reproducibility needs a separate comparison on clean Docker hosts.

## Publication controls

- Review GitHub Actions pins, the Docker digest and locked Python packages periodically. No Dependabot update schedule or CodeQL result is asserted for this revision. Enabling hosted automation is a separate owner decision.
- The current [benchmark workflow](https://github.com/crasofuentes-hub/qisa-consensus-engine/blob/main/.github/workflows/benchmarks.yml) watches version tags. The [publishing workflow](https://github.com/crasofuentes-hub/qisa-consensus-engine/blob/main/.github/workflows/publish-pypi.yml) listens for published releases. Review both before creating any external release. Recheck the bytes PyPI actually serves if the publisher builds its own distributions.
- Check the [GitHub software release](https://github.com/crasofuentes-hub/qisa-consensus-engine/releases/tag/v0.2.4) and [PyPI files](https://pypi.org/project/qisa-consensus-engine/0.2.4/#files) separately from the development version. Keep the tag, Git commit, distribution hashes and inventory together.
- The [older Zenodo record](https://zenodo.org/records/18621181) names a v0.2.4 ZIP and lists version 0.1.1. Its [DataCite entry](https://api.datacite.org/dois/10.5281/zenodo.18621181) reports the same version field. The depositor should confirm the archive against the tag before correcting its metadata. Archive 0.3.0 as a separate version after release. Cite a version DOI only once it resolves to the matching files.

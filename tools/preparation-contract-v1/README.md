# Preparation agreement verifier 1.0

Use this tool for a prospective comparison of two preparation outputs against independently committed expected plans. It does not reproduce historical switch or printer totals. The package contains only the verifier, abstract controls and documentation. No device records or historical answers are included.

## Run locally

From this directory with CPython 3.12.10, run the standard-library controls offline.

    python -I -S -B selftest.py

Expect 55 checks. The positive control must pass. The both_wrong control gives both implementations the same incorrect value. Agreement still counts, but that row fails the expected digest check and full agreement is withheld.

For new evidence, follow [the contract](CONTRACT.md). Freeze the complete expected plans independently before seeing either output. Obtain the manifest digest separately from a trusted custodian. Replace the three positional arguments below with your local paths and trusted digest.

    python -I -S -B verify.py MANIFEST TRUSTED_SHA256 DIRECTORY

Exit 0 requires every scheduled row to match the expected plan in both arms. Exit 1 withholds full agreement. Exit 2 indicates an invalid invocation, manifest or trust pin. Inspect exact alongside scheduled and each per-group agree count. Matching submissions alone cannot establish correctness. The verifier cannot determine who supplied the expectations or whether the chosen schema captures the entire preparation result.

[SOURCES.txt](SOURCES.txt) lists SHA-256 hashes relative to the [validation framework](https://github.com/aag1091-alt/edge-model-training/tree/2b96e3e381cba1761f75daf849605083c4e8ba59/validation/v1). These are method references. No framework installation or device access is required.

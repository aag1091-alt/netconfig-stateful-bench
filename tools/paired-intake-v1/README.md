# Paired intake 1.0 for Mini Tasks v2

This offline checker compares two separately witnessed first outputs. It includes no adapter identities, benchmark items or recorded outputs. Use CPython 3.12.10 and the standard library.

## Synthetic self-test

Save the exact [public score.py](https://raw.githubusercontent.com/aag1091-alt/netconfig-slm/6098f4b048f24c3d605e82fef2d0616d11283ced/mini-tasks/v2/score.py) outside the tool directory. Verify its SHA-256 against the SCORE constant in check.py. Run from the tool directory with the path to that file.

    python -I -S -B selftest.py PATH_TO_SCORE_PY

Expect two positive controls and 30 refusals. The test substitutes invented inputs in a temporary directory. The command-line checker has no synthetic mode.

## Independently prepared inputs

Keep each comparison in a separate DIRECTORY. Use strict UTF-8 JSON with unique keys. Commitments are lowercase SHA-256 of exact file bytes. Retain the profile and before hashes independently before either invocation, then each seal hash immediately after the corresponding first output and before scoring.

Place the exact score.py, suite.py and run.py from [Mini Tasks v2](https://github.com/aag1091-alt/netconfig-slm/tree/6098f4b048f24c3d605e82fef2d0616d11283ced/mini-tasks/v2) and [mini-runner-v12.zip](https://huggingface.co/aag1091/NetConfig-Mini-1M/resolve/527d83c1497ff7d3b3a850b72f15998b44358fa2/mini-runner-v12.zip) in DIRECTORY. The checker fixes these digests and the seed-1 request hash in source. Only the verified public scorer and suite are executed. The runner ZIP is never opened.

Use these exact keys in each file.

- **profile.json** contains base (nonempty identifier), revision (40 lowercase hex characters), underlying_adapter (null), config, token_ids, prompt, label_order and arms. The four fields after underlying_adapter are digests. Hash the exact config file and the compact ASCII-escaped JSON of each metadata field with sorted object keys and unchanged array order. The arms object contains left and right. Each has step (nonnegative integer), archive, adapter and decision (three file digests). The two adapter digests must differ.
- **before.json** contains session (16 to 128 ASCII letters, digits, underscores or hyphens), profile (profile.json digest), driver, environment, snapshot, tokenizer and scorer_host. The last five are digests of the committed driver, environment record, base snapshot manifest, tokenizer backend and exact check.py bytes.
- **left.jsonl** and **right.jsonl** each contain 512 LF-terminated objects in seed-1 request order. Each has only id and answer. Preserve complete draft objects and explicit nulls. Do not retry, filter, repair or sort.
- **left.seal.json** and **right.seal.json** each contain before (before.json digest), arm (left or right), run (distinct 1 to 128 character identifier using ASCII letters, digits, dots, underscores or hyphens), first (true), generator_exit (integer zero), output (stream digest), witness (digest of a separate signed execution record) and observed.
- **observed** contains the common profile fields except arms, the four selected arm fields, requests (seed-1 export digest), runner (ZIP digest), driver, environment, snapshot and tokenizer. The operator must observe actual values independently. Copying expected values cannot establish what ran.

## Check an existing comparison

    python -I -S -B check.py DIRECTORY PROFILE_SHA256 BEFORE_SHA256 LEFT_SEAL_SHA256 RIGHT_SEAL_SHA256

Require exit 0 and complete JSON. Exit 2 withholds the comparison. Reject any other failure. Each scorer invocation must exit zero with empty stderr, the expected request header and an empty errors object. The checker compares exact drafts and complete pairs against the same suite and reports cross-tabs. Nulls remain failures.

The operator must separately verify signatures, source custody, inference method, loaded artifacts, first-attempt status and the absence of hidden retries. Matching declarations cannot authenticate a witness. This tool supplies no historical certification or independent model result.

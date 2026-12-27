# Mini v12 12-5M fresh run receipt v1 | 2026-12-27

CPython 3.12, standard library only. Copy check.py and selftest.py into a clean folder and run the commands from there. Exercise the checker with disposable artificial files using

    python -I -S -B selftest.py

Verify a witnessed fresh run offline using

    python -I -S -B check.py DIRECTORY BEFORE_SHA256 SEAL_SHA256 CAPTURE_SHA256

Only exit 0 with status receipt-consistent qualifies for structural consistency. Never accept the synthetic-only status as a real receipt, even with exit 0. The latter bypasses public byte pins exclusively for rehearsal. Require independent retained copies of the three hashes in chronological order. Do not create trust pins from an untrusted evidence directory at review time. All hashes are lowercase SHA-256 over exact file bytes, including line endings. Use unique UTF-8 JSON keys. No ZIP is opened and no submitted code is run.

1. Before inference an independent operator checks the public pins and retains the digest of before.json. Its exact keys are run (fresh 16 to 128 ASCII letters, digits, underscores or hyphens), model.zip, runner.zip, requests.jsonl and score.py. Each filename maps to that file's hash in DIRECTORY. Stage unchanged model and runner archives under these short names. Use the exact upstream exported seed-1 file and raw scorer bytes.
2. Seal the first predictions.jsonl before scoring. An independent custodian retains the digest of seal.json with exactly before (before.json digest) and predictions (predictions.jsonl digest). No selection or retries. Preserve nulls.
3. Witness the pinned scorer invoked with score predictions.jsonl and default seed 1 in the verified original v2 checkout. Capture raw stdout.bin and stderr.bin separately without shell transcoding and record the actual exit code. Retain the digest of capture.json with exactly seal (seal.json digest), stdout and stderr (stream digests), and exit (integer). Stage the three JSON documents and all named files together. Require exit zero, empty stderr, exactly empty errors object, correct request header, 512 matched unique IDs, 256 pairs, typed totals and the implemented bounds on family and safety counts. The checker does not recompute which individual answers, pairs or families are correct. Empty stderr is an extra local custody requirement.

[Pinned method](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/v2) and [archive manifest](https://github.com/aag1091-alt/netconfig-slm/blob/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/skills-v12/release.json)

Release https://huggingface.co/aag1091/NetConfig-Mini-1M/tree/527d83c1497ff7d3b3a850b72f15998b44358fa2
model.zip corresponds to mini-5M-v12.zip and runner.zip to mini-runner-v12.zip. check.py contains the four fixed pins. Preserve raw LF source and export bytes.

This checks consistency only. The operator must verify clean checkout and dependencies including suite.py, actual extracted software and model selection, process isolation, first output, absence of retries, real exit and capture, timing and independent custody. Someone controlling all files and pins could fabricate a consistent receipt. A separate witnessed recount is needed for semantic correctness. No inference, historical recertification or claim of replication.

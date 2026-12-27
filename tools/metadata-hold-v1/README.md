# Candidate metadata hold check 1.0

Use this offline tool to flag a loader smoke run, a test-only export, a reference substituted for a candidate, or a mismatch with a separately retained training profile. A training submission does not prove that its final adapter exists. A successful loader test establishes no final export identity.

## Reproduce the synthetic controls

Use CPython 3.12 and its standard library. Keep the three companion files together and run from this directory.

    python -I -S -B controls.py

Expect one complete declaration held for review, 13 mutations flagged and 18 missing fields flagged. The fixture uses invented names and digests. It describes no actual build.

## Check declarations offline

    python -I -S -B gate.py PROFILE_JSON PROFILE_SHA256 CANDIDATE_JSON

Use independently retained UTF-8 JSON and the lowercase SHA-256 of the exact profile bytes. See example.json for the profile shape. The fit and smoke identifiers must be distinct. The artifact field is a literal name. The checker does not open that artifact.

The candidate must declare run (the fit identifier), artifact, step, tokens, reference, format, renderer, ordered families and test_only (literal false). Also supply lowercase SHA-256 strings for adapter, final_receipt, base, tokenizer, decoder, candidate_reload, reference_reload, candidate_format_evidence and reference_format_evidence. The candidate adapter must differ from both the blocked test adapter and the reference.

Every candidate exits 2 with HOLD. An empty fields list means the declarations passed these format and comparison checks only. Missing or malformed inputs also remain held. Treat other exits as errors. Independently verify every digest against its source, including the actual final export, both reloads, decoder settings and each family's unchanged input and output contract. Even matching format names cannot prove compatibility. No inference, admission, performance assessment or job dispatch occurs.

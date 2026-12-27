# Mix 20 structured response judge 1.0

This standalone tool checks only `troubleshoot` and `drift`. It compares supplied JSON responses with separately committed expected objects. It does not load a model, validate a producer or establish that a task was learned.

## Reproduce the fictional controls

Keep judge.py and selftest.py together. From this directory use CPython 3.12 and the standard library.

    python -I -S -B selftest.py

The test supplies literal fictional JSON responses for both components. It never imports a producer or an external renderer. For each response format expect two clean matches, then 18 adverse controls. Two incomplete submissions retain missing counts, five malformed answers count as invalid, four well-formed differences count as wrong and seven ID, binding or seal violations reject the submission. The examples test comparison mechanics only.

## Compare existing records

    python -I -S -B judge.py roster.json gold.json returns.json ARM BUILD SEAL

Use separate invocations. ARM is `ink` or `mini`. BUILD is an independently verified build identifier. SEAL is the independently retained SHA-256 of the first returns array serialized by judge.pack and encoded as UTF-8. This compact representation preserves object insertion order and does not escape non-ASCII text. It is not a hash of arbitrary file formatting.

Use UTF-8 JSON with unique keys. Independently freeze the roster, expectations, judge and build identities before obtaining responses. Keep the expectations inaccessible to producers. The checker cannot prove custody, first-attempt status or the actual build used.

- The roster is a nonempty array of objects with unique string id, task, instruction and input. Use a nonempty fixed instruction per task and an object for input. Keep IDs outside the prompt.
- Gold maps every ID to a nonempty expected object. Comparison ignores object key order and preserves array order, including patch order. Agree on the complete output schema separately.
- Returns is an array of records with exactly id, arm, build, request, prompt and raw. Request is the lowercase SHA-256 of judge.pack(row) encoded as UTF-8. Prompt is the corresponding hash of judge.render(row, arm). Raw is the original answer text. The ink format expects one JSON object. The mini format requires exactly review_required set to true and draft containing the object.

Exit 0 indicates completeness only. Inspect the wrong count separately. Exit 2 with a report indicates missing or invalid answers. Treat exceptions, absent output or any other failure as rejected evidence.

## Instruction parity remains unresolved

The ink renderer includes task, instruction and input. The mini renderer omits the instruction. Never put instance-specific facts only in that field. If the comparison requires identical visible instructions, withhold it. These controls establish neither instruction equivalence nor token boundaries, decoding behavior, end-to-end task support or comparable model performance.

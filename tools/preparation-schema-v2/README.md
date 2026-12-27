# Preparation schema 2.0

Use this standalone checker for one typed input and one complete return. It reads local JSON without loading a producer. The [prep/2 agreement verifier](https://github.com/aag1091-alt/netconfig-stateful-bench/tree/6f511b895033b26e21712c066a75f2998bc4994b/tools/preparation-contract-v2) checks a separate evidence package. Neither tool authenticates a witness.

## Synthetic checks

Run from this directory with CPython 3.12.10 and the standard library.

    python -I -S -B selftest.py

The output reports matches, mismatches and withheld inputs in that order. Each row below is a separate test population. Never pool the counts. The controls test the checker using invented records and have zero credit.

| Population | Controls | Match | Mismatch | Withheld |
| --- | ---: | ---: | ---: | ---: |
| diagnostic | 96 | 69 | 10 | 17 |
| primary-candidate (structural only) | 42 | 27 | 5 | 10 |

## Check a single return

Read [inputs](INPUT.md), [decision order](POLICY.md) and [return shapes](RETURN.md). Place lane.json, facts.json, row.json and return.json in DIRECTORY. Supply separately retained SHA-256 values over the exact lane and row file bytes.

    python -I -S -B validate.py DIRECTORY LANE_SHA256 ROW_SHA256

Exit 0 indicates a local match, 1 a mismatch and 2 withheld evidence. Treat all other failures as unavailable. No outcome earns credit. The checker cannot determine whether the facts were complete, the return came from a particular call or the evidence was recorded at the required time.

## Relationship to prep/2

Only a structurally eligible row can proceed to a separate comparison. Keep diagnostic inputs separate. Preserve the typed row exactly and compare each return to its independently retained call record. The single-row checker does not bind return.json to a witness or check the full roster.

Use the versioned prep/2 directory for the separate command below. Its DIRECTORY contains the complete agreement package described in that verifier's README.

    python -I -S -B verify.py DIRECTORY MANIFEST_SHA256 PROVENANCE_SHA256 WITNESS_SHA256 REGISTRATION_SHA256

The final argument is mandatory and must come from an independent source established before comparison. Neither a lane digest nor a row digest replaces it. A successful structural check cannot establish independence, custody, execution or completeness.

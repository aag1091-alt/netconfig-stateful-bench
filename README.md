# netconfig-stateful-bench

[NetConfig research](https://www.avinashgosavi.com/netconfig/) by [Avinash Gosavi](https://www.avinashgosavi.com/about/) ([aag1091](https://huggingface.co/aag1091)) · [Read the recovery analysis](https://www.avinashgosavi.com/post/netconfig-recovery-verification/) · [Share your agent results](https://github.com/aag1091-alt/netconfig-openenv/issues/1)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24982529.svg)](https://doi.org/10.5281/zenodo.24982529)

A model-neutral benchmark for **stateful network-configuration
reasoning**: given a network's current state and an intent,
produce the right typed change — and nothing else.

**Cite:** Gosavi, Avinash Ashok (2026). *netconfig-stateful-bench: a
model-neutral benchmark for stateful network-configuration reasoning
(v0.1.1)*. Zenodo. https://doi.org/10.5281/zenodo.24982529
(archived release v0.1.1; content identical to v0.1)

## Version 0.2.0 · 648 public cases

[Run with NetConfEval](NETCONFEVAL.md) · [Hugging Face dataset](https://huggingface.co/datasets/aag1091/netconfig-stateful-bench/tree/7c66bdcf1a651c727e11ecaaacd81324656d4f03)

Use the JSONL files in cases/ for standard-library scoring or the
matching Parquet files in data/ for the NetConfEval adapter. Both
represent the same 648 cases. Each track starts with its original records. Across the suite we kept
366 cases and added 282.
The platform examples use Cisco IOS XE 26.2.1 native YANG (cat9k).
Revision questions include hypothetical local rules.

| Task | Cases | What it grades |
|---|---|---|
| `yang_schema` | 300 | Schema knowledge: path meaning, instance validity, state reconstruction, typed edits, revised-schema judgements |
| `conflict_order` | 148 | First-match policy-conflict detection with exact pair/winner/overlap detail |
| `requirements_reconciliation` | 96 | Smallest edit set satisfying supplied requirements; no-op and clarify outcomes; semantic grading (apply → satisfy → preserve → minimal) |
| `composition` | 104 | Multi-edit changes graded by semantic state application: intended end state achieved ∧ nothing else touched |

The run_bench.py CLI reports **six distinct metrics separately** —
intended change, preservation, clarification, formatting,
rendering, device readback. Rendering and device readback are
**unsupported in v0.2.0** and are reported as unsupported, never
as zero. See `SPEC.md` for the full specification and metric
matrix.

## Run the 648 cases with NetConfEval

Follow the [installation and evaluation guide](NETCONFEVAL.md) for
the pinned NetConfEval checkout, an offline integration check,
a local Ollama run and instructions for scoring other models.
Native Step 1 reachability experiments have separate metrics.

## Quick start (offline, stdlib only)

```bash
git clone https://github.com/aag1091-alt/netconfig-stateful-bench
cd netconfig-stateful-bench

# reproduce the original 366-case baselines for the two published
# checkpoints (v71 default, v98 candidate):
python3 run_bench.py verify-baselines

# score your own generations (JSONL: {"id", "generated"}):
python3 run_bench.py score --task composition \
    --generations my_gens.jsonl --out my_scores.json

# scorer regression tests:
python3 -m unittest discover -s tests
```

No network, no API keys, no dependencies beyond Python 3.10+.

## Historical v0.1 baselines (366 cases only)

| Task | v71 (default) | v98 (candidate) |
|---|---|---|
| yang_schema | 199/206 (96.6%) | 199/206 (96.6%) |
| conflict_order (verdict / full-exact) | 59.6% / 19.2% | 84.6% / 57.7% |
| requirements (full correctness) | 15.4% | 38.5% |
| composition (semantic pass) | 18/56 (32.1%) | 56/56 (100%) |

Details and reproduction protocol: `baselines/REPRODUCTION.md`.

## Integrity

- **Original 366 cases only.** `AUDIT.md` — every case is
  original project-authored material; zero exact/normalized
  prompt collisions with both published checkpoints' training
  snapshots and with every sealed holdout.
- The additional 282 cases passed automated checks. They have no
  independent human review, fresh vendor validation or holdout audit.
- **Sealed holdouts:** endpoint evaluation sets (52+52 skill,
  120 composition, 8 bench) are *not* in this repository —
  existence and counts only, under the holdout policy in
  `MAINTENANCE.md`. Public cases are development data; do not
  tune on them and report the result as evaluation.
- **No third-party benchmark data** is redistributed.
  The optional integration uses a separate upstream checkout.
- Case and score manifests are sha256-pinned and frozen per
  release tag.

## Layout

```
SPEC.md            task + metric specification
AUDIT.md           provenance / licensing / leakage audit
MAINTENANCE.md     issue queue, manifests, holdout policy
cases/             public cases + MANIFEST.json (sha256-pinned)
scorer/            offline graders (ported from the project)
run_bench.py       CLI: score / verify-baselines
baselines/         recorded generations, expected scores, REPRODUCTION.md
tests/             scorer regression tests (unittest)
data/              Hugging Face v0.2.0 Parquet files
evaluate.py        prompt export and scoring with optional NetConfEval wrapper
NETCONFEVAL.md     installation, offline check and model workflow
tools/             legacy v0.1 builders and leakage check
zenodo/            DOI deposit package (metadata + instructions)
```

## License

Apache-2.0. Part of the NetConfig SLM project
(github.com/aag1091-alt/netconfig-slm; log at
https://slm.aag1091.com). The public dataset mirror is on
Hugging Face as `aag1091/netconfig-stateful-bench`.

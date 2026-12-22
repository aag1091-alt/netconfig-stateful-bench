# Provenance, licensing, and leakage audit — v0.1

This historical audit covers the original 366 records pinned in
[the v0.1 manifest](cases/MANIFEST.v0.1.json). For v0.2.0, the
282 additional public cases were imported from Hugging Face.
They have automated parity and scoring checks only. No new
private holdout, leakage audit or independent review is claimed.

Written **before** publication (2026-12-07) and included in the
repository. Scope: every public case file, the baseline
generations, and the scorer code.

## 1. Provenance — where every public case came from

All cases are **original, project-authored** material from the
NetConfig SLM project (github.com/aag1091-alt/netconfig-slm),
exported one-way by `tools/build_cases.py`. No case is copied
from any third-party benchmark.

| Public file | Records | Source (in netconfig-slm) | How it was made |
|---|---|---|---|
| `cases/yang_schema/bench.jsonl` | 206 | `yang-learn/tinker-bench/bench214/benchmark.jsonl` | The project's frozen bench v1: template-generated items whose facts were extracted with **pyang** and whose instance verdicts were produced by **yangson** against a scoped RFC 7895 library for IOS XE 26.2.1, plus hand-authored items. Bench v1's 3 train-colliding items were already excluded upstream (bench214 construction, source commit `8c2be833`). |
| `cases/conflict_order/dev.jsonl` | 52 | `yang-learn/skill-tranche/conflict_order/batch1/dev.jsonl` + `dev_meta.jsonl` | Synthetic numbered policy statements from the project's generator (`gen_conflict_order.py`); labels computed by the project's **independent checker** (`checker.py`), and the batch was re-verified by a third method (label audit 284/284 across the batch, zero corrections). Dev split pinned by sha256 `2e1e4f08…` in the source. Batch commit `f5678ea3`. |
| `cases/requirements_reconciliation/dev.jsonl` | 52 | `yang-learn/skill-tranche/requirements_reconciliation/batch1/dev.jsonl` + `dev_meta.jsonl` | Synthetic states + REQUIRE-line requirements (`gen_reconcile.py`); targets derived and verified by the project's **independent checker 2** (`verify_batch.py`), which shares no logic with the generator beyond JSON parsing. Dev split pinned by sha256 `c0fedcd1…`. Batch commit `4bacb717`. |
| `cases/composition/dev.jsonl` | 56 | `yang-learn/skill-tranche/composition_dev/dev.jsonl` + `instances/compdev/*.json` (inlined) | Multi-edit composition cases (`build_composition_dev.py`) over reserved dev targets/VLAN ranges disjoint from all train and holdout reservations; independently verified: 56/56 apply + preservation, 112/112 yangson valid (source `VERIFICATION_REPORT.json`). Pinned sha256 `edd3bda8…`. Commit `0cd72aa5`. |

Baseline generations (`baselines/generations/{v71,v98}/`) are
the recorded raw outputs of the two published checkpoints on
exactly these cases (plus, in the yang_schema files, the 8
sealed-slice items' generations, which this package's scorer
ignores — see REPRODUCTION.md), sampled 2026-12-05/06 on the
Tinker free tier, greedy, seed 1234, max_tokens 768.

Scorer code is ported from the project's own scorers
(`yang-learn/score_bench.py`,
`skill-tranche/baselines/score_confdev.py` / `score_reqdev.py`,
`composition_dev/baselines/score_compdev_semantic.py`,
`yang-learn/verify_v98.py`, and checker-2 functions from
`requirements_reconciliation/verify_batch.py`), with paths and
case loading adapted to this package's layout. Grading logic is
unchanged; the port is verified by exact reproduction of every
recorded baseline score (see §4).

## 2. Licensing basis

- Cases, scorers, documentation: original work of the
  NetConfig SLM project, released under **Apache-2.0** (see
  LICENSE) — the same license the project's models are
  published under.
- The cases *reference* the Cisco IOS XE YANG schema (module
  names, paths, type expressions) and contain synthetic
  configuration instances authored by the project's
  generators. The YANG models themselves are Cisco's and are
  **not** reproduced in this repository beyond the path/type
  references that constitute the task material.
- **No third-party benchmark material is redistributed.**
  NetConfEval (CoNEXT 2024) is named for attribution only: the
  project evaluated against it separately, no NetConfEval case,
  prompt, or datum appears in this repository, and none of
  these public cases derive from it (overlap evidence in §3
  covers the training snapshots; the source project's
  NetConfEval overlap reports are in the source repo,
  `yang-learn/tinker-bench/NETCONFEVAL_OVERLAP.md`).

## 3. Leakage checks (run 2026-12-07, `tools/leakage_check.py`)

Method: exact and normalized (lowercase, whitespace-collapsed)
prompt collision counts. Full machine-readable report:
`audit/leakage_report.json`.

Public prompts: yang_schema 206, conflict_order 52,
requirements_reconciliation 52, composition 56 (366 total).

| Reference set | Prompts | Collisions with ANY public case (exact / normalized) |
|---|---|---|
| v71 training snapshot (105,406 records, 105,373 unique prompts) | 105,373 | **0 / 0** |
| v98 training snapshot (118,325 records, 118,294 unique prompts) | 118,294 | **0 / 0** |
| Sealed skill holdout — conflict_order (52) | 52 | **0 / 0** |
| Sealed skill holdout — requirements (52) | 52 | **0 / 0** |
| Sealed composition holdout v98 (120) | 120 | **0 / 0** |
| Sealed bench held-out slice (8) | 8 | **0 / 0** |
| Public-vs-public across tasks (6 pairs) | — | **0 / 0** |

Sealed sets were compared **by prompt hash/count evidence
only** — their content was read only inside the source repo by
the check script and is not present in this repository in any
form. At case-build time the source project additionally ran
8-gram / Jaccard near-duplicate screening of these dev sets
against the training snapshots and NetConfEval (reports in the
source repo); the disclosed residual signals there are shared
template boilerplate (instruction headers) and short shared
label strings, not case content.

Known related fact, disclosed rather than hidden: the v98
*training snapshot* was built from corpus files that included
composition **train** records (a different split, disjoint by
reservation from both this dev set and the sealed holdout).
The v71 snapshot predates the composition and skill tranches
entirely.

## 4. Scorer-fidelity check

This package's scorer, run on the recorded baseline
generations, reproduces the source project's recorded scores
**exactly** (every cross-check in `tools/build_baselines.py`
passes): yang_schema public-subset overall 199/206 for both
checkpoints (the source's recorded `benchmark_only`
aggregate), conflict_order and requirements_reconciliation
summaries identical to the recorded files, composition
aggregates identical. Gold generations score perfectly on all
four tasks (206/206, 52/52 full-exact, 52/52 full, 56/56
semantic) — see `tests/`.

## 5. What is deliberately NOT here

- The sealed holdouts (52+52 skill, 120 composition, 8 bench):
  existence and counts only (`cases/MANIFEST.json`).
- The skill-tranche **train** splits (180+180): training
  material, not benchmark cases; publishing them as "cases"
  would invite exactly the tuning this benchmark forbids.
- NetConfEval data of any kind.
- Any model weights, API keys, or sampling infrastructure:
  this package scores generations; it does not produce them.

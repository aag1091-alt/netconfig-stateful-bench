# Maintenance process

## Issue queue convention

GitHub Issues on this repository is the single queue. Labels:

- `case-defect` — a public case is wrong, ambiguous, or its
  gold does not follow from the prompt. Highest priority: a
  defective case invalidates scores, not just cosmetics.
- `scorer-bug` — the scorer misgrades a generation (attach the
  generation and the expected grade).
- `false-pass` / `false-fail` — audit findings from the
  periodic maintenance check (see below).
- `proposal` — new tasks, families, or metric definitions.
  Proposals never mutate a frozen version; they target the
  next version.
- `holdout-policy` — anything touching the sealed sets.

A case-defect fix ships as a **new benchmark version** (cases
are immutable within a version), with the defect and its
score impact disclosed in the changelog. Scores published
against a superseded version remain attributed to that
version.

## Versioned immutable manifests

- `cases/MANIFEST.json` pins every case file's record count
  and sha256, plus the sealed inventory (counts only).
- `baselines/expected_scores.json` pins the baseline score
  summaries that `run_bench.py verify-baselines` must
  reproduce exactly.
- A release tag (e.g. `v0.1`) freezes both. Any change to a
  case file, a scorer grading rule, or an expected score
  requires a new version + tag + changelog entry. There are no
  silent edits to a tagged version — git history is the audit
  trail.

## Holdout policy

- Sealed endpoint holdouts (skill 52+52, composition 120,
  bench slice 8) are **never** published, in whole, part, or
  paraphrase. This repository records only their existence,
  counts, and this policy.
- Sealed holdouts are read only for endpoint evaluation of a
  checkpoint that has already met the project's adoption
  criteria on public/dev evidence — never for tuning, arm
  design, or case design.
- Public cases are development data: tuning on them is
  permitted for development, but scores on them must then be
  reported as development scores, not evaluation.
- New case batches must reserve their holdout split **before**
  generation and keep whole rule/template/state families
  disjoint across splits (the source project's reservation
  discipline).

## Scorer regression tests

`tests/` (stdlib unittest, offline) covers: gold generations
score perfectly on every task; equivalent edits (serialization
and order invariance); missing list keys; no-op handling;
clarification reason/detail grading; preservation failures
(composition extra change; requirements undeclared subtree
change). The suite must pass, and `verify-baselines` must
reproduce every expected score, before any release is tagged.
Scorer changes that alter any baseline grade are
benchmark-version changes, not patches.

## Changelog discipline

`CHANGELOG.md` gets an entry for every release: version, date,
what changed (cases / scorer / docs), score impact on the
recorded baselines (recomputed, never asserted), and any
case defects found and fixed. Entries are written at release
time from the git log, not from memory.

## Periodic maintenance check

A scheduled monthly check (goal-owned cron
`netconfig-bench-maintenance` in the maintainer's Muse
workspace, owner goal:small-ai-model-for-networking) covers:

1. audit a sample of public cases for false passes / false
   fails (gold generations and adversarial generations through
   the scorer);
2. reproduce the baseline scores from a clean checkout
   (`verify-baselines` + tests);
3. check for scorer regressions against
   `baselines/expected_scores.json`;
4. report findings to the maintainer.

The check **reports only** — no automatic republication,
re-tagging, or case changes without maintainer review.

# Changelog

## v0.2.0

- Matched the public Hugging Face release at 7c66bdcf. Added 94 YANG,
  96 ordered conflict, 44 reconciliation and 48 composition cases.
- Preserved the original case bytes as prefixes, with their original
  manifest in cases/MANIFEST.v0.1.json. Baseline verification remains
  scoped to those records. No v0.2 model scores are claimed.
- Added the NetConfEval adapter, reachability CSV and offline checks.
  Scoring requires exactly one text generation per selected case ID.
- This public expansion has no new sealed counterpart. Its automated
  checks do not extend the original training or holdout leakage audit.

## v0.1 — 2026-12-07

Initial public release, split out of the NetConfig SLM project
as a standalone benchmark workstream.

- **Cases (366 public):** yang_schema 206 (bench v1 public
  subset), conflict_order dev 52, requirements_reconciliation
  dev 52, composition dev 56 — sha256-pinned in
  `cases/MANIFEST.json`. Sealed holdouts (52+52 / 120 / 8)
  recorded by count only, never published.
- **Scorer:** offline, stdlib-only port of the project's own
  graders (`run_bench.py` + `scorer/`), reporting six distinct
  metric families separately; rendering and device readback
  labeled unsupported.
- **Baselines:** recorded generations for the two published
  checkpoints (v71 default, v98 candidate) with expected
  scores; the ported scorer reproduces the source project's
  recorded scores exactly on every cross-check, and the
  release was verified from a clean clone
  (`verify-baselines` + test suite) before tagging.
- **Audit:** provenance, licensing basis, and leakage evidence
  in `AUDIT.md` (zero exact/normalized prompt collisions vs
  both training snapshots and all sealed sets).
- **Tests:** 10 scorer regression tests (gold perfection,
  equivalent edits, missing keys, no-op, clarification,
  preservation).
- **Maintenance:** issue-queue convention, immutable
  manifests, holdout policy, changelog discipline in
  `MAINTENANCE.md`; monthly scheduled maintenance check.

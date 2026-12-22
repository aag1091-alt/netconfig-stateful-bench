# Task specification — netconfig-stateful-bench v0.2.0

This benchmark is **model-neutral**: a task is a set of cases
(prompt + gold), a deterministic offline scorer, and a set of
distinct metrics. Nothing in the specification references a
particular model, vendor API, or serving stack. Any system that
can consume the case prompts and produce text outputs can be
scored.

## Scope pin (v0.2.0)

| Dimension | Pin |
|---|---|
| Platform schema | Cisco IOS XE **26.2.1** native YANG, Catalyst 9300 / **cat9k** module set (yang_schema and composition tasks) |
| Policy dialect | Project-pinned numbered-statement dialect (conflict_order) |
| State dialect | Project-pinned nested-state + REQUIRE-line dialect (requirements_reconciliation) |
| Version | v0.2.0 — 648 records pinned in cases/MANIFEST.json. Historical scores cover the 366-case v0.1 prefix. |

Stages not in scope for v0.2.0 are labeled **unsupported** rather
than omitted: CLI *rendering* of edits and *device readback*
appear in the metric matrix below as unsupported for every
task. A score report from this package never claims them.

## Tasks

### 1. yang_schema (300 cases, `cases/yang_schema/bench.jsonl`)

Five families include 40 new rollback tasks and 54 decisions under explicitly hypothetical local revisions. The model answers
the record's `prompt`; grading is mechanical:

| Family | n | Grade |
|---|---|---|
| path_meaning | 32 | the schema's verbatim type expression (or `when` xpath) appears in the output |
| instance_validity | 67 | leading Valid/Invalid verdict matches the yangson-validated intended verdict; secondary: invalid items should name the expected node's leaf |
| state_reconstruction | 80 | first complete JSON object deep-equals the gold after-state |
| typed_edit | 41 | extracted JSON `edits` deep-equals the gold edit set; selector-negatives grade on `error` equality |
| revised_schema | 80 | leading Yes/No matches the gold verdict AND the exact rule citation appears verbatim |

Case records carry `prompt`, `completion` (the gold answer) and
`fact` (the grading facts, extracted with pyang; instance
verdicts produced by yangson against the scoped library — see
AUDIT.md).

### 2. conflict_order (148 dev cases, `cases/conflict_order/dev.jsonl`)

Numbered policy statements are evaluated top-to-bottom; the
first matching statement wins. Order pairs by earlier index, then later index. The model must report every
conflicting pair as one JSON object:
`{"conflict": bool, "contradictions": [{"earlier", "later",
"winner", "overlap"}]}` — output the JSON object only.

Grades: envelope compliance (exact shape), verdict accuracy
(the `conflict` bool vs gold), full exact (deep equality with
the gold label). Failure classes: unparseable /
envelope_broken / verdict_wrong / detail_wrong / clean.

### 3. requirements_reconciliation (96 dev cases, `cases/requirements_reconciliation/dev.jsonl`)

Given a current state S and supplied requirements R, produce
the smallest edit set making S satisfy R exactly, leave
unmentioned configuration untouched, answer `no-op` when S
already satisfies R, and answer `clarify` (with a reason and a
detail leaf) when R is under-specified or self-contradictory.

Grades, in two levels: outcome-class accuracy (delta / no-op /
clarify), and **full correctness graded semantically** with an
independent checker — edits apply cleanly, the resulting state
satisfies every requirement, the applied leaf diff touches
exactly the declared paths (preservation), and dropping any
single edit breaks satisfaction (minimality). Edit-set identity
with gold is recorded only as a secondary statistic: an
equivalent edit set in a different order scores full
correctness.

### 4. composition (104 dev cases, `cases/composition/dev.jsonl`)

Multi-edit configuration changes on the pinned IOS XE schema
(access-port configuration: create VLAN entries, set data/voice
VLANs). The model returns typed edits only. Grading is semantic
state application with a deterministic applier:

- **intended change** — the applied state canonically equals
  the gold after-state;
- **preservation** — the before→applied leaf diff removes
  nothing and touches only the gold intended paths.

Failure categories (reported, never folded into the score):
unparseable / unsupported_op / invalid_edit.

## Interpreting v0.2.0

Reconciliation includes 32 cases per outcome. The 44 added cases
are no-op or clarify. Clarification grading checks reason and detail
but does not reject extra edits. Composition adds 24 edit and
24 satisfied scenarios. Redundant edits can pass when they leave
the correct final state. Report each complete track separately.
The original audit covers the v0.1 prefix only. See NETCONFEVAL.md
for the adapter and the separate reachability experiment.

## Generations format

One JSON object per line: `{"id": <case id>, "generated":
<raw model output>, "stopped_cleanly": <bool, optional>}`.
Sampling conditions are the submitter's choice; the recorded
baselines used greedy decoding, seed 1234, max_tokens 768 (see
`baselines/REPRODUCTION.md`).

## Distinct metrics (never blended)

Every scoring run reports these six families **separately**:

| Metric | yang_schema | conflict_order | requirements | composition |
|---|---|---|---|---|
| intended_change | per-family mechanical pass | verdict accuracy + full-exact rate | semantic full correctness | applied state == gold after-state |
| preservation | unsupported (subsumed by whole-state equality in state_reconstruction) | unsupported (no state edited) | preservation-failure rate on gold-delta cases | preservation_ok rate |
| clarification | unsupported (no such outcome) | unsupported (no such outcome) | clarify full accuracy (reason + detail leaf) | unsupported (no such outcome) |
| formatting | extractable JSON / readable leading verdict where required | envelope rate | parseable-outcome rate | applied rate (parse + valid ops + applier accepts) |
| rendering | **unsupported in v0.2.0** | **unsupported** | **unsupported** | **unsupported** |
| device_readback | **unsupported in v0.2.0** | **unsupported** | **unsupported** | **unsupported** |

Unsupported means the stage does not exist in this package —
not that it scored zero.

## Holdout policy (summary)

Public cases are development material. Endpoint evaluation uses
sealed holdouts that are **not** in this repository (reserved
skill holdouts 52+52, the 120-case composition holdout, the
8-item bench held-out slice): existence and counts are recorded
in `cases/MANIFEST.json`; content is never published, and this
package's scorers never read them. Full policy: MAINTENANCE.md
and AUDIT.md.

## Rules for use

- Do not train or tune on these cases and then report scores on
  them as evaluation; they are public development data.
- Never tune on the sealed holdouts (they are not available
  anyway) — and do not tune on these public cases *against* a
  sealed-holdout claim.
- Report the benchmark version (v0.2.0) and the case-manifest
  sha256s with any published score.

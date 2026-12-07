#!/usr/bin/env python3
"""Semantic state-application scorer for the composition task
(pinned dev set, 56 cases).

Ported from the NetConfig SLM project's retention scorer
(yang-learn/skill-tranche/composition_dev/baselines/
score_compdev_semantic.py). For each case, the generation's
edits are applied to the case's before-state with the project's
deterministic applier (scorer.applier). Grades:

  (a) intended change achieved — applied state canonically
      equals the gold after-state;
  (b) preservation — the before->applied leaf diff removes
      nothing and touches only leaf paths in the gold intended
      diff.

Failure categories are reported, never folded into the score:
unparseable / unsupported_op / invalid_edit (priority in that
order); a case with any bad edit is categorized and not applied.

Difference from the source scorer: before/after states are
inlined in the public case records instead of read from
instance files.
"""
from __future__ import annotations

import json

from .applier import apply_mine, diff_mine, intended_mine
from .common import extract_json

SUPPORTED_OPS = ("add_entry", "set")


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True)


def validate_edits(edits):
    for i, e in enumerate(edits):
        if not isinstance(e, dict):
            return "invalid_edit", f"edit {i}: not an object"
        op = e.get("op")
        if op not in SUPPORTED_OPS:
            return "unsupported_op", f"edit {i}: op={op!r}"
        if not isinstance(e.get("path"), str) or not e["path"]:
            return "invalid_edit", f"edit {i}: missing path"
        tgt = e.get("target")
        if not isinstance(tgt, dict) or not isinstance(
                tgt.get("key"), dict):
            return "invalid_edit", f"edit {i}: missing target.key"
        if "new" not in e:
            return "invalid_edit", f"edit {i}: missing new"
        if op == "add_entry" and not isinstance(e["new"], dict):
            return "invalid_edit", f"edit {i}: add_entry new not object"
    return None, ""


def grade_case(rec, generated):
    before = rec["fact"]["before_state"]
    after = rec["fact"]["after_state"]
    target = rec["fact"]["composition"]["target_interface"]
    i_added, _i_removed, i_modified = intended_mine(
        rec["fact"]["edits"], target)
    intended_paths = ({p for p, _ in i_added}
                      | {p for p, _, _ in i_modified})
    row = {"id": rec["id"], "category": None, "detail": "",
           "applied": False, "intended_achieved": False,
           "preservation_ok": False, "semantic_pass": False,
           "n_edits": 0, "changed_paths": None,
           "removed_paths": None}
    obj = extract_json(generated)
    if obj is None or not isinstance(obj.get("edits"), list):
        row["category"] = "unparseable"
        row["detail"] = "no JSON object with an edits list"
        return row
    edits = obj["edits"]
    row["n_edits"] = len(edits)
    cat, detail = validate_edits(edits)
    if cat is not None:
        row["category"] = cat
        row["detail"] = detail
        return row
    try:
        applied = apply_mine(before, edits)
    except Exception as exc:  # noqa: BLE001
        row["category"] = "invalid_edit"
        row["detail"] = f"applier rejected: {type(exc).__name__}: {exc}"
        return row
    row["applied"] = True
    row["category"] = "applied"
    row["intended_achieved"] = _canon(applied) == _canon(after)
    d_added, d_removed, d_modified = diff_mine(before, applied)
    changed = ({p for p, _ in d_added}
               | {p for p, _, _ in d_modified})
    removed = {p for p, _ in d_removed}
    row["changed_paths"] = sorted(changed)
    row["removed_paths"] = sorted(removed)
    row["preservation_ok"] = (not removed
                              and changed <= intended_paths)
    row["semantic_pass"] = (row["intended_achieved"]
                            and row["preservation_ok"])
    return row


def aggregate(rows):
    n = len(rows)
    agg = {"n": n}
    for cat in ("unparseable", "unsupported_op", "invalid_edit",
                "applied"):
        agg[cat] = sum(1 for r in rows if r["category"] == cat)
    applied = [r for r in rows if r["applied"]]
    agg["intended_achieved"] = sum(
        1 for r in applied if r["intended_achieved"])
    agg["preservation_ok"] = sum(
        1 for r in applied if r["preservation_ok"])
    agg["semantic_pass"] = sum(
        1 for r in rows if r["semantic_pass"])
    agg["semantic_pass_pct"] = round(
        100 * agg["semantic_pass"] / n, 1) if n else None
    agg["applied_intended_and_preserved"] = sum(
        1 for r in applied if r["intended_achieved"]
        and r["preservation_ok"])
    agg["applied_intended_not_preserved"] = sum(
        1 for r in applied if r["intended_achieved"]
        and not r["preservation_ok"])
    agg["applied_preserved_not_intended"] = sum(
        1 for r in applied if not r["intended_achieved"]
        and r["preservation_ok"])
    agg["applied_neither"] = sum(
        1 for r in applied if not r["intended_achieved"]
        and not r["preservation_ok"])
    return agg


def score(cases, gens):
    refs = {r["id"]: r for r in cases}
    missing = [i for i in refs if i not in gens]
    if missing:
        raise ValueError(f"missing generations for {missing[:5]}")
    rows = [grade_case(refs[rid], gens[rid]["generated"])
            for rid in sorted(refs)]
    return aggregate(rows), rows

#!/usr/bin/env python3
"""Scorer for the conflict_order task (v0.3 plus historical replay).

Ported from the NetConfig SLM project's dev scorer
(yang-learn/skill-tranche/baselines/score_confdev.py). Grades:

  * envelope compliance — the whole output is one JSON object
    with exactly the keys {"conflict", "contradictions"},
    conflict a bool, every contradiction an object with exactly
    {"earlier": int, "later": int, "winner": "allow"|"forbid",
    "overlap": "full"|"partial"};
  * verdict accuracy — the parsed "conflict" bool vs gold (over
    all cases, and over envelope-compliant cases);
  * full exact — the parsed object deep-equals the gold label.

Failure classes: unparseable, envelope_broken, verdict_wrong,
detail_wrong, clean.
"""
from __future__ import annotations

import json
from .common import strict_object, same


def envelope_ok(obj) -> bool:
    if not isinstance(obj, dict):
        return False
    if set(obj) != {"conflict", "contradictions"}:
        return False
    if not isinstance(obj["conflict"], bool):
        return False
    if not isinstance(obj["contradictions"], list):
        return False
    for c in obj["contradictions"]:
        if not isinstance(c, dict):
            return False
        if set(c) != {"earlier", "later", "winner", "overlap"}:
            return False
        if type(c["earlier"]) is not int or \
                type(c["later"]) is not int:
            return False
        if c["winner"] not in ("allow", "forbid"):
            return False
        if c["overlap"] not in ("full", "partial"):
            return False
    return True


def score(cases, gens):
    gold = {c["id"]: c["gold"] for c in cases}
    fam = {c["id"]: c["family"] for c in cases}
    missing = [i for i in gold if i not in gens]
    if missing:
        raise ValueError(f"missing generations for {missing[:5]}")
    rows = []
    for mid in sorted(gold):
        text = gens[mid]["generated"].strip()
        cls, verdict, exact = None, None, False
        try:
            obj = strict_object(text) if cases[0].get("version") else json.loads(text)
            if obj is None:
                cls = "unparseable"
        except Exception:
            obj = None
            cls = "unparseable"
        if obj is not None:
            if isinstance(obj, dict) and \
                    isinstance(obj.get("conflict"), bool):
                verdict = obj["conflict"]
            if not envelope_ok(obj):
                cls = "envelope_broken"
            elif verdict != gold[mid]["conflict"]:
                cls = "verdict_wrong"
            elif obj != gold[mid]:
                cls = "detail_wrong"
            else:
                cls, exact = "clean", True
        rows.append({"id": mid, "family": fam[mid], "class": cls,
                     "verdict": verdict,
                     "gold_conflict": gold[mid]["conflict"],
                     "exact": exact})
    n = len(rows)
    env = [r for r in rows if r["class"] not in
           ("unparseable", "envelope_broken")]
    summary = {
        "n": n,
        "envelope_compliant": len(env),
        "envelope_rate": round(len(env) / n, 4),
        "verdict_correct_all": sum(
            1 for r in rows if r["verdict"] is not None
            and r["verdict"] == r["gold_conflict"]),
        "verdict_accuracy_all": round(sum(
            1 for r in rows if r["verdict"] is not None
            and r["verdict"] == r["gold_conflict"]) / n, 4),
        "verdict_accuracy_envelope": round(sum(
            1 for r in env
            if r["verdict"] == r["gold_conflict"]) / len(env), 4)
        if env else None,
        "full_exact": sum(1 for r in rows if r["exact"]),
        "full_exact_rate": round(
            sum(1 for r in rows if r["exact"]) / n, 4),
        "classes": {},
        "confusion": {
            "gold_true_pred_true": sum(
                1 for r in rows if r["gold_conflict"]
                and r["verdict"] is True),
            "gold_true_pred_false": sum(
                1 for r in rows if r["gold_conflict"]
                and r["verdict"] is False),
            "gold_false_pred_true": sum(
                1 for r in rows if not r["gold_conflict"]
                and r["verdict"] is True),
            "gold_false_pred_false": sum(
                1 for r in rows if not r["gold_conflict"]
                and r["verdict"] is False),
            "no_verdict": sum(
                1 for r in rows if r["verdict"] is None),
        },
    }
    for r in rows:
        summary["classes"][r["class"]] = \
            summary["classes"].get(r["class"], 0) + 1
    return summary, rows

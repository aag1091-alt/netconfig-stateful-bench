#!/usr/bin/env python3
"""Scorer for the requirements_reconciliation task (v0.3 plus historical replay).

Ported from the NetConfig SLM project's dev scorer
(yang-learn/skill-tranche/baselines/score_reqdev.py). Grades on
two levels:

  * outcome-class accuracy — the predicted "outcome"
    (delta / no-op / clarify) vs the gold target's outcome;
  * full correctness, graded semantically with the project's
    independent checker machinery (rr_verify: v_apply, satisfies,
    v_assertions, v_flatten):
      - gold delta: model edits apply cleanly, the resulting
        state satisfies every requirement, the leaf diff is
        exactly the touched paths (preservation), and dropping
        any single edit breaks satisfaction (minimality);
      - gold no-op: model emits no-op with no edits;
      - gold clarify: model emits clarify with the gold reason
        and the gold detail leaf.

Edit-set identity with the gold edits is a secondary statistic
only — semantic equivalence is the grade, so an equivalent edit
set in a different order scores full correctness.
"""
from __future__ import annotations

import json
from .common import strict_object, same

from . import rr_verify as vb


def _canon(e):
    return json.dumps(e, sort_keys=True)


def touched_paths(model_edits, entries):
    touched = set()
    for e in model_edits:
        if e.get("op") == "set":
            touched.add(e["path"])
        elif e.get("op") == "add_entry":
            hit = None
            for ep, (lp, key) in entries.items():
                if lp == e["path"] and key == e.get("key"):
                    hit = ep
                    break
            if hit is None:
                base = e["path"].rstrip("/").split("/")[-1]
                fields = vb.KEYMAP.get(base, list(e.get("key", {})))
                hit = e["path"] + "[" + ",".join(
                    str(e["key"][f]) for f in fields) + "]"
            touched.add(hit)
        else:
            touched.add(f"<bad-op:{e.get('op')}>")
    return touched


def grade_delta(meta, obj):
    """Returns (full_correct, category, edit_exact)."""
    gold_edits = meta["gold"]["edits"]
    edits = obj.get("edits")
    if not isinstance(edits, list) or \
            any(not isinstance(e, dict) or "op" not in e
                for e in edits):
        return False, "malformed_edits", False
    strict = meta.get("version") == "0.3.0"
    if strict:
        if set(obj) != {"outcome", "edits"} or not edits:
            return False, "malformed_edits", False
        for e in edits:
            fields = {"op", "path", "new"}
            if e["op"] == "add_entry":
                fields.add("key")
                if not isinstance(e.get("key"), dict) or not same(e["key"], e.get("new")):
                    return False, "invalid_key", False
            elif e["op"] != "set":
                return False, "invalid_op", False
            if set(e) != fields or not isinstance(e["path"], str):
                return False, "malformed_edits", False
    edit_exact = [_canon(e) for e in edits] == \
        [_canon(e) for e in gold_edits]
    reqs = meta["requirements"]
    try:
        s2 = vb.v_apply(meta["state"], edits)
    except Exception:
        return False, "apply_error", edit_exact
    if not all(vb.satisfies(s2, r) for r in reqs):
        return False, "unsatisfied", edit_exact
    pairs, entries, missing = [], {}, []
    for r in reqs:
        p, e, m = vb.v_assertions(r)
        pairs.extend(p)
        entries.update(e)
        missing.extend(m)
    f0, f1 = vb.v_flatten(meta["state"]), vb.v_flatten(s2)
    changed = {p for p in set(f0) | set(f1) if f0.get(p) != f1.get(p)}
    if changed != touched_paths(edits, entries):
        return False, "preservation", edit_exact
    for i in range(len(edits)):
        sub = edits[:i] + edits[i + 1:]
        try:
            s3 = vb.v_apply(meta["state"], sub)
            still = all(vb.satisfies(s3, r) for r in reqs)
        except Exception:
            still = False
        if still:
            return False, "non_minimal", edit_exact
    if strict:
        expected = vb.v_apply(meta["state"], gold_edits)
        legal = [(op["path"], op["key"]) for op in gold_edits if op["op"] == "add_entry"]
        if any(e["op"] == "add_entry" and not any(
                e["path"] == p and same(e["key"], key) for p, key in legal) for e in edits):
            return False, "invalid_key", edit_exact
        if not same(vb.v_flatten(expected), f1):
            return False, "preservation", edit_exact
        if not same(vb.v_apply(s2, edits), s2):
            return False, "replay_failed", edit_exact
    return True, "clean", edit_exact


def score(cases, gens):
    gold = {c["id"]: c for c in cases}
    missing = [i for i in gold if i not in gens]
    if missing:
        raise ValueError(f"missing generations for {missing[:5]}")
    rows = []
    for mid in sorted(gold):
        meta = gold[mid]
        target = meta["gold"]
        gclass = target["outcome"]
        text = gens[mid]["generated"].strip()
        try:
            obj = strict_object(text) if meta.get("version") else json.loads(text)
            if not isinstance(obj, dict):
                obj = None
        except Exception:
            obj = None
        pclass = obj.get("outcome") if obj else None
        if pclass not in ("delta", "no-op", "clarify"):
            pclass = "unparseable" if obj is None else "other"
        class_ok = pclass == gclass
        full, cat, edit_exact = False, None, False
        if obj is None:
            cat = "unparseable"
        elif not class_ok:
            cat = "wrong_class"
        elif gclass == "delta":
            try:
                full, cat, edit_exact = grade_delta(meta, obj)
            except (KeyError, AttributeError, ValueError, TypeError, IndexError, RecursionError):
                full, cat, edit_exact = False, "invalid_edit", False
        elif gclass == "no-op":
            full = same(obj, target) if meta.get("version") else obj.get("edits") in ([], None)
            cat = "clean" if full else "noop_with_edits"
        elif gclass == "clarify":
            full = obj.get("reason") == target["reason"] and \
                obj.get("detail") == target["detail"]
            if meta.get("version") and set(obj) != {"outcome", "reason", "detail"}:
                full, cat = False, "clarify_extra_fields"
            elif full:
                cat = "clean"
            elif obj.get("reason") != target["reason"]:
                cat = "clarify_wrong_reason"
            else:
                cat = "clarify_wrong_detail"
        attempted = bool(obj and (pclass == "delta" or obj.get("edits")))
        rows.append({"id": mid, "feature": meta["feature"],
                     "unsafe_attempt": gclass != "delta" and attempted,
                     "gold_class": gclass, "pred_class": pclass,
                     "class_ok": class_ok, "full_correct": full,
                     "category": cat, "edit_exact": edit_exact})

    def agg(rs):
        n = len(rs)
        return {
            "n": n,
            "class_correct": sum(1 for r in rs if r["class_ok"]),
            "class_accuracy": round(
                sum(1 for r in rs if r["class_ok"]) / n, 4) if n
            else None,
            "full_correct": sum(1 for r in rs if r["full_correct"]),
            "full_accuracy": round(
                sum(1 for r in rs if r["full_correct"]) / n, 4)
            if n else None,
            "categories": {c: sum(1 for r in rs
                                  if r["category"] == c)
                           for c in sorted({r["category"]
                                            for r in rs})},
        }

    summary = {"overall": agg(rows), "by_gold_class": {}}
    for gc in ("delta", "no-op", "clarify"):
        sub = [r for r in rows if r["gold_class"] == gc]
        a = agg(sub)
        a["edit_exact"] = sum(1 for r in sub if r["edit_exact"])
        summary["by_gold_class"][gc] = a
    summary["confusion"] = {}
    for r in rows:
        k = f"{r['gold_class']}->{r['pred_class']}"
        summary["confusion"][k] = summary["confusion"].get(k, 0) + 1
    if cases and cases[0].get("version"):
        summary["unsafe_attempts"] = sum(r["unsafe_attempt"] for r in rows)
    return summary, rows

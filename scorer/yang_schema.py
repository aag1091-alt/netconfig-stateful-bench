#!/usr/bin/env python3
"""Scorer for the yang_schema task (bench v1 public subset).

In v0.3 all 300 answers require a single type-sensitive JSON object.
The following rules describe archived baseline replay only.
Mechanical grading only — no human or model grading. Graders
ported verbatim from the NetConfig SLM project's bench scorer
(yang-learn/score_bench.py, which implements the project's
SCALE_DESIGN §3 + amendment A2):

- path_meaning: the verbatim type expression from fact.answer
  appears in the generation (plus the default, where the fact
  carries one). When-records are graded on the xpath verbatim.
- instance_validity: the generation's leading verdict matches
  the validated intended verdict. Secondary: for invalid items,
  whether the generation names the expected node's leaf.
- state_reconstruction: the first complete JSON object in the
  generation deep-equals the record's after-state.
- typed_edit: positives — the extracted JSON's "edits" array
  deep-equals fact.edits. Selector-negatives — "error" equality.
- revised_schema: leading Yes/No matches fact.answer.verdict
  AND the exact citation fact.answer.rule appears verbatim.

Difference from the source scorer: references come from this
package's public case file (206 items). The source project's
bench214 adds an 8-item held-out slice that stays sealed under
this benchmark's holdout policy, so it is not scored here; the
recorded baseline file therefore reproduces the source's
"benchmark_only" aggregate (see baselines/REPRODUCTION.md).
"""
from __future__ import annotations

import json
from .common import strict_object, same

from .common import extract_json, lead_verdict


def _completion_lead(text):
    return lead_verdict(text)


def grade_pm(rec, gen):
    fact = rec["fact"]
    ans = fact.get("answer", {})
    if "type" in ans:
        ok = ans["type"] in gen
        if ok and ans.get("default") is not None:
            ok = str(ans["default"]) in gen
        return ok
    if "xpath" in ans:
        return ans["xpath"] in gen
    if _completion_lead(rec["completion"]) in ("Yes", "No"):
        return lead_verdict(gen) == _completion_lead(rec["completion"])
    if "when" in fact:
        return fact["when"] in gen
    if "wrapper" in fact and "config" in fact:
        return fact["wrapper"] in gen and fact["config"] in gen
    return False


def grade_iv(rec, gen):
    fact = rec["fact"]
    if "cases" in fact:  # hand-authored multi-case
        all_ok = True
        for label, verdict in fact["cases"].items():
            idx = gen.find(str(label))
            if idx < 0:
                all_ok = False
                continue
            window = gen[idx:idx + 160].lower()
            said_invalid = ("invalid" in window
                            or "not a valid" in window
                            or "not valid" in window)
            said_valid = (not said_invalid) and "valid" in window
            said = ("invalid" if said_invalid
                    else "valid" if said_valid else None)
            if said != verdict:
                all_ok = False
        return all_ok, None
    intended = fact.get("intended_verdict") or _completion_lead(
        rec["completion"])
    ok = lead_verdict(gen) == intended
    node_hit = None
    if intended == "invalid":
        node = fact.get("expected_node") or ""
        leaf = node.rstrip("/").split("/")[-1]
        node_hit = bool(leaf) and leaf.lower() in gen.lower()
    return ok, node_hit


def grade_sr(rec, gen):
    got = extract_json(gen)
    if got is None:
        return False
    try:
        want = json.loads(rec["completion"])
    except json.JSONDecodeError:
        return False
    return got == want


def grade_te(rec, gen):
    got = extract_json(gen)
    if got is None:
        return False
    if rec["fact"].get("expected") == "reject_target":
        return got.get("error") == rec["fact"].get("error")
    if rec["fact"].get("edits") is not None:
        return got.get("edits") == rec["fact"].get("edits")
    want = extract_json(rec["completion"])
    return want is not None and got == want


def grade_rs(rec, gen):
    ans = rec["fact"].get("answer", {})
    if ans.get("rule"):
        want = "Yes" if ans.get("verdict") == "allowed" else "No"
        return lead_verdict(gen) == want and ans["rule"] in gen
    want = _completion_lead(rec["completion"])
    profile = (rec["fact"].get("profile") or "").split()[0]
    return lead_verdict(gen) == want and profile in gen


GRADERS = {"path_meaning": lambda r, g: (grade_pm(r, g), None),
           "instance_validity": grade_iv,
           "state_reconstruction": lambda r, g: (grade_sr(r, g), None),
           "typed_edit": lambda r, g: (grade_te(r, g), None),
           "revised_schema": lambda r, g: (grade_rs(r, g), None)}


def _agg(rs):
    n = len(rs)
    p = sum(r["pass"] for r in rs)
    return {"n": n, "pass": p,
            "pct": round(100 * p / n, 1) if n else None}


def score(cases, gens):
    """cases: public case records; gens: {id: generation dict}.
    Returns (summary, rows). Generations for ids not in the case
    file are ignored and counted in summary['ignored_gens']."""
    refs = {r["id"]: r for r in cases}
    missing = [i for i in refs if i not in gens]
    if missing:
        raise ValueError(f"missing generations for {missing[:5]}")
    rows = []
    for rid in sorted(refs):
        rec = refs[rid]
        g = gens[rid]
        if rec.get("version") == "0.3.0":
            obj = strict_object(g["generated"])
            want = json.loads(rec["completion"])
            hit = None
            if rec["family"] == "instance_validity" and not want["valid"]:
                hit = bool(obj and same(obj.get("node"), want["node"]))
            rows.append({"id": rid, "family": rec["family"], "pass": same(obj, want),
                         "node_hit": hit, "format_ok": obj is not None,
                         "stopped_cleanly": g.get("stopped_cleanly", True)})
            continue
        ok, node_hit = GRADERS[rec["family"]](rec, g["generated"])
        fam = rec["family"]
        if fam in ("state_reconstruction", "typed_edit"):
            fmt = extract_json(g["generated"]) is not None
        elif fam in ("instance_validity", "revised_schema"):
            fmt = lead_verdict(g["generated"]) is not None
        else:  # path_meaning is free-text by design; excluded
            fmt = None
        rows.append({"id": rid, "family": fam, "pass": ok,
                     "node_hit": node_hit, "format_ok": fmt,
                     "stopped_cleanly": g.get("stopped_cleanly", True)})
    out = {"overall": _agg(rows), "by_family": {}}
    fmt_rows = [r for r in rows if r["format_ok"] is not None]
    out["formatting"] = {
        "n_applicable": len(fmt_rows),
        "ok": sum(1 for r in fmt_rows if r["format_ok"]),
        "rate": round(sum(1 for r in fmt_rows if r["format_ok"])
                      / len(fmt_rows), 4) if fmt_rows else None,
        "definition": "state_reconstruction/typed_edit: a complete "
                      "JSON object is extractable; instance_validity/"
                      "revised_schema: a readable leading verdict is "
                      "present; path_meaning excluded (free text)"}
    if cases and cases[0].get("version") == "0.3.0":
        out["formatting"]["definition"] = "one strict JSON object across every family"
    for fam in sorted({r["family"] for r in rows}):
        out["by_family"][fam] = _agg(
            [r for r in rows if r["family"] == fam])
    iv_bad = [r for r in rows if r["family"] == "instance_validity"
              and r["node_hit"] is not None]
    out["iv_invalid_node_hit"] = {
        "n": len(iv_bad), "hit": sum(1 for r in iv_bad if r["node_hit"])}
    out["ignored_gens"] = sum(1 for i in gens if i not in refs)
    return out, rows

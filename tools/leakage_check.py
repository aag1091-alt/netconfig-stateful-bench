#!/usr/bin/env python3
"""Leakage evidence for netconfig-stateful-bench (see AUDIT.md).

Compares the PUBLIC case prompts against:
  * the v71 training snapshot (tinker-full/train_full_chat.jsonl,
    105,406 records),
  * the v98 training snapshot
    (tinker-candidate-v98/train_candidate_chat.jsonl, 118,325),
  * each SEALED holdout set (skill holdouts 52+52, composition
    holdout v98 120, bench held-out slice 8).

For sealed sets only COUNTS are reported (exact and normalized
prompt collisions); sealed content is hashed/compared locally in
the source repo and never copied into this package. Normalization
= lowercase + whitespace collapse. This is the same exact /
normalized standard the source project's own overlap checks use;
the source project additionally ran 8-gram/Jaccard near-duplicate
checks at case-build time (reports in the source repo).

Usage: leakage_check.py --source /path/to/netconfig-slm \
         --cases cases/ [--out leakage_report.json]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def load_jsonl(p):
    return [json.loads(l) for l in p.read_text().splitlines()
            if l.strip()]


def prompts_of(rec):
    if "prompt" in rec:
        return rec["prompt"]
    if "messages" in rec:
        return "\n".join(m["content"] for m in rec["messages"]
                         if m["role"] == "user")
    return None


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def prompt_set(path):
    exact, normed = set(), set()
    for r in load_jsonl(path):
        p = prompts_of(r)
        if p is not None:
            exact.add(p)
            normed.add(norm(p))
    return exact, normed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--cases", required=True)
    ap.add_argument("--out")
    args = ap.parse_args()
    yl = Path(args.source) / "yang-learn"
    cases = Path(args.cases)

    public = {
        "yang_schema": cases / "yang_schema/bench.jsonl",
        "conflict_order": cases / "conflict_order/dev.jsonl",
        "requirements_reconciliation":
            cases / "requirements_reconciliation/dev.jsonl",
        "composition": cases / "composition/dev.jsonl",
    }
    refs = {
        "train_snapshot_v71": yl / "tinker-full/train_full_chat.jsonl",
        "train_snapshot_v98":
            yl / "tinker-candidate-v98/train_candidate_chat.jsonl",
        "sealed_skill_holdout_conflict":
            yl / "skill-tranche/conflict_order/batch1/holdout.jsonl",
        "sealed_skill_holdout_requirements":
            yl / "skill-tranche/requirements_reconciliation/batch1/holdout.jsonl",
        "sealed_composition_holdout_v98": yl / "corpus/holdout_v98.jsonl",
        "sealed_bench_held_out_slice":
            yl / "tinker-bench/bench214/held_out.jsonl",
    }
    report = {"public_sizes": {}, "references": {}}
    pub_sets = {}
    for name, p in public.items():
        e, n = prompt_set(p)
        pub_sets[name] = (e, n)
        report["public_sizes"][name] = {"prompts": len(e)}
    # public-vs-public cross overlap
    names = list(pub_sets)
    cross = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            cross[f"{a} vs {b}"] = {
                "exact": len(pub_sets[a][0] & pub_sets[b][0]),
                "normalized": len(pub_sets[a][1] & pub_sets[b][1])}
    report["public_cross_overlap"] = cross
    for rname, rp in refs.items():
        e, n = prompt_set(rp)
        entry = {"prompts": len(e), "vs_public": {}}
        for pname, (pe, pn) in pub_sets.items():
            entry["vs_public"][pname] = {
                "exact": len(pe & e), "normalized": len(pn & n)}
        report["references"][rname] = entry
        print(rname, entry)
    if args.out:
        Path(args.out).write_text(json.dumps(report, indent=1) + "\n")
        print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

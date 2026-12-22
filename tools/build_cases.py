#!/usr/bin/env python3
"""Build the public case files of netconfig-stateful-bench from the
NetConfig SLM project repo (provenance-preserving, one-way export).

Only public, project-authored material is exported:
  * yang_schema: bench214's benchmark.jsonl (206 items). The 8-item
    bench held_out.jsonl slice is an endpoint holdout and is NOT
    exported (see AUDIT.md / holdout policy).
  * conflict_order dev (52) and requirements_reconciliation dev (52):
    the pinned dev splits, chat prompt merged with the gold meta
    record (line-aligned join, the same alignment the project's own
    baseline inputs were verified against). Train and holdout
    splits are NOT exported.
  * composition dev (56): dev records with their before/after
    instance files inlined, so the public cases are self-contained.

Sealed material is never read by this script except to COUNT lines
for the manifest's sealed-inventory section (no content is copied).

Usage: build_cases.py --source /path/to/netconfig-slm --out legacy-export/
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def user_text(rec) -> str:
    for m in rec["messages"]:
        if m["role"] == "user":
            return m["content"]
    raise ValueError("no user message")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    src = Path(args.source)
    yl = src / "yang-learn"
    out = Path(args.out)
    if out.resolve() == Path(__file__).resolve().parents[1] / "cases":
        ap.error("This builder only exports v0.1. Choose a separate output directory.")
    manifest = {"version": "0.1.0", "files": {}, "sealed_inventory": {}}

    def emit(rel: str, rows: list, provenance: dict):
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(json.dumps(r, sort_keys=True) + "\n"
                             for r in rows))
        manifest["files"][rel] = {
            "records": len(rows), "sha256": sha256_file(p),
            **provenance}
        print(f"{rel}: {len(rows)} records")

    # ---- yang_schema (bench v1 public subset, 206) ----------------
    bench = load_jsonl(yl / "tinker-bench/bench214/benchmark.jsonl")
    emit("yang_schema/bench.jsonl", bench, {
        "source": "yang-learn/tinker-bench/bench214/benchmark.jsonl",
        "source_repo": "github.com/aag1091-alt/netconfig-slm",
        "origin": "project-authored frozen bench v1 (template + "
                  "hand-authored items), generators in the source "
                  "repo under yang-learn/",
        "note": "bench214 in the source project = these 206 items "
                "+ an 8-item held-out slice that stays sealed "
                "under the holdout policy and is not exported."})

    # ---- conflict_order dev (52) ----------------------------------
    dev = load_jsonl(yl / "skill-tranche/conflict_order/batch1/dev.jsonl")
    meta = load_jsonl(yl / "skill-tranche/conflict_order/batch1/dev_meta.jsonl")
    assert len(dev) == len(meta) == 52
    rows = []
    for d, m in zip(dev, meta):
        rows.append({
            "id": m["id"], "task": "conflict_order", "split": "dev",
            "family": m["family"], "group": m["group"],
            "prompt": user_text(d),
            "statements": m["statements"],
            "gold": m["label"]})
    emit("conflict_order/dev.jsonl", rows, {
        "source": "yang-learn/skill-tranche/conflict_order/batch1/"
                  "dev.jsonl + dev_meta.jsonl (line-aligned join)",
        "source_repo": "github.com/aag1091-alt/netconfig-slm",
        "origin": "project-authored synthetic policy statements "
                  "(gen_conflict_order.py), labels by the project's "
                  "independent checker (checker.py); batch1 commit "
                  "f5678ea3",
        "pinned_sha256_source_dev": "2e1e4f084c0b739932d80bca63e927b603f"
                                    "ba721d5eb15e2b6f0fe929dc7b05b"})

    # ---- requirements_reconciliation dev (52) ---------------------
    dev = load_jsonl(yl / "skill-tranche/requirements_reconciliation/batch1/dev.jsonl")
    meta = load_jsonl(yl / "skill-tranche/requirements_reconciliation/batch1/dev_meta.jsonl")
    assert len(dev) == len(meta) == 52
    rows = []
    for d, m in zip(dev, meta):
        rows.append({
            "id": m["id"], "task": "requirements_reconciliation",
            "split": "dev", "feature": m["feature"],
            "prompt": user_text(d),
            "state": m["state"], "requirements": m["requirements"],
            "gold": m["target"]})
    emit("requirements_reconciliation/dev.jsonl", rows, {
        "source": "yang-learn/skill-tranche/requirements_reconciliation/"
                  "batch1/dev.jsonl + dev_meta.jsonl (line-aligned join)",
        "source_repo": "github.com/aag1091-alt/netconfig-slm",
        "origin": "project-authored synthetic states/requirements "
                  "(gen_reconcile.py), targets verified by the "
                  "project's independent checker 2 (verify_batch.py); "
                  "batch1 commit 4bacb717",
        "pinned_sha256_source_dev": "c0fedcd1d25783e679f34d08dd87e868763"
                                    "ac484e6213b75ef5d2a9b8a6498f6"})

    # ---- composition dev (56), instances inlined -------------------
    comp_dir = yl / "skill-tranche/composition_dev"
    rows = []
    for r in load_jsonl(comp_dir / "dev.jsonl"):
        fact = dict(r["fact"])
        before = json.loads((yl / "skill-tranche" /
                             fact["before_file"]).read_text())
        after = json.loads((yl / "skill-tranche" /
                            fact["after_file"]).read_text())
        fact["before_state"] = before
        fact["after_state"] = after
        del fact["before_file"], fact["after_file"]
        rows.append({**r, "fact": fact})
    emit("composition/dev.jsonl", rows, {
        "source": "yang-learn/skill-tranche/composition_dev/dev.jsonl "
                  "+ instances/compdev/*.json (inlined)",
        "source_repo": "github.com/aag1091-alt/netconfig-slm",
        "origin": "project-authored multi-edit composition cases "
                  "(build_composition_dev.py), independently "
                  "verified (VERIFICATION_REPORT.json: 56/56 apply "
                  "+ preservation, 112/112 yangson valid); commit "
                  "0cd72aa5",
        "pinned_sha256_source_dev": "edd3bda8b44f93349b3c0de663b2838a8f941f2"
                                    "b09671b0e16782f1fc7587466"})

    # ---- sealed inventory: counts only, no content -----------------
    sealed = {
        "skill_holdout_conflict_order": yl / "skill-tranche/conflict_order/batch1/holdout.jsonl",
        "skill_holdout_requirements_reconciliation": yl / "skill-tranche/requirements_reconciliation/batch1/holdout.jsonl",
        "composition_holdout_v98": yl / "corpus/holdout_v98.jsonl",
        "bench_held_out_slice": yl / "tinker-bench/bench214/held_out.jsonl",
    }
    for name, p in sealed.items():
        n = sum(1 for l in p.read_text().splitlines() if l.strip())
        manifest["sealed_inventory"][name] = {
            "records": n,
            "policy": "sealed endpoint holdout — existence and count "
                      "only; content never exported, never scored "
                      "against by this package"}
        print(f"sealed {name}: {n} records (count only)")

    (out / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=1) + "\n")
    print("wrote", out / "MANIFEST.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

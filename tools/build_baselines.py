#!/usr/bin/env python3
"""Assemble baselines/ from the NetConfig SLM project repo:
copy the recorded generations for the two published checkpoints
(v71 = "full", v98 = "candidate"), score them with THIS package's
scorer, cross-check the results against the source project's own
recorded score files, and write baselines/expected_scores.json.

Cross-checks (all must hold, or the build fails):
  * yang_schema overall == the source's recorded
    "benchmark_only" aggregate (206 public items) for both arms;
  * conflict_order summary == recorded scores_confdev summary;
  * requirements_reconciliation overall/by_gold_class/confusion
    == recorded scores_reqdev summary;
  * composition aggregate == recorded scores_compdev_semantic
    aggregate.
The yang_schema per-family and formatting figures in
expected_scores.json are computed by this package's scorer on
the public 206-item subset (the source's by_family covers all
214 bench214 items including the sealed 8-item slice, so it is
not reproducible from public data — see REPRODUCTION.md).

Usage: build_baselines.py --source /path/to/netconfig-slm
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from run_bench import TASKS, score_task  # noqa: E402

GEN_SOURCES = {
    ("v71", "yang_schema"): "tinker-bench/gens_bench214_full.jsonl",
    ("v98", "yang_schema"): "tinker-bench/gens_bench214_candidate.jsonl",
    ("v71", "conflict_order"): "skill-tranche/baselines/gens_confdev_full.jsonl",
    ("v98", "conflict_order"): "skill-tranche/baselines/gens_confdev_candidate.jsonl",
    ("v71", "requirements_reconciliation"): "skill-tranche/baselines/gens_reqdev_full.jsonl",
    ("v98", "requirements_reconciliation"): "skill-tranche/baselines/gens_reqdev_candidate.jsonl",
    ("v71", "composition"): "skill-tranche/composition_dev/baselines/gens_compdev_full.jsonl",
    ("v98", "composition"): "skill-tranche/composition_dev/baselines/gens_compdev_candidate.jsonl",
}
ARM_SRC = {"v71": "full", "v98": "candidate"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    args = ap.parse_args()
    yl = Path(args.source) / "yang-learn"

    for (arm, task), rel in GEN_SOURCES.items():
        dst = ROOT / "baselines" / "generations" / arm / f"{task}.jsonl"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(yl / rel, dst)
        print("copied", dst.relative_to(ROOT))

    expected = {}
    for arm in ("v71", "v98"):
        expected[arm] = {}
        for task in TASKS:
            res = score_task(
                task, ROOT / "baselines" / "generations" / arm
                / f"{task}.jsonl")
            expected[arm][task] = res["summary"]
            print(f"scored {arm}/{task}")

    # ---- cross-checks against the source's recorded scores ----
    errs = []
    for arm in ("v71", "v98"):
        src_arm = ARM_SRC[arm]
        rec = json.loads((yl / "tinker-bench"
                          / f"scores_bench214_{src_arm}.json")
                         .read_text())
        if expected[arm]["yang_schema"]["overall"] != \
                rec["benchmark_only"]:
            errs.append(f"{arm} yang_schema overall "
                        f"{expected[arm]['yang_schema']['overall']} "
                        f"!= recorded {rec['benchmark_only']}")
        rec = json.loads((yl / "skill-tranche" / "baselines"
                          / f"scores_confdev_{src_arm}.json")
                         .read_text())
        if expected[arm]["conflict_order"] != rec["summary"]:
            errs.append(f"{arm} conflict_order summary differs")
        rec = json.loads((yl / "skill-tranche" / "baselines"
                          / f"scores_reqdev_{src_arm}.json")
                         .read_text())
        got = expected[arm]["requirements_reconciliation"]
        for k in ("overall", "by_gold_class", "confusion"):
            if got[k] != rec["summary"][k]:
                errs.append(f"{arm} requirements {k} differs")
        rec = json.loads((yl / "skill-tranche" / "composition_dev"
                          / "baselines"
                          / "scores_compdev_semantic.json")
                         .read_text())
        if expected[arm]["composition"] != \
                rec["arms"][src_arm]["aggregate"]:
            errs.append(f"{arm} composition aggregate differs")
    if errs:
        for e in errs:
            print("CROSS-CHECK FAIL:", e)
        return 1
    print("all cross-checks against recorded scores: PASS")
    (ROOT / "baselines" / "expected_scores.json").write_text(
        json.dumps(expected, indent=1) + "\n")
    print("wrote baselines/expected_scores.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

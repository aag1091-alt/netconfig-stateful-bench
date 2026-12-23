#!/usr/bin/env python3
"""netconfig-stateful-bench — offline scorer / runner.

Fully offline: stdlib only, no network, no API keys. Scores a
generations file against the public cases and reports the six
distinct metric families separately (see scorer/metrics.py and
SPEC.md). Rendering and device readback are unsupported in
v0.3 and are reported as such, never silently dropped.

Generations format: JSONL, one object per case:
  {"id": "<case id>", "generated": "<raw model output>",
   "stopped_cleanly": true}        # stopped_cleanly optional

Usage:
  python3 run_bench.py score --task yang_schema \
      --generations gens.jsonl [--out scores.json]
  python3 run_bench.py score --task all --generations-dir DIR
      # DIR/<task>.jsonl per task
  python3 run_bench.py verify-baselines
      # re-score baselines/generations/{v71,v98} and diff
      # against baselines/expected_scores.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import gzip
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from scorer import composition, conflict, metrics, requirements, yang_schema  # noqa: E402

TASKS = {
    "yang_schema": ("cases/yang_schema/bench.jsonl", yang_schema.score),
    "conflict_order": ("cases/conflict_order/dev.jsonl", conflict.score),
    "requirements_reconciliation": (
        "cases/requirements_reconciliation/dev.jsonl",
        requirements.score),
    "composition": ("cases/composition/dev.jsonl", composition.score),
}

ARMS = ("v71", "v98")


def load_jsonl(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8-sig").splitlines()
            if l.strip()]


def load_gens(p: Path):
    gens = {}
    for r in load_jsonl(p):
        if r["id"] in gens or not isinstance(r["generated"], str):
            raise ValueError("Duplicate ID or non-text generation")
        gens[r["id"]] = r
    return gens


def score_task(task, gens_path, cases_root=HERE, *, legacy=False):
    rel, fn = TASKS[task]
    cases = load_jsonl(cases_root / rel)
    if legacy:
        # Published baselines cover exactly the frozen v0.1 prefix.
        meta = json.loads((cases_root / "cases/MANIFEST.v0.1.json").read_bytes())
        pin = meta["files"][rel.removeprefix("cases/")]
        prefix = gzip.decompress((cases_root / "baselines" / (task+".v01.gz")).read_bytes()).splitlines(keepends=True)
        if hashlib.sha256(b"".join(prefix)).hexdigest() != pin["sha256"]:
            raise ValueError(f"Changed v0.1 cases for {task}")
        cases = [json.loads(line) for line in prefix]
    gens = load_gens(gens_path)
    if not legacy and set(gens) != {r["id"] for r in cases}:
        raise ValueError(f"Generation IDs must exactly match {len(cases)} {task} cases")
    summary, rows = fn(cases, gens)
    return {"task": task, "summary": summary,
            "metrics": metrics.distinct_metrics(task, summary, rows),
            "rows": rows}


def print_report(res):
    s = res["summary"]
    print(f"== {res['task']} ==")
    print("summary:", json.dumps(s, indent=1)[:1200])
    print("distinct metrics:")
    for name, m in res["metrics"].items():
        if m["supported"]:
            print(f"  {name}: {json.dumps(m['value'])}")
        else:
            print(f"  {name}: UNSUPPORTED - {m['note']}")


def cmd_score(args) -> int:
    if args.task == "all":
        results = []
        for task in TASKS:
            gp = Path(args.generations_dir) / f"{task}.jsonl"
            res = score_task(task, gp)
            print_report(res)
            results.append(res)
        if args.out:
            Path(args.out).write_text(
                json.dumps(results, indent=1) + "\n")
        return 0
    res = score_task(args.task, Path(args.generations))
    print_report(res)
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=1) + "\n")
    return 0


def _subset(d, keys):
    return {k: d.get(k) for k in keys}


def compare(task, got, want):
    """Returns list of mismatch strings (empty = match)."""
    errs = []
    if task == "yang_schema":
        for k in ("overall", "by_family", "iv_invalid_node_hit",
                  "formatting"):
            if got.get(k) != want.get(k):
                errs.append(f"{k}: got {got.get(k)} want {want.get(k)}")
    elif task == "conflict_order":
        if got != want:
            errs.append(f"summary differs: got {got} want {want}")
    elif task == "requirements_reconciliation":
        for k in ("overall", "by_gold_class", "confusion"):
            if got.get(k) != want.get(k):
                errs.append(f"{k}: got {got.get(k)} want {want.get(k)}")
    elif task == "composition":
        if got != want:
            errs.append(f"aggregate differs: got {got} want {want}")
    return errs


def cmd_verify(args) -> int:
    print("Historical v0.1 baselines (366 cases)")
    expected = json.loads(
        (HERE / "baselines/expected_scores.json").read_text())
    fail = 0
    for arm in ARMS:
        for task in TASKS:
            gp = (HERE / "baselines" / "generations" / arm
                  / f"{task}.jsonl")
            res = score_task(task, gp, legacy=True)
            errs = compare(task, res["summary"], expected[arm][task])
            status = "PASS" if not errs else "FAIL"
            if errs:
                fail += 1
            print(f"{status} {arm}/{task}")
            for e in errs:
                print(f"     {e}")
    print("baseline verification:",
          "ALL PASS" if fail == 0 else f"{fail} FAILURES")
    return 1 if fail else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("score")
    ps.add_argument("--task", required=True,
                    choices=[*TASKS, "all"])
    ps.add_argument("--generations")
    ps.add_argument("--generations-dir")
    ps.add_argument("--out")
    ps.set_defaults(fn=cmd_score)
    pv = sub.add_parser("verify-baselines")
    pv.set_defaults(fn=cmd_verify)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())

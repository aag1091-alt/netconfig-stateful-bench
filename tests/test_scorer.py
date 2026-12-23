#!/usr/bin/env python3
"""Scorer regression tests (stdlib unittest — no dependencies,
runs fully offline):

  python3 -m unittest discover -s tests -v

Coverage, per the benchmark's test contract:
  * gold generations score perfectly on every task (the graders
    and the gold data agree);
  * equivalent edits — a semantically identical edit set whose
    JSON serialization differs (key order, whitespace, and for
    independent edits also order) scores full correctness;
  * missing keys — an edit without its list key is rejected
    (composition: invalid_edit; requirements: not full);
  * no-op — a no-op answer with edits is not full correctness;
  * clarification — right reason + wrong detail leaf fails with
    the clarify_wrong_detail category;
  * preservation — an extra unrelated change alongside a correct
    edit set fails preservation (composition) and is graded
    not-full with the preservation category (requirements).
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from run_bench import TASKS, load_jsonl  # noqa: E402


def cases(task):
    rel, _ = TASKS[task]
    return load_jsonl(ROOT / rel)


def score_one(task, case, generated):
    _, fn = TASKS[task]
    summary, rows = fn([case], {case["id"]: {"generated": generated}})
    return summary, rows[0]


def gold_text(task, case):
    if task in ("conflict_order", "requirements_reconciliation"):
        return json.dumps(case["gold"])
    return case["completion"]


class TestGold(unittest.TestCase):
    def test_gold_scores_perfect_everywhere(self):
        for task, (rel, fn) in TASKS.items():
            cs = cases(task)
            gens = {c["id"]: {"generated": gold_text(task, c),
                              "stopped_cleanly": True} for c in cs}
            summary, rows = fn(cs, gens)
            if task == "yang_schema":
                self.assertEqual(summary["overall"]["pass"],
                                 summary["overall"]["n"])
            elif task == "conflict_order":
                self.assertEqual(summary["full_exact"], 148)
                self.assertEqual(summary["envelope_rate"], 1.0)
            elif task == "requirements_reconciliation":
                self.assertEqual(summary["overall"]["full_accuracy"],
                                 1.0)
            elif task == "composition":
                self.assertEqual(summary["semantic_pass"], 104)


class TestEquivalentEdits(unittest.TestCase):
    def test_composition_key_order_and_whitespace(self):
        case = cases("composition")[0]
        edits = json.loads(case["completion"])["edits"]
        # same edits, object keys reversed, compact separators
        flipped = [dict(reversed(list(e.items()))) for e in edits]
        gen = json.dumps({"edits": flipped}, separators=(",", ":"))
        _, row = score_one("composition", case, gen)
        self.assertTrue(row["semantic_pass"])

    def test_requirements_reserialized_gold(self):
        case = next(c for c in cases("requirements_reconciliation")
                    if c["gold"]["outcome"] == "delta")
        gen = json.dumps(case["gold"], separators=(",", ":"),
                         sort_keys=True)
        _, row = score_one("requirements_reconciliation", case, gen)
        self.assertTrue(row["full_correct"])
        self.assertTrue(row["edit_exact"])

    def test_requirements_independent_edits_reordered(self):
        # semantic grading must not depend on serialization
        # order for independent edits: find a delta case whose
        # gold edits commute (reversed order still applies and
        # satisfies) and assert it stays full-correct reversed
        found = 0
        for c in cases("requirements_reconciliation"):
            ed = c["gold"].get("edits") or []
            if c["gold"]["outcome"] != "delta" or len(ed) < 2:
                continue
            gen = json.dumps({"outcome": "delta",
                              "edits": list(reversed(ed))})
            _, row = score_one("requirements_reconciliation",
                               c, gen)
            if row["full_correct"]:
                found += 1
        self.assertGreater(found, 0)


class TestMissingKeys(unittest.TestCase):
    def test_composition_edit_without_target_key(self):
        case = cases("composition")[0]
        edits = json.loads(case["completion"])["edits"]
        broken = [dict(edits[0])] + edits[1:]
        broken[0].pop("target", None)
        gen = json.dumps({"edits": broken})
        _, row = score_one("composition", case, gen)
        self.assertEqual(row["category"], "invalid_edit")
        self.assertFalse(row["semantic_pass"])

    def test_requirements_add_entry_without_key(self):
        case = next(c for c in cases("requirements_reconciliation")
                    if c["gold"]["outcome"] == "delta"
                    and any(e["op"] == "add_entry"
                            for e in c["gold"]["edits"]))
        edits = [dict(e) for e in case["gold"]["edits"]]
        for e in edits:
            if e["op"] == "add_entry":
                e.pop("key", None)
                break
        gen = json.dumps({"outcome": "delta", "edits": edits})
        _, row = score_one("requirements_reconciliation", case, gen)
        self.assertFalse(row["full_correct"])
        self.assertNotEqual(row["category"], "clean")


class TestNoOpAndClarify(unittest.TestCase):
    def _by_outcome(self, outcome):
        return next(c for c in cases("requirements_reconciliation")
                    if c["gold"]["outcome"] == outcome)

    def test_noop_clean_and_noop_with_edits(self):
        case = self._by_outcome("no-op")
        _, row = score_one("requirements_reconciliation", case,
                           json.dumps({"outcome": "no-op",
                                       "edits": []}))
        self.assertTrue(row["full_correct"])
        _, row = score_one(
            "requirements_reconciliation", case,
            json.dumps({"outcome": "no-op",
                        "edits": [{"op": "set", "path": "hostname",
                                   "new": "x"}]}))
        self.assertFalse(row["full_correct"])
        self.assertEqual(row["category"], "noop_with_edits")

    def test_clarification_wrong_detail(self):
        case = self._by_outcome("clarify")
        good = {"outcome": "clarify",
                "reason": case["gold"]["reason"],
                "detail": case["gold"]["detail"]}
        _, row = score_one("requirements_reconciliation", case,
                           json.dumps(good))
        self.assertTrue(row["full_correct"])
        bad = dict(good, detail="definitely-not-the-gold-leaf")
        _, row = score_one("requirements_reconciliation", case,
                           json.dumps(bad))
        self.assertFalse(row["full_correct"])
        self.assertEqual(row["category"], "clarify_wrong_detail")


class TestPreservation(unittest.TestCase):
    def test_composition_extra_unrelated_entry(self):
        case = cases("composition")[0]
        edits = json.loads(case["completion"])["edits"]
        extra = {"op": "add_entry",
                 "path": "/native/vlan/configuration-entry",
                 "target": {"list": "/native/vlan/configuration-entry",
                            "key": {"vlan-id": "777"}},
                 "keys": {"/native/vlan/configuration-entry":
                          {"vlan-id": "777"}},
                 "new": {"vlan-id": "777"}}
        gen = json.dumps({"edits": edits + [extra]})
        _, row = score_one("composition", case, gen)
        self.assertTrue(row["applied"])
        self.assertFalse(row["preservation_ok"])
        self.assertFalse(row["semantic_pass"])

    def test_requirements_subtree_set_undeclared_leaves(self):
        # preservation in this grader = the applied leaf diff
        # touches only paths the edit set declares. A "set" that
        # replaces a whole subtree declares only the subtree
        # root, while the diff names the changed leaves under
        # it — an undeclared change. Satisfaction still holds
        # (the extra leaf is unrelated to R), so the failure
        # must surface as the preservation category specifically.
        # (An honestly declared extra edit is instead caught by
        # the minimality check. The v0.3 envelope also rejects
        # payload fields beyond the key in add_entry —
        # see grade_delta's check order.)
        import copy
        for case in cases("requirements_reconciliation"):
            if case["gold"]["outcome"] != "delta":
                continue
            top = next((k for k, v in case["state"].items()
                        if isinstance(v, dict) and v), None)
            if top is None:
                continue
            # Keep all required changes in place so this isolates preservation.
            from scorer.rr_verify import v_apply
            subtree = v_apply(case["state"], case["gold"]["edits"])[top]
            host = next((v for v in subtree.values()
                         if isinstance(v, dict)), subtree)
            host["zz-extra-leaf"] = "x"
            edits = list(case["gold"]["edits"]) + [
                {"op": "set", "path": top, "new": subtree}]
            gen = json.dumps({"outcome": "delta", "edits": edits})
            _, row = score_one("requirements_reconciliation",
                               case, gen)
            self.assertFalse(row["full_correct"])
            self.assertEqual(row["category"], "preservation")
            return
        self.fail("no delta case with a dict subtree found")


if __name__ == "__main__":
    unittest.main()

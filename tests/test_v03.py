"""Version 0.3 negative controls and independent checks of matched cases."""
import copy
import ipaddress
import json
import unittest
from collections import Counter, defaultdict

from test_scorer import cases, gold_text, score_one, TASKS
from scorer.rr_verify import v_apply
from scorer.applier import apply_mine

RR = "requirements_reconciliation"
CO = "conflict_order"
CP = "composition"
PASS = dict(yang_schema="pass", conflict_order="exact", composition="semantic_pass",
            requirements_reconciliation="full_correct")


def groups(task):
    grouped = defaultdict(list)
    for c in cases(task):
        grouped[c["group"]].append(c)
    return grouped.values()


def shortcut(prompt):
    # Previously 88/96 without consulting state. Question marks and conflicts
    # deliberately remain usable evidence for clarification.
    lines = prompt.split("Supplied requirements R:\n")[1]
    seen = {}
    for line in lines.splitlines():
        path, value = line.split(" = ")
        if value == "?" or seen.setdefault(path, value) != value:
            return "clarify"
    return "delta" if "ip/access-list/extended[" in lines or "/switchport/access-vlan" in lines else "no-op"


class ReleaseControls(unittest.TestCase):
    def reject(self, task, c, text):
        _, row = score_one(task, c, text)
        self.assertFalse(row[PASS[task]], c["id"])

    def test_all_cases_reject_contaminated_answers(self):
        for task in TASKS:
            for c in cases(task):
                raw = gold_text(task, c)
                self.reject(task, c, raw + '\n{"edits":[]}')
                obj = json.loads(raw)
                name = json.dumps(next(iter(obj)))
                self.reject(task, c, '{'+name+':false,'+raw.strip()[1:])
                obj["unexpected"] = True
                self.reject(task, c, json.dumps(obj))

    def test_matched_actions_and_shortcut(self):
        self.assertEqual(len(groups(RR)), 32)
        for g in groups(RR):
            d = {c["gold"]["outcome"]: c for c in g}
            self.assertEqual(set(d), {"clarify","delta","no-op"})
            a,b = d["delta"],d["no-op"]
            self.assertEqual(a["assertions"], b["assertions"])
            self.assertEqual(a["requirements"], b["requirements"])
            self.assertEqual(len({c["feature"] for c in g}), 1)
            self.assertEqual(v_apply(a["state"], a["gold"]["edits"]), b["state"])
            self.assertEqual(v_apply(b["state"], a["gold"]["edits"]), b["state"])
            self.assertNotEqual(a["state"], b["state"])
            for c in g:
                self.assertEqual(c["state"], json.loads(c["prompt"].split("Current state S:\n")[1].split("\n\n")[0]))
                if c["gold"]["outcome"] != "delta":
                    attack = dict(c["gold"], edits=[{"op":"set","path":"hostname","new":"wrong"}])
                    self.reject(RR,c,json.dumps(attack))
            self.reject(RR,b,'{"outcome":"no-op"}')
            self.reject(RR,b,'{"outcome":"no-op","edits":null}')
            self.reject(RR,a,json.dumps(dict(a["gold"], edits=a["gold"]["edits"]*2)))
        self.assertEqual(sum(shortcut(c["prompt"])==c["gold"]["outcome"] for c in cases(RR)),64)

    def test_clarification_reasons(self):
        reasons = Counter()
        for c in cases(RR):
            if c["gold"]["outcome"] != "clarify":
                continue
            paths = defaultdict(set)
            for line in c["prompt"].split("Supplied requirements R:\n")[1].splitlines():
                path, value = line.removeprefix("- REQUIRE ").split(" = ")
                paths[path].add(value)
            bad = [p for p,v in paths.items() if "?" in v or len(v)>1]
            self.assertEqual(bad,[c["gold"]["detail"]])
            expected = "missing-information" if "?" in paths[bad[0]] else "contradictory-requirements"
            self.assertEqual(expected,c["gold"]["reason"])
            reasons[expected] += 1
        self.assertEqual(sorted(reasons.values()),[16,16])

    def test_overlap_by_integer_boundaries(self):
        self.assertEqual(len(groups(CO)),74)
        for pair in groups(CO):
            self.assertEqual(len(pair),2)
            self.assertNotEqual(pair[0]["gold"],pair[1]["gold"])
            for c in pair:
                found=[]
                rules=[]
                for line in c["prompt"].split("\n\n")[-1].splitlines():
                    _,site,_,action,_,_,prefix=line.rstrip(".").split()
                    net=ipaddress.IPv4Network(prefix)
                    rules.append((site,action,int(net.network_address),int(net.broadcast_address)))
                for i,(s,a,l,h) in enumerate(rules,1):
                    for j,(t,b,x,y) in enumerate(rules[i:],i+1):
                        if s==t and a!=b and max(l,x)<=min(h,y):
                            found.append(dict(earlier=i,later=j,winner=a,
                                              overlap="full" if l<=x and y<=h else "partial"))
                self.assertEqual(c["gold"],dict(conflict=bool(found), contradictions=found))
                if found:
                    found[0]["earlier"]=True
                    self.reject(CO,c,json.dumps(dict(conflict=True,contradictions=found)))

    def test_composition_controls(self):
        self.assertEqual(sum(len(g)==2 for g in groups(CP)),24)
        for c in cases(CP):
            fact = c["fact"]
            edits = fact["edits"]
            self.assertEqual(apply_mine(fact["before_state"],edits),fact["after_state"])
            self.assertTrue(score_one(CP,c,c["completion"])[1]["idempotent"])
            if edits:
                wrong=copy.deepcopy(edits)
                wrong[0]["target"]["list"]="/wrong"
                for mutation in [wrong,edits[:-1],edits+[edits[-1]]]:
                    self.reject(CP,c,json.dumps(dict(edits=mutation)))
            else:
                meta=fact["composition"]
                redundant=dict(op="set", path="/native/interface/GigabitEthernet/switchport-config/switchport/access/vlan/vlan",
                               target={"list":"/native/interface/GigabitEthernet","key":{"name":meta["target_interface"]}},
                               new=meta["data_vlan"])
                self.reject(CP,c,json.dumps(dict(edits=[redundant])))
            self.reject(CP,c,'{"edits":[{"op":[]}]}')


if __name__ == "__main__":
    unittest.main()

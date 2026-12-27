"""Published Mini v12 500K versus matched lexical rules, using aggregate counts."""
import csv
import hashlib
import io
import json
from urllib.request import urlopen

REV = "d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af"
ROOT = "https://raw.githubusercontent.com/aag1091-alt/netconfig-slm/" + REV + "/mini-tasks/skills-v12/"
PINS = {
    "systems.csv": "1ff3d6f77d6be774682b115e636ab5c779e553350f38727fa12484bc4ac4d6e3",
    "families.csv": "ad804f2d8266dddc43989bf58a44ce7f92665f64e24589b20d68c7964c3341be",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(name):
    with urlopen(ROOT + name, timeout=30) as response:
        raw = response.read()
    require(hashlib.sha256(raw).hexdigest() == PINS[name], name)
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))


def calculate(systems, families):
    model, = [r for r in systems if r["system"] == "12-500K"]
    rules, = [r for r in systems if r["system"] == "lexical"]
    parts = [r for r in families if r["system"] == "12-500K"]
    require(len(parts) == len({r["family"] for r in parts}) == 8, "families")
    for field in ("exact", "pairs", "lex_wins", "lex_losses", "lex_changed"):
        require(sum(int(r[field]) for r in parts) == int(model[field]), field)
    for r in parts:
        family = r["family"]
        wins, losses = int(r["lex_wins"]), int(r["lex_losses"])
        require(int(r["requests"]) == 64 and model[family] == r["exact"], family)
        require(int(model[family]) - wins == int(rules[family]) - losses, family)
        require(wins + losses == int(r["lex_changed"]), family)
    total = sum(int(r["requests"]) for r in parts)
    wins, losses = int(model["lex_wins"]), int(model["lex_losses"])
    both = int(model["exact"]) - wins
    require(both == int(rules["exact"]) - losses, "joint correct")
    neither = total - both - wins - losses
    require(neither == 0 and model["nulls"] == rules["nulls"] == "0", "coverage")

    def stops(row):
        return sum(int(row[k + "_edits"]) for k in ("protect", "cancel", "clarify"))

    require(stops(rules) - stops(model) == wins and
            int(model["missed_edits"]) - int(rules["missed_edits"]) == losses, "edit counts")
    pairs = total // 2
    failed_model = pairs - int(model["pairs"])
    failed_rules = pairs - int(rules["pairs"])
    require(failed_model == losses and failed_rules == wins, "pair margins")
    # Inclusion-exclusion bounds on pairs that both systems failed.
    lower = max(0, failed_model + failed_rules - pairs)
    upper = min(failed_model, failed_rules)
    possibilities = [
        dict(both_fail=k, both_pass=pairs - failed_model - failed_rules + k,
             only_500K=failed_rules - k, only_lexical=failed_model - k)
        for k in range(lower, upper + 1)
    ]
    return dict(revision=REV, evidence="published aggregates only",
                drafts=dict(both=both, only_500K=wins, only_lexical=losses, neither=neither),
                pairs_improved=[failed_rules - upper, failed_rules - lower],
                pairs_regressed=[failed_model - upper, failed_model - lower],
                pair_possibilities_from_counts=possibilities)


if __name__ == "__main__":
    print(json.dumps(calculate(rows("systems.csv"), rows("families.csv")), indent=2))

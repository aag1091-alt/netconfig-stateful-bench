"""Synthetic scorer controls. No external bindings, producers or data files."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge import h, pack, parse, render, score


def require(ok):
    if not ok:
        raise RuntimeError("unexpected judge outcome")


path = "/devices/A/interfaces/E/data"
roster = [
    dict(id="a", task="drift", instruction="Identify managed differences.",
         input=dict(state={"devices": {"A": {"interfaces": {"E": {"data": 130}}}}},
                    intent={path: 181})),
    dict(id="b", task="troubleshoot", instruction="Assess the path.",
         input=dict(observed={"uplink_carrier": False})),
]
gold = {
    "a": dict(status="drift", patch=[dict(op="replace", path=path, value=181)]),
    "b": dict(status="blocked", blockers=["uplink_carrier"], missing=[]),
}
texts = [
    '{"patch":[{"path":"/devices/A/interfaces/E/data","value":181,"op":"replace"}],"status":"drift"}',
    '{"blockers":["uplink_carrier"],"missing":[],"status":"blocked"}',
]


def exercise(arm):
    build = h(("fictional-" + arm).encode())
    out = []
    for row, text in zip(roster, texts, strict=True):
        prompt = render(row, arm)
        require((row["instruction"] in prompt) == (arm == "ink"))
        if arm == "mini":
            text = pack(dict(review_required=True, draft=parse(text)))
        out.append(dict(id=row["id"], arm=arm, build=build, request=h(pack(row).encode()),
                        prompt=h(prompt.encode()), raw=text))

    def test(rows, seal=None):
        return score(roster, gold, rows, arm, build, seal or h(pack(rows).encode()))

    def edit(**kwargs):
        return [dict(out[0], **kwargs), out[1]]

    require(test(out) == dict(total=2, correct=2, missing=0, invalid=0, wrong=0, complete=True))
    counts = dict(missing=0, invalid=0, wrong=0, rejected=0)
    for rows in (out[:1], []):
        result = test(rows)
        require(result["total"] == 2 and result["missing"] == 2 - len(rows) and not result["complete"])
        counts["missing"] += 1
    for raw in ("{", "null", '{"x":0,"x":1}', "NaN", "[]"):
        result = test(edit(raw=raw))
        require(result["invalid"] == 1 and not result["complete"])
        counts["invalid"] += 1
    original = out[0]["raw"]
    for raw in (out[1]["raw"], original.replace("181", "182"), original.replace("181", "true"),
                original.replace('"replace"', '"add"')):
        result = test(edit(raw=raw))
        require(result["correct"] == result["wrong"] == 1 and result["complete"])
        counts["wrong"] += 1
    for rows, seal in ((out + out[:1], None), (edit(id="outside"), None),
                       (edit(build="other"), None), (edit(prompt="other"), None),
                       (edit(request="other"), None), (edit(arm="other"), None),
                       (edit(raw=out[1]["raw"]), h(pack(out).encode()))):
        try:
            test(rows, seal)
        except ValueError:
            counts["rejected"] += 1
        else:
            raise RuntimeError("unexpected acceptance")
    require(sum(counts.values()) == 18)
    return counts


if __name__ == "__main__":
    print(pack({arm: exercise(arm) for arm in ("ink", "mini")}))

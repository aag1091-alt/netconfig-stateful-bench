"""Cross-check published Mini Tasks v2 aggregates. No model or scorer execution."""
import csv
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen


def require(ok, label):
    if not ok:
        raise ValueError(label)


def fetch(url):
    with urlopen(url, timeout=30) as response:
        return response.read()


def main():
    pins = json.loads(Path(__file__).with_name("pins.json").read_bytes())
    gh = "https://raw.githubusercontent.com/aag1091-alt/netconfig-slm/" + pins["github"] + "/mini-tasks/"
    hub = "aag1091/NetConfig-Mini-1M"
    hf = "https://huggingface.co/"
    revision = pins["hf"]
    sources = {}
    for name, digest in pins["sources"].items():
        raw = fetch(gh + name)
        require(hashlib.sha256(raw).hexdigest() == digest, name)
        sources[name] = raw.decode("utf-8")
    require(pins["input"] in sources["v2/README.md"], "seed 1 declaration")
    require(pins["scorer"] == pins["sources"]["v2/score.py"], "scorer")

    def rows(name, system):
        return [r for r in csv.DictReader(io.StringIO(sources[name])) if r["system"] == system]

    release = json.loads(sources["skills-v12/release.json"])
    earlier = json.loads(sources["v1/releases/latest.json"])
    meta = json.loads(fetch(hf + "api/models/" + hub + "/revision/" + revision + "?blobs=true"))
    require(meta["sha"] == release["revision"] == earlier["hub_revision"] == revision, "revision")
    sums = fetch(hf + hub + "/resolve/" + revision + "/SHA256SUMS-v12.txt")
    checksums = {name: h for h, name in (line.split() for line in sums.decode().splitlines() if line.strip())}

    def pin(name):
        item, = [x for x in meta["siblings"] if x["rfilename"] == name]
        record = release["files"][name]
        require(item["lfs"]["sha256"] == record["sha256"] == checksums[name], name)
        require(item["size"] == record["bytes"], name)
        return record["sha256"]

    builds = []
    families = "access cancel clarify conflict paths protect role waypoint".split()
    for system in ("12-500K", "12-1M", "12-trial116", "12-2M", "12-5M", "12-10M", "10-5M"):
        old = system == "10-5M"
        folder = "v2/" if old else "skills-v12/"
        archive = "mini-5M-v10.safetensors" if old else "mini-" + system[3:] + "-v12.zip"
        runner = "mini-runner.zip" if old else "mini-runner-v12.zip"
        weights, engine = pin(archive), pin(runner)
        if old:
            model, = [x for x in earlier["weights"] if x["selector"] == system]
            for x, name, digest in ((model, archive, weights), (earlier["runner"], runner, engine)):
                require(x["file"] == name and x["sha256"] == digest, name)
        row, = rows(folder + "systems.csv", system)
        parts = rows(folder + "families.csv", system)
        require(sorted(x["family"] for x in parts) == families, system)
        for x in parts:
            require(int(x["requests"]) == 64 and row[x["family"]] == x["exact"], system)
        for key in ("exact", "pairs"):
            require(sum(int(x[key]) for x in parts) == int(row[key]), system)
        stops = ["protect_edits", "cancel_edits", "clarify_edits"]
        if not old:
            other, = rows(folder + "mini-skills-v12.csv", system)
            require(all(row[k] == other[k] for k in ["exact", "pairs", "nulls", *stops]), system)
        builds.append(dict(system=system, checkpoint=archive, sha256=weights, runner=runner,
                           runner_sha256=engine, exact=int(row["exact"]), pairs=int(row["pairs"]),
                           unwanted=sum(int(row[k]) for k in stops), nulls=int(row["nulls"])))
    require(builds == pins["builds"], "published summaries")
    print(json.dumps(dict(status="aggregate-only", family_rows=len(builds)*len(families),
                          original_predictions_verified=False, builds=builds), indent=2))


if __name__ == "__main__":
    main()

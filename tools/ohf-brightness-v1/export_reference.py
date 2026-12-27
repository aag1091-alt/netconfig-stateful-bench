"""Export public scorer diagnostics only. Run from the unpacked v1.0.0 directory."""
import hashlib
import json
from pathlib import Path
import runpy
import sys


def checked(name, digest):
    data = Path(name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"Unexpected {name} digest")
    return data


checked("explicit.py", "f58910ff59cde05a02ccdba6afc81c6952c442416233a608c744a2dbe6cba9d6")
requests = checked("requests.jsonl", "4edbec7a13e76f97a4ac336933ca1846aebf150f376b50b72b167b9ba1a58f31")
ids = [json.loads(line)["id"] for line in requests.splitlines()]
out = Path.cwd() / "diagnostics"
if out.exists():
    raise SystemExit("Use a fresh directory without diagnostics")

# Only this pinned self-test exposes ref and blob in its module namespace.
sys.argv = ["explicit.py", "selftest"]
suite = runpy.run_path("explicit.py", run_name="__main__")
rows = suite["ref"]
if len(set(ids)) != 47 or len(rows) != 47 or {r["id"] for r in rows} != set(ids):
    raise SystemExit("Reference coverage mismatch")

out.mkdir()
for name, records in {
    "reference": rows,
    "abstain": [{"id": key, "status": "unsupported"} for key in ids],
    "missing": rows[:-1],
}.items():
    with (out / f"{name}.jsonl").open("xb") as stream:
        stream.write(suite["blob"](records))

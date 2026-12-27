"""Synthetic metadata only. Exercise the command line without importing a model."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
profile = root / "example.json"
raw = profile.read_bytes()
pin = hashlib.sha256(raw).hexdigest()
p = json.loads(raw)
record = {k: p[k] for k in ("artifact", "step", "tokens", "reference", "format", "renderer", "families")}
record.update(run=p["fit"], test_only=False)
for k in ("adapter", "final_receipt", "base", "tokenizer", "decoder", "candidate_reload",
          "reference_reload", "candidate_format_evidence", "reference_format_evidence"):
    record[k] = hashlib.sha256(("invented/" + k).encode()).hexdigest()
mutations = [
    ("run", p["smoke"]), ("adapter", p["blocked_adapter"]), ("adapter", p["reference"]),
    ("step", p["step"] - 1), ("artifact", "intermediate.bin"), ("format", "other"),
    ("format", p["training_format"]), ("test_only", True), ("test_only", 0),
    ("renderer", "other"), ("families", ["alpha"]), ("tokens", "bad"),
    ("reference", record["adapter"]),
]


def check(row, fields):
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "candidate.json"
        candidate.write_text(json.dumps(row), encoding="utf-8")
        command = [sys.executable, "-I", "-S", "-B", str(root / "gate.py"), str(profile), pin, str(candidate)]
        proc = subprocess.run(command, cwd=tmp, capture_output=True, timeout=10)
        out = json.loads(proc.stdout)
        if (proc.returncode != 2 or proc.stderr or out["status"] != "HOLD"
                or out["fields"] != fields or len(out["reasons"]) != 2):
            raise RuntimeError(fields)


check(record, [])
for key, value in mutations:
    check(dict(record, **{key: value}), [key])
for key in record:
    check({k: v for k, v in record.items() if k != key}, [key])
print(json.dumps(dict(complete_held=1, mutations=len(mutations), omissions=len(record))))

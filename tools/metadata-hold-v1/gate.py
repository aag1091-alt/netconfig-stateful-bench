"""Offline metadata triage. No evidence is sufficient for automatic admission."""
import hashlib
import json
import re
import sys
from pathlib import Path

DIGESTS = ("adapter", "final_receipt", "base", "tokenizer", "decoder",
           "candidate_reload", "reference_reload", "candidate_format_evidence",
           "reference_format_evidence")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def invalid(_):
    raise ValueError("invalid number")


def decode(raw):
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid)
    if type(obj) is not dict:
        raise ValueError("object required")
    return obj


def is_pin(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def validate_profile(p):
    names = "fit smoke artifact step tokens reference blocked_adapter format training_format renderer families"
    if set(p) != set(names.split()):
        raise ValueError("profile fields")
    for key in ("fit", "smoke", "artifact", "format", "training_format", "renderer"):
        if type(p[key]) is not str or not p[key].strip():
            raise ValueError(key)
    if p["fit"] == p["smoke"] or type(p["step"]) is not int or p["step"] < 1:
        raise ValueError("run identity")
    for key in ("tokens", "reference", "blocked_adapter"):
        if not is_pin(p[key]):
            raise ValueError(key)
    families = p["families"]
    if not (type(families) is list and families and
            all(type(k) is str and k.strip() for k in families) and len(set(families)) == len(families)):
        raise ValueError("families")


def review(p, record):
    validate_profile(p)
    expected = {k: p[k] for k in ("artifact", "step", "tokens", "reference",
                                   "format", "renderer", "families")}
    expected.update(run=p["fit"], test_only=False)
    errors = [k for k, v in expected.items() if type(record.get(k)) is not type(v) or record[k] != v]
    errors.extend(k for k in DIGESTS if not is_pin(record.get(k)))
    if record.get("adapter") in (p["blocked_adapter"], p["reference"]):
        errors.append("adapter")
    if set(record) - set(expected) - set(DIGESTS):
        errors.append("extra fields")
    reasons = ["Independent final export, reload and decoder review required"]
    if p["training_format"] != p["format"]:
        reasons.append("Input and output compatibility unverified")
    return dict(status="HOLD", fields=errors, reasons=reasons)


if __name__ == "__main__":
    try:
        _, profile, expected_hash, candidate = sys.argv
        raw = Path(profile).read_bytes()
        if digest(raw) != expected_hash:
            raise ValueError("profile digest")
        report = review(decode(raw), decode(Path(candidate).read_bytes()))
    except (ValueError, OSError, RecursionError, OverflowError):
        report = dict(status="HOLD", reasons=["Missing, invalid or unpinned metadata"])
    print(json.dumps(report, sort_keys=True))
    sys.exit(2)

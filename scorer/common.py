#!/usr/bin/env python3
"""Shared text/JSON helpers for the scorers.

Original helpers ported from the NetConfig SLM project's bench scorer
(yang-learn/score_bench.py in github.com/aag1091-alt/netconfig-slm).
Project-authored, Apache-2.0.
"""
from __future__ import annotations

import json


def extract_json(text):
    """First balanced {...} object in text, parsed; None if no
    complete object. String-aware brace scan."""
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


def lead_verdict(gen):
    g = gen.lstrip()
    if g.startswith("Valid"):
        return "valid"
    if g.startswith("Invalid"):
        return "invalid"
    if g.startswith("Yes"):
        return "Yes"
    if g.startswith("No"):
        return "No"
    return None


def strict_object(text):
    """Parse one object. Reject duplicate members at any depth and nonfinite numbers."""
    import math

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate key")
        return obj

    def finite(value):
        x = float(value)
        if not math.isfinite(x):
            raise ValueError("nonfinite")
        return x

    try:
        obj = json.loads(text, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)
        if isinstance(obj, dict):
            json.dumps(obj, allow_nan=False, ensure_ascii=False).encode("utf8")
            return obj
    except (ValueError, TypeError, RecursionError, OverflowError):
        pass
    return None


def same(a, b):
    """Type-sensitive equality, including true versus 1 and integers versus floats."""
    try:
        return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    except (TypeError, RecursionError, ValueError):
        return False

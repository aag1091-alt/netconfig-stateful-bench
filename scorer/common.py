#!/usr/bin/env python3
"""Shared text/JSON helpers for the scorers.

Ported verbatim from the NetConfig SLM project's bench scorer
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

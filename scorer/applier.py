#!/usr/bin/env python3
"""Deterministic edit applier and leaf differ for IOS XE native
state trees.

Ported verbatim (the applier/differ section) from the NetConfig
SLM project's independent verifier, yang-learn/verify_v98.py in
github.com/aag1091-alt/netconfig-slm — the applier that the
project's composition scoring has always used. It shares no code
with any case generator. Project-authored, Apache-2.0.
"""
from __future__ import annotations

import json
from copy import deepcopy

ROOT_KEY = "Cisco-IOS-XE-native:native"
SW = "Cisco-IOS-XE-switch"


def find_key(node, seg, parent_key=None):
    if seg in node:
        return seg
    hits = [k for k in node if k.rsplit(":", 1)[-1] == seg]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        if parent_key and ":" in parent_key:
            return parent_key.split(":")[0] + ":" + seg
        prefs = {k.split(":")[0] for k in node if ":" in k}
        if len(prefs) == 1:
            return f"{prefs.pop()}:{seg}"
    raise KeyError(f"cannot resolve {seg!r} among {sorted(node)}")


def apply_mine(state, edits, *, ensure=False):
    st = deepcopy(state)
    root = st[ROOT_KEY]
    for e in edits:
        segs = [s for s in e["path"].split("/") if s][1:]
        if e["op"] == "add_entry":
            node, pk = root, None
            for seg in segs[:-1]:
                k = find_key(node, seg, pk)
                node, pk = node[k], k
            lk = find_key(node, segs[-1], pk)
            if ensure and e["new"] in node.get(lk, []):
                continue
            node.setdefault(lk, []).append(deepcopy(e["new"]))
            continue
        key = e["target"]["key"]
        node, pk = root, None
        for seg in segs[:-1]:
            if isinstance(node, list):
                node = next(x for x in node
                            if all(x.get(k) == v
                                   for k, v in key.items()))
            k = find_key(node, seg, pk)
            node = node.setdefault(k, {})
            pk = k
        if isinstance(node, list):
            node = next(x for x in node
                        if all(x.get(k) == v for k, v in key.items()))
        node[find_key(node, segs[-1], pk)] = deepcopy(e["new"])
    return st


def flatten_mine(state):
    out = {}
    stack = [(state, "")]
    while stack:
        node, prefix = stack.pop()
        if isinstance(node, dict):
            if not node:
                out[prefix] = {}
                continue
            for k in sorted(node, reverse=True):
                stack.append((node[k],
                              f"{prefix}/{k}" if prefix else k))
        elif isinstance(node, list):
            for i in range(len(node) - 1, -1, -1):
                elem = node[i]
                tag = i
                if isinstance(elem, dict):
                    for kk in ("name", "vlan-id"):
                        if kk in elem and not isinstance(
                                elem[kk], (dict, list)):
                            tag = elem[kk]
                            break
                stack.append((elem, f"{prefix}[{tag}]"))
        else:
            out[prefix] = node
    return out


def diff_mine(before, after):
    b, a = flatten_mine(before), flatten_mine(after)
    return (
        sorted((p, json.dumps(a[p], sort_keys=True))
               for p in a if p not in b),
        sorted((p, json.dumps(b[p], sort_keys=True))
               for p in b if p not in a),
        sorted((p, json.dumps(b[p], sort_keys=True),
                json.dumps(a[p], sort_keys=True))
               for p in a if p in b and a[p] != b[p]))


def intended_mine(edits, target):
    gi = (f"{ROOT_KEY}/interface/GigabitEthernet[{target}]"
          f"/switchport-config/switchport")
    added, modified = [], []
    for e in edits:
        if e["op"] == "add_entry":
            v = e["new"]["vlan-id"]
            added.append((f"{ROOT_KEY}/vlan/Cisco-IOS-XE-vlan:"
                          f"configuration-entry[{v}]/vlan-id",
                          json.dumps(v)))
        else:
            seg = ("access" if e["path"].endswith(
                "/access/vlan/vlan") else "voice")
            p = f"{gi}/{SW}:{seg}/{SW}:vlan/{SW}:vlan"
            if e["old"] is None:
                added.append((p, json.dumps(e["new"])))
            else:
                modified.append((p, json.dumps(e["old"]),
                                 json.dumps(e["new"])))
    return sorted(added), [], sorted(modified)

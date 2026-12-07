#!/usr/bin/env python3
"""Independent state/requirements checker functions for the
requirements_reconciliation task.

Extracted verbatim (functions only) from the NetConfig SLM
project's checker 2 — yang-learn/skill-tranche/
requirements_reconciliation/verify_batch.py in
github.com/aag1091-alt/netconfig-slm — minus its batch-driver,
prompt-parsing, and split-discipline code, which belong to case
generation, not scoring. The scoring path uses exactly:
KEYMAP, v_flatten, v_assertions, satisfies, v_apply.
Project-authored, Apache-2.0.
"""
from __future__ import annotations

import ipaddress
import json
import re

KEYMAP = {"GigabitEthernet": ["name"], "TenGigabitEthernet": ["name"],
          "configuration-entry": ["vlan-id"], "route": ["prefix", "mask"],
          "extended": ["name"], "rule": ["seq"]}
LEAF_LISTS = {"servers", "name-servers"}

REQUEST = {
    ("RT-A", "RB-F1"): "Give {ifname} the IPv4 addressing "
                       "from the requirements.",
    ("RT-B", "RB-F1"): "Configure the IPv4 address on "
                       "{ifname} exactly as the requirements "
                       "specify.",
    ("RT-A", "RB-F2"): "Set up {ifname} as an access port, "
                       "following the requirements.",
    ("RT-B", "RB-F2"): "Make {ifname} an access port for its "
                       "desk, per the requirements.",
    ("RT-A", "RB-F3"): "Put in the static route the "
                       "requirements describe.",
    ("RT-B", "RB-F3"): "Set up the static routing called for "
                       "in the requirements.",
    ("RT-A", "RB-F4"): "Bring {ifname} into OSPF as the "
                       "requirements describe.",
    ("RT-B", "RB-F4"): "Configure OSPF on {ifname} following "
                       "the requirements.",
    ("RT-C", "RB-F5"): "Apply the access-list requirements "
                       "to the {acl} access list.",
    ("RT-C", "RB-F2"): "Fix {ifname} so its switchport setup "
                       "matches the requirements.",
    ("RT-D", "RB-F6"): "Set the time and name resolution "
                       "servers as the requirements specify.",
    ("RT-D", "RB-F2"): "Set up {ifname} as an access port "
                       "for the standard data VLAN, following "
                       "the requirements.",
}


def request_re(fam, feature):
    t = REQUEST[(fam, feature)]
    pat = re.escape(t).replace(r"\{ifname\}", r"(?P<ifname>.+?)") \
                      .replace(r"\{acl\}", r"(?P<acl>.+?)")
    return re.compile("^" + pat + "$")


# ---------------------------------------------------------------- flatten (v2)
def v_flatten(state):
    facts = {}

    def walk(node, prefix):
        if isinstance(node, dict):
            for k, v in node.items():
                p = f"{prefix}/{k}" if prefix else k
                if isinstance(v, list) and v and \
                        isinstance(v[0], dict) and k in KEYMAP:
                    for entry in v:
                        ks = ",".join(str(entry[f]) for f in KEYMAP[k])
                        ep = f"{p}[{ks}]"
                        facts[ep] = True
                        walk({kk: vv for kk, vv in entry.items()
                              if kk not in KEYMAP[k]}, ep)
                elif isinstance(v, list) and k in LEAF_LISTS:
                    facts[p] = sorted(v)
                else:
                    walk(v, p)
        else:
            facts[prefix] = node

    walk(state, "")
    return facts


# ---------------------------------------------------------------- assertions (v2)
def v_assertions(req):
    """Per-feature, hand-written. Returns (pairs, entries,
    missing): pairs = [(path, value)], entries = {entry_path:
    (list_path, key)}, missing = [path]."""
    f = req["feature"]
    pairs, entries, missing = [], {}, []
    if f in ("RB-F1", "RB-F2", "RB-F4"):
        it = req["itype"]
        base = f"interface/{it}[{req['interface']}]"
        entries[base] = (f"interface/{it}", {"name": req["interface"]})
        if f == "RB-F1":
            pairs.append((base + "/ip-address", req["address"]))
            if req["mask"] is None:
                missing.append(base + "/ip-mask")
            else:
                pairs.append((base + "/ip-mask", req["mask"]))
        elif f == "RB-F2":
            pairs.append((base + "/switchport/mode", "access"))
            if req["vlan"] is None:
                missing.append(base + "/switchport/access-vlan")
            else:
                pairs.append((base + "/switchport/access-vlan",
                              req["vlan"]))
                vep = f"vlan/configuration-entry[{req['vlan']}]"
                entries[vep] = ("vlan/configuration-entry",
                                {"vlan-id": req["vlan"]})
        else:
            pairs.append((base + "/ospf/process-id", req["process"]))
            if req["area"] is None:
                missing.append(base + "/ospf/area")
            else:
                pairs.append((base + "/ospf/area", req["area"]))
    elif f == "RB-F3":
        ep = f"ip/route[{req['prefix']},{req['mask']}]"
        entries[ep] = ("ip/route", {"prefix": req["prefix"],
                                    "mask": req["mask"]})
        if req["next_hop"] is None:
            missing.append(ep + "/next-hop")
        else:
            pairs.append((ep + "/next-hop", req["next_hop"]))
    elif f == "RB-F5":
        aep = f"ip/access-list/extended[{req['acl']}]"
        entries[aep] = ("ip/access-list/extended", {"name": req["acl"]})
        for r in req["rules"]:
            rep = f"{aep}/rule[{r['seq']}]"
            entries[rep] = (f"{aep}/rule", {"seq": r["seq"]})
            pairs += [(rep + "/action", r["action"]),
                      (rep + "/source", r["source"]),
                      (rep + "/destination", r["destination"])]
    elif f == "RB-F6":
        if "ntp" in req:
            if req["ntp"] is None:
                missing.append("ntp/servers")
            else:
                pairs.append(("ntp/servers", sorted(req["ntp"])))
        if "dns" in req:
            if req["dns"] is None:
                missing.append("ip/name-servers")
            else:
                pairs.append(("ip/name-servers", sorted(req["dns"])))
    return pairs, entries, missing


# ---------------------------------------------------------------- predicates (v2)
def _find(lst, **kw):
    for e in lst or []:
        if all(e.get(k) == v for k, v in kw.items()):
            return e
    return None


def satisfies(state, req):
    """Hand-written per-feature satisfaction over nested state."""
    f = req["feature"]
    if f in ("RB-F1", "RB-F2", "RB-F4"):
        e = _find(state.get("interface", {}).get(req["itype"], []),
                  name=req["interface"])
        if e is None:
            return False
        if f == "RB-F1":
            return e.get("ip-address") == req["address"] and \
                e.get("ip-mask") == req["mask"]
        if f == "RB-F2":
            sw = e.get("switchport", {})
            vlan_ok = _find(state.get("vlan", {})
                            .get("configuration-entry", []),
                            **{"vlan-id": req["vlan"]}) is not None
            return sw.get("mode") == "access" and \
                sw.get("access-vlan") == req["vlan"] and vlan_ok
        o = e.get("ospf", {})
        return o.get("process-id") == req["process"] and \
            o.get("area") == req["area"]
    if f == "RB-F3":
        e = _find(state.get("ip", {}).get("route", []),
                  prefix=req["prefix"], mask=req["mask"])
        return e is not None and e.get("next-hop") == req["next_hop"]
    if f == "RB-F5":
        a = _find(state.get("ip", {}).get("access-list", {})
                  .get("extended", []), name=req["acl"])
        if a is None:
            return False
        for r in req["rules"]:
            e = _find(a.get("rule", []), seq=r["seq"])
            if e is None or e.get("action") != r["action"] or \
                    e.get("source") != r["source"] or \
                    e.get("destination") != r["destination"]:
                return False
        return True
    if f == "RB-F6":
        ok = True
        if req.get("ntp") is not None:
            ok = ok and sorted(state.get("ntp", {})
                               .get("servers", [])) == sorted(req["ntp"])
        if req.get("dns") is not None:
            ok = ok and sorted(state.get("ip", {})
                               .get("name-servers", [])) == sorted(req["dns"])
        return ok
    raise ValueError(f)


# ---------------------------------------------------------------- applier (v2)
def _segments(path):
    segs, depth, cur = [], 0, ""
    for ch in path:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "/" and depth == 0:
            segs.append(cur)
            cur = ""
        else:
            cur += ch
    segs.append(cur)
    return segs


def _parse_seg(seg):
    m = re.match(r"^([^\[]+)(?:\[(.*)\])?$", seg)
    name, keystr = m.group(1), m.group(2)
    if keystr is None:
        return name, None
    vals = keystr.split(",")
    key = {}
    for fname, raw in zip(KEYMAP[name], vals):
        key[fname] = int(raw) if raw.lstrip("-").isdigit() else raw
    return name, key


def _nav(state, segs, create=False):
    node = state
    for seg in segs:
        name, key = _parse_seg(seg)
        if key is None:
            if create and name not in node:
                node[name] = {}
            node = node[name]
        else:
            lst = node.setdefault(name, []) if create else node[name]
            e = _find(lst, **key)
            if e is None:
                raise KeyError(seg)
            node = e
    return node


def v_apply(state, edits):
    import copy
    S = copy.deepcopy(state)
    for e in edits:
        if e["op"] == "add_entry":
            segs = _segments(e["path"])
            parent = _nav(S, segs[:-1], create=True)
            name, _ = _parse_seg(segs[-1])
            lst = parent.setdefault(name, [])
            if _find(lst, **e["key"]) is None:
                lst.append(dict(e["key"]))
        else:
            segs = _segments(e["path"])
            parent = _nav(S, segs[:-1], create=True)
            name, key = _parse_seg(segs[-1])
            assert key is None
            parent[name] = e["new"]
    return S


# ---------------------------------------------------------------- prompt parse

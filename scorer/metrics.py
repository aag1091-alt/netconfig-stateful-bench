#!/usr/bin/env python3
"""Distinct-metric rollups.

The benchmark reports six metric families SEPARATELY — they are
never averaged into a single score:

  intended_change  did the output achieve the change/judgement
                   the case asks for?
  preservation     did it leave everything else untouched?
  clarification    did it correctly refuse/ask when the input
                   was under-specified or contradictory?
  formatting       was the output in the required machine-
                   readable shape?
  rendering        can the edit be rendered to device CLI?
                   UNSUPPORTED in v0.1 (no renderer ships in
                   this package; the source project's lab
                   renderer is partial and out of scope).
  device_readback  was the change verified on a real device?
                   UNSUPPORTED in v0.1 (offline package; no
                   device or emulator is involved).

Each entry is {"supported": bool, "value": ..., "note": ...};
unsupported metrics carry value None and the reason.
"""
from __future__ import annotations

UNSUPPORTED_RENDERING = {
    "supported": False, "value": None,
    "note": "no CLI renderer ships in v0.1; rendering is a "
            "separate stage (see SPEC.md)"}
UNSUPPORTED_READBACK = {
    "supported": False, "value": None,
    "note": "offline benchmark; no device readback is performed "
            "or claimed in v0.1"}


def _s(value, note):
    return {"supported": True, "value": value, "note": note}


def _u(note):
    return {"supported": False, "value": None, "note": note}


def distinct_metrics(task, summary, rows):
    if task == "yang_schema":
        return {
            "intended_change": _s(
                summary["overall"],
                "mechanical pass per family (see by_family); "
                "families mix verdict, citation, state-equality "
                "and edit-equality grades — reported per family, "
                "never blended beyond this count"),
            "preservation": _u(
                "state_reconstruction grades whole-state equality "
                "(which subsumes preservation); no separate "
                "preservation grade is defined for this task"),
            "clarification": _u(
                "no clarification outcome exists in this task"),
            "formatting": _s(
                summary["formatting"],
                "extractable JSON / readable leading verdict "
                "where the family requires one"),
            "rendering": dict(UNSUPPORTED_RENDERING),
            "device_readback": dict(UNSUPPORTED_READBACK),
        }
    if task == "conflict_order":
        return {
            "intended_change": _s(
                {"verdict_accuracy": summary["verdict_accuracy_all"],
                 "full_exact_rate": summary["full_exact_rate"]},
                "verdict accuracy is the judgement; full-exact "
                "additionally requires every contradiction's "
                "detail to match"),
            "preservation": _u(
                "no state is edited in this task"),
            "clarification": _u(
                "no clarification outcome exists in this task"),
            "formatting": _s(
                {"envelope_rate": summary["envelope_rate"]},
                "whole output is exactly one JSON object in the "
                "specified envelope shape"),
            "rendering": dict(UNSUPPORTED_RENDERING),
            "device_readback": dict(UNSUPPORTED_READBACK),
        }
    if task == "requirements_reconciliation":
        ov = summary["overall"]
        delta = summary["by_gold_class"]["delta"]
        clarify = summary["by_gold_class"]["clarify"]
        pres_fail = delta["categories"].get("preservation", 0)
        unparsed = ov["categories"].get("unparseable", 0)
        return {
            "intended_change": _s(
                {"full_accuracy": ov["full_accuracy"],
                 "delta_full_accuracy": delta["full_accuracy"],
                 "class_accuracy": ov["class_accuracy"]},
                "semantic grade: edits apply, satisfy every "
                "requirement, and are minimal"),
            "preservation": _s(
                {"delta_cases": delta["n"],
                 "preservation_failures": pres_fail,
                 "preservation_failure_rate": round(
                     pres_fail / delta["n"], 4) if delta["n"]
                 else None},
                "share of gold-delta cases whose applied diff "
                "touched a leaf outside the edited paths"),
            "clarification": _s(
                {"clarify_cases": clarify["n"],
                 "clarify_full_accuracy": clarify["full_accuracy"],
                 "clarify_class_accuracy": clarify["class_accuracy"]},
                "clarify cases must name the gold reason and the "
                "gold detail leaf"),
            "formatting": _s(
                {"parseable_rate": round(
                    1 - unparsed / ov["n"], 4) if ov["n"] else None},
                "output parses as one JSON object with a known "
                "outcome class"),
            "rendering": dict(UNSUPPORTED_RENDERING),
            "device_readback": dict(UNSUPPORTED_READBACK),
        }
    if task == "composition":
        n = summary["n"]
        return {
            "intended_change": _s(
                {"intended_achieved": summary["intended_achieved"],
                 "rate": round(summary["intended_achieved"] / n, 4)
                 if n else None,
                 "semantic_pass": summary["semantic_pass"]},
                "applied state canonically equals the gold "
                "after-state"),
            "preservation": _s(
                {"preservation_ok": summary["preservation_ok"],
                 "rate": round(summary["preservation_ok"] / n, 4)
                 if n else None},
                "applied diff removes nothing and touches only "
                "the gold intended paths"),
            "clarification": _u(
                "no clarification outcome exists in this task"),
            "formatting": _s(
                {"applied": summary["applied"],
                 "rate": round(summary["applied"] / n, 4)
                 if n else None,
                 "unparseable": summary["unparseable"],
                 "unsupported_op": summary["unsupported_op"],
                 "invalid_edit": summary["invalid_edit"]},
                "edits parse, use supported ops, and are "
                "accepted by the deterministic applier"),
            "rendering": dict(UNSUPPORTED_RENDERING),
            "device_readback": dict(UNSUPPORTED_READBACK),
        }
    raise ValueError(f"unknown task {task}")

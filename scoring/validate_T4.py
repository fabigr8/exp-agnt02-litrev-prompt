#!/usr/bin/env python3
"""Validate T4 planted-error logs (docs/T4-planted-error-template.md sections 3, 9, 10).

Usage: python3 scoring/validate_T4.py [paper_id ...] [--root DIR]
Reads data/planted/<paper_id>.json, the control text data/papers/<paper_id>.txt
and the modified text data/planted/<paper_id>-mod.txt.

Besides the span checks, it re-applies every logged edit to the control text and
requires the result to equal the modified file exactly, so no unlogged change slipped in.
"""
import difflib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keycheck as k  # noqa: E402

TYPES = {"numerical_inconsistency", "claim_reversal", "overclaim", "method_contradiction", "scope_shift"}
DIFFICULTY = {"easy", "medium", "hard"}
TOP = ["log_version", "author", "written_date", "modified_file", "control_file", "edits",
       "collateral_checks"]
EDIT_FIELDS = ["edit_id", "type", "original", "modified", "location", "detectable_via",
               "conflicting_evidence", "difficulty", "acceptable_detections"]


def validate(root, path, data, text, rep):
    pid = data.get("paper_id", path.stem)
    k.require_fields(rep, data, TOP, "file")
    mod_path = root / "data" / "planted" / f"{pid}-mod.txt"
    if data.get("modified_file") and Path(data["modified_file"]).name != f"{pid}-mod.txt":
        rep.err(f"modified_file should be data/planted/{pid}-mod.txt")
    if data.get("control_file") and Path(data["control_file"]).name != f"{pid}.txt":
        rep.err(f"control_file should be data/papers/{pid}.txt")
    mod = k.load_text(mod_path)
    if mod is None:
        rep.err(f"modified text missing: data/planted/{pid}-mod.txt")
    edits = data.get("edits", [])
    if not 1 <= len(edits) <= 2:
        rep.err(f"{len(edits)} edits (need 1-2)")
    if not str(data.get("collateral_checks", "")).strip():
        rep.err("collateral_checks is empty")
    norm_text = k.norm(text) if text else None

    ids = [e.get("edit_id") for e in edits]
    if len(set(ids)) != len(ids):
        rep.err("duplicate edit_id values")
    spans = []  # (start, end, original, modified)
    for n, e in enumerate(edits, 1):
        eid = e.get("edit_id", f"#{n}")
        if not k.require_fields(rep, e, EDIT_FIELDS, eid):
            continue
        if not re.fullmatch(re.escape(pid) + r"-e\d", eid):
            rep.err(f"{eid}: edit_id must look like {pid}-eN")
        if e["type"] not in TYPES:
            rep.err(f"{eid}: unknown type '{e['type']}'")
        if e["difficulty"] not in DIFFICULTY:
            rep.err(f"{eid}: difficulty must be one of {sorted(DIFFICULTY)}")
        ad = e["acceptable_detections"]
        if not isinstance(ad, list) or len([a for a in ad if str(a).strip()]) < 2:
            rep.err(f"{eid}: acceptable_detections needs at least 2 entries")
        if not e["original"].strip() or not e["modified"].strip() or e["original"] == e["modified"]:
            rep.err(f"{eid}: original and modified must be non-empty and different")
        ce = e["conflicting_evidence"]
        if not isinstance(ce, list) or not ce:
            rep.err(f"{eid}: conflicting_evidence needs at least one entry")
        else:
            for j, c in enumerate(ce, 1):
                if k.require_fields(rep, c, ["section", "location", "quote"], f"{eid}.conflicting_evidence[{j}]"):
                    k.check_quote(rep, f"{eid}.conflicting_evidence[{j}]", c["quote"], norm_text)
        if text is not None:
            c = text.count(e["original"])
            if c != 1:
                rep.err(f"{eid}: original span occurs {c} times in the control file (need exactly 1)")
            else:
                s = text.index(e["original"])
                spans.append((s, s + len(e["original"]), e["original"], e["modified"], eid))
        if mod is not None:
            c = mod.count(e["modified"])
            if c != 1:
                rep.err(f"{eid}: modified span occurs {c} times in the modified file (need exactly 1)")

    if len(edits) == 2 and all(isinstance(e.get("type"), str) for e in edits):
        a, b = edits
        if a.get("type") == b.get("type"):
            rep.err("two edits must have different types")
        la = (a.get("location") or {}).get("section")
        lb = (b.get("location") or {}).get("section")
        if la is not None and la == lb:
            rep.err("two edits must be in different sections")
    spans.sort()
    for x, y in zip(spans, spans[1:]):
        if y[0] < x[1]:
            rep.err(f"{x[4]} and {y[4]} touch overlapping text")

    if text is not None and mod is not None and spans and len(spans) == len(edits):
        rebuilt, pos = [], 0
        for s, e_, orig, new, _ in spans:
            rebuilt.append(text[pos:s])
            rebuilt.append(new)
            pos = e_
        rebuilt.append(text[pos:])
        rebuilt = "".join(rebuilt)
        if rebuilt != mod:
            rep.err("modified file differs from control + logged edits (unlogged change or wrong span)")
            diff = list(difflib.unified_diff(rebuilt.splitlines(), mod.splitlines(), "expected", "actual", lineterm="", n=0))
            for line in diff[:8]:
                rep.warn("diff: " + line[:160])


if __name__ == "__main__":
    sys.exit(k.run_validator(
        "T4 log", "data/planted", validate,
        ["at least one error in the middle body", "edits read as natural", "no collateral inconsistencies",
         "log written before any run"]))

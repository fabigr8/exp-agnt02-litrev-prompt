#!/usr/bin/env python3
"""Validate T3 key-fact keys (docs/T3-key-template.md sections 3, 7, 8).

Usage: python3 scoring/validate_keys.py [paper_id ...] [--root DIR]
Reads data/answer_keys/T3/<paper_id>.json, data/papers/<paper_id>.txt and
(for the item-count guide) the token count in data/papers.csv.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keycheck as k  # noqa: E402

FIELDS = {"research_question", "method", "main_result", "contribution", "limitations",
          "scope_data", "definitions_assumptions", "recommendations"}
ALL_FIELDS = {"research_question", "method", "main_result", "contribution", "limitations"}
EXTRA_BY_CATEGORY = {  # applicable beyond the 'all' fields
    "empirical": {"scope_data"},
    "review": {"scope_data"},
    "report": {"scope_data", "recommendations"},
    "theory": {"definitions_assumptions"},
}
TOP = ["key_version", "author", "written_date", "category", "items", "limitations_stated"]
ITEM_FIELDS = ["key_id", "field", "statement", "weight", "evidence", "specifics_required"]
NO_LIMITS = "the paper states no limitations."


def item_range(tokens):
    if tokens < 15000:
        return 8, 10
    if tokens <= 40000:
        return 10, 13
    return 13, 16


def validate(root, path, data, text, rep):
    pid = data.get("paper_id", path.stem)
    k.require_fields(rep, data, TOP, "file")
    cat = data.get("category")
    if cat not in k.CATEGORY_PREFIX:
        rep.err(f"category '{cat}' not one of {sorted(k.CATEGORY_PREFIX)}")
    elif k.CATEGORY_PREFIX[cat] != pid.split("-")[0]:
        rep.err(f"category '{cat}' does not match paper id prefix")
    items = data.get("items", [])
    norm_text = k.norm(text) if text else None
    tokens = k.paper_tokens(root, pid, text, rep)
    lo, hi = item_range(tokens)
    if not 8 <= len(items) <= 16:
        rep.err(f"{len(items)} items (overall limit 8-16)")
    elif not lo <= len(items) <= hi:
        rep.err(f"{len(items)} items; guide for ~{tokens} tokens is {lo}-{hi}")

    ids = [i.get("key_id") for i in items]
    if len(set(ids)) != len(ids):
        rep.err("duplicate key_id values")
    fields_seen, sections, w2 = set(), set(), 0
    for n, it in enumerate(items, 1):
        kid = it.get("key_id", f"#{n}")
        if not k.require_fields(rep, it, ITEM_FIELDS, kid):
            continue
        if not re.fullmatch(re.escape(pid) + r"-k\d{2}", kid):
            rep.err(f"{kid}: key_id must look like {pid}-kNN")
        f = it["field"]
        if f not in FIELDS:
            rep.err(f"{kid}: unknown field '{f}'")
        else:
            fields_seen.add(f)
            if cat in EXTRA_BY_CATEGORY and f not in ALL_FIELDS | EXTRA_BY_CATEGORY[cat]:
                rep.err(f"{kid}: field '{f}' does not apply to category '{cat}'")
        if not str(it["statement"]).strip():
            rep.err(f"{kid}: empty statement")
        elif re.search(r"\band\b", it["statement"]) and f != "limitations":
            rep.warn(f"{kid}: statement contains 'and'; check it is a single atomic fact")
        if it["weight"] not in (1, 2):
            rep.err(f"{kid}: weight must be 1 or 2")
        w2 += it["weight"] == 2
        sr = it["specifics_required"]
        if not isinstance(sr, list):
            rep.err(f"{kid}: specifics_required must be a list")
        elif not sr and re.search(r"\d", it["statement"]):
            rep.warn(f"{kid}: statement contains a number but specifics_required is empty")
        ev = it["evidence"]
        if isinstance(ev, dict) and k.require_fields(rep, ev, ["section", "location", "quote"], f"{kid}.evidence"):
            k.check_quote(rep, kid, ev["quote"], norm_text)
            sections.add(str(ev["section"]).strip().lower())
    if w2 > 2:
        rep.err(f"{w2} weight-2 items (max 2)")
    if cat in EXTRA_BY_CATEGORY:
        for f in sorted((ALL_FIELDS | EXTRA_BY_CATEGORY[cat]) - fields_seen):
            rep.err(f"applicable field '{f}' has no item")
    lim = [i for i in items if i.get("field") == "limitations"]
    if data.get("limitations_stated") is False:
        if not any(str(i.get("statement", "")).strip().lower() == NO_LIMITS for i in lim):
            rep.err("limitations_stated is false: need a limitations item 'The paper states no limitations.'")
    elif data.get("limitations_stated") is not True:
        rep.err("limitations_stated must be true or false")
    if tokens > 40000 and len(sections) < 4:
        rep.err(f"long paper: items drawn from {len(sections)} sections (need at least 4)")


if __name__ == "__main__":
    sys.exit(k.run_validator(
        "T3 key", "data/answer_keys/T3", validate,
        ["every item truly atomic", "no outside knowledge or wording copied wholesale",
         "second-reader check on 30%"]))

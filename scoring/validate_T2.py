#!/usr/bin/env python3
"""Validate T2 held-out QA keys (docs/T2-key-template.md sections 4, 8, 9).

Usage: python3 scoring/validate_T2.py [paper_id ...] [--root DIR]
Reads data/answer_keys/T2/<paper_id>.json and data/papers/<paper_id>.txt.
"""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keycheck as k  # noqa: E402

TYPES = {"factual", "numerical", "location", "synthesis", "absence"}
QUOTAS = {"factual": (2, 3), "numerical": (2, 2), "location": (1, 2), "synthesis": (2, 2), "absence": (1, 1)}
SCORING_RE = re.compile(r"^(exact|rubric|llm_judge|exact_numeric_tolerance:(rel:)?\d*\.?\d+)$")
TOP = ["key_version", "author", "written_date", "category", "questions"]
Q_FIELDS = ["qid", "type", "question", "answer", "accepted_variants", "required_points", "evidence",
            "needs_sections", "answerable_from_abstract", "scoring", "partial_credit"]


def validate(root, path, data, text, rep):
    pid = data.get("paper_id", path.stem)
    k.require_fields(rep, data, TOP, "file")
    cat = data.get("category")
    if cat not in k.CATEGORY_PREFIX:
        rep.err(f"category '{cat}' not one of {sorted(k.CATEGORY_PREFIX)}")
    elif k.CATEGORY_PREFIX[cat] != pid.split("-")[0]:
        rep.err(f"category '{cat}' does not match paper id prefix '{pid.split('-')[0]}'")
    qs = data.get("questions", [])
    if not 8 <= len(qs) <= 10:
        rep.err(f"{len(qs)} questions (need 8-10)")
    norm_text = k.norm(text) if text else None

    ids = [q.get("qid") for q in qs]
    if len(set(ids)) != len(ids):
        rep.err("duplicate qid values")
    types = Counter()
    sections = Counter()
    n_not_abs = 0
    for i, q in enumerate(qs, 1):
        qid = q.get("qid", f"#{i}")
        w = f"{qid}"
        if not k.require_fields(rep, q, Q_FIELDS, w):
            continue
        if not re.fullmatch(re.escape(pid) + r"-q\d{2}", qid):
            rep.err(f"{w}: qid must look like {pid}-qNN")
        t = q["type"]
        if t not in TYPES:
            rep.err(f"{w}: unknown type '{t}'")
        types[t] += 1
        if not str(q["question"]).strip() or not str(q["answer"]).strip():
            rep.err(f"{w}: empty question or answer")
        if q["answerable_from_abstract"] is False:
            n_not_abs += 1
        elif q["answerable_from_abstract"] is not True:
            rep.err(f"{w}: answerable_from_abstract must be true or false")
        if not SCORING_RE.match(str(q["scoring"])):
            rep.err(f"{w}: scoring '{q['scoring']}' not an allowed mode")
        rp = q["required_points"]
        if not isinstance(rp, list):
            rep.err(f"{w}: required_points must be a list")
            rp = []
        if q["scoring"] == "rubric" and len(rp) < 2:
            rep.err(f"{w}: rubric question needs at least 2 required_points")
        if t == "synthesis" and not 2 <= len(rp) <= 4:
            rep.err(f"{w}: synthesis question needs 2-4 required_points")
        if t == "synthesis" and len(q["needs_sections"]) < 2:
            rep.err(f"{w}: synthesis question must list at least 2 needs_sections")
        if t == "numerical" and not str(q["scoring"]).startswith("exact_numeric_tolerance"):
            rep.warn(f"{w}: numerical question not scored with exact_numeric_tolerance")
        ev = q["evidence"]
        if not isinstance(ev, dict) or not k.require_fields(rep, ev, ["section", "location", "quote"], f"{w}.evidence"):
            continue
        if t == "absence":
            terms = re.findall(r"'([^']+)'", ev["location"])
            if not terms:
                rep.err(f"{w}: absence question must record search terms in evidence.location, quoted like 'term'")
            elif norm_text is not None:
                for term in terms:
                    if f" {k.norm(term)} " in f" {norm_text} ":
                        rep.err(f"{w}: absence search term '{term}' DOES occur in the paper text")
        else:
            k.check_quote(rep, w, ev["quote"], norm_text)
            sections[str(ev["section"]).strip().lower()] += 1

    for t, (lo, hi) in QUOTAS.items():
        if not lo <= types[t] <= hi:
            rep.err(f"type '{t}': {types[t]} questions (quota {lo}-{hi})")
    if len(qs) and n_not_abs * 2 < len(qs):
        rep.err(f"only {n_not_abs}/{len(qs)} questions are not answerable from the abstract (need at least half)")
    if len(sections) < 4:
        rep.err(f"questions cover {len(sections)} distinct sections (need at least 4)")
    for s, n in sections.items():
        if n > 2:
            rep.err(f"section '{s}' has {n} questions (max 2)")


if __name__ == "__main__":
    sys.exit(k.run_validator(
        "T2 key", "data/answer_keys/T2", validate,
        ["at least 2 questions from middle/late body", "one question per major part for long reports",
         "answers not leaked by question wording", "second-reader check on 30%"]))

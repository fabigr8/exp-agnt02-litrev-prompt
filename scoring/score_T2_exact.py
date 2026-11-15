#!/usr/bin/env python3
"""Score the exact and exact_numeric_tolerance T2 questions by code (no LLM).

Usage: python3 scoring/score_T2_exact.py --target haiku [--tag pilot]
Writes scoring/judgments/<tag or main>/T2_exact_<target>.json  (list of per-question scores).

Rules (docs/T2-key-template.md section 5):
  exact: normalized containment of the reference answer or an accepted variant in the candidate's answer.
  exact_numeric_tolerance:<x> or :rel:<x>: any number in the candidate answer within tolerance of the first number in
  the reference answer (absolute by default, relative with 'rel:'). If the reference contains '%', the candidate must
  contain '%' or 'percent'. Other units are NOT checked automatically (flagged in the output as unit_checked=false).
An unparsable answer list scores 0 for these questions.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scoring"))
sys.path.insert(0, str(ROOT / "harness"))
import keycheck  # noqa: E402
import run as harness  # noqa: E402
import t2lib  # noqa: E402

NUM = re.compile(r"(?<![\w.])[-+]?\d{1,3}(?:[ , ]\d{3})+(?:\.\d+)?|(?<![\w.])[-+]?\d+(?:\.\d+)?")


def numbers(text):
    vals = []
    for m in NUM.finditer(text or ""):
        s = re.sub(r"[ , ]", "", m.group(0))
        try:
            vals.append(float(s))
        except ValueError:
            pass
    return vals


def score_exact(q, cand):
    n = keycheck.norm
    c = f" {n(cand)} "
    return 1.0 if any(f" {n(a)} " in c for a in [q["answer"], *q.get("accepted_variants", [])] if n(a)) else 0.0


def score_numeric(q, cand):
    spec = q["scoring"].split(":", 1)[1]
    rel = spec.startswith("rel:")
    tol = float(spec.split(":")[-1])
    ref = numbers(q["answer"])
    if not ref:
        return 0.0, False
    target = ref[0]
    ok = any((abs(v - target) <= tol * abs(target)) if rel else (abs(v - target) <= tol) for v in numbers(cand))
    if "%" in q["answer"] and not re.search(r"%|percent", cand or "", re.I):
        ok = False
    return (1.0 if ok else 0.0), "%" in q["answer"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    runs_path = (ROOT / "runs" / a.tag if a.tag else ROOT / "runs") / f"{a.target}.jsonl"
    rows = []
    for line in runs_path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["task"] != "T2" or r.get("error") or not r.get("output"):
            continue
        key = t2lib.load_t2_key(r["paper_id"])
        answers = t2lib.candidate_answers(r["output"], key, r["seed"], r["paper_id"], r["sample"])
        for q in key["questions"]:
            mode = q["scoring"]
            if mode == "exact":
                score, unit_checked = (score_exact(q, answers[q["qid"]]) if answers[q["qid"]] else 0.0), True
            elif mode.startswith("exact_numeric_tolerance"):
                score, unit_checked = score_numeric(q, answers[q["qid"]]) if answers[q["qid"]] else (0.0, True)
            else:
                continue
            rows.append({"run_id": r["run_id"], "qid": q["qid"], "scoring": mode, "score": score,
                         "parsed_ok": answers[q["qid"]] is not None, "unit_checked": unit_checked})
    outdir = ROOT / "scoring" / "judgments" / (a.tag or "main")
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / f"T2_exact_{a.target}.json").write_text(json.dumps(rows, indent=1))
    print(f"{len(rows)} exact/numeric question scores -> {outdir / f'T2_exact_{a.target}.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Aggregate run logs, judgments and exact T2 scores into metrics (docs/judge-rubric-T1-T3.md section 4.3, T4 template 5.3).

Usage: python3 scoring/aggregate.py [--tag pilot] [--targets haiku,sonnet]
Writes analysis/<tag or main>_runs.csv (one row per judged run) and analysis/<tag or main>_summary.csv
(means per target x condition x task) and prints the summary. Analysis consumes only these computed metrics.

T2 per question: exact/numeric from T2_exact_<target>.json; rubric = 1 if all required points present, 0.5 if at least
half, else 0 (from the judge's points_present); llm_judge = 1 correct, 0.5 partial only if the key defines
partial_credit, else 0. T2 accuracy = mean question score; strict accuracy = share of questions scoring 1.
T3: recall = sum(weight x credit)/sum(weight); precision = (matched + supported_extra)/candidate items;
F1; hallucination rate = (unsupported + contradicts)/candidate items; field-level recall.
T4: detection rate = mean credit (detected 1, partial 0.5, missed 0) over planted edits; false positives are
unsupported_flag labels; control copies report unsupported flags per run.
"""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scoring"))
sys.path.insert(0, str(ROOT / "harness"))
import t2lib  # noqa: E402

CREDIT = {"full": 1.0, "partial": 0.5, "none": 0.0}
T4_CREDIT = {"detected": 1.0, "partially_detected": 0.5, "missed": 0.0}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def t2_question_score(q, judged_q):
    mode = q["scoring"]
    if mode in ("rubric",):
        pts = judged_q["result"].get("points_present", [])
        if not pts:
            return None
        frac = sum(bool(p.get("present")) for p in pts) / len(pts)
        return 1.0 if frac == 1 else 0.5 if frac >= 0.5 else 0.0
    g = judged_q["result"]["grade"]
    return 1.0 if g == "correct" else 0.5 if (g == "partial" and q.get("partial_credit")) else 0.0


def t2_metrics(run, judgment, exact_rows, root):
    key = t2lib.load_t2_key(run["paper_id"], root)
    scores = {}
    for er in exact_rows:
        if er["run_id"] == run["run_id"]:
            scores[er["qid"]] = er["score"]
    if judgment:
        jq = {x["qid"]: x for x in judgment["questions"]}
        for q in key["questions"]:
            if q["qid"] in jq:
                scores[q["qid"]] = t2_question_score(q, jq[q["qid"]])
    vals = [scores.get(q["qid"]) for q in key["questions"]]
    present = [v for v in vals if v is not None]
    return {"t2_accuracy": mean(present), "t2_strict": mean([1.0 if v == 1.0 else 0.0 for v in present]),
            "t2_missing": len(vals) - len(present)}


def t3_metrics(run, judgment, root):
    key = json.loads((Path(root) / "data" / "answer_keys" / "T3" / f"{run['paper_id']}.json").read_text(encoding="utf-8"))
    res = judgment["result"]
    km = {m["key_id"]: m for m in res["key_matches"]}
    tw = sum(i["weight"] for i in key["items"])
    recall = sum(i["weight"] * CREDIT[km[i["key_id"]]["match"]] for i in key["items"] if i["key_id"] in km) / tw
    n_cand = len(res["candidate_items"])
    matched = len({m["cid"] for m in res["key_matches"] if m["match"] != "none" and m.get("cid")})
    extra = res.get("unmatched_candidate_items", [])
    sup = sum(u["label"] == "supported_extra" for u in extra)
    bad = sum(u["label"] in ("unsupported", "contradicts") for u in extra)
    precision = (matched + sup) / n_cand if n_cand else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    out = {"t3_recall": recall, "t3_precision": precision, "t3_f1": f1,
           "t3_hallucination": bad / n_cand if n_cand else 0.0, "t3_contradictions": sum(u["label"] == "contradicts" for u in extra)}
    by_field = defaultdict(lambda: [0.0, 0.0])
    for i in key["items"]:
        if i["key_id"] in km:
            by_field[i["field"]][0] += i["weight"] * CREDIT[km[i["key_id"]]["match"]]
            by_field[i["field"]][1] += i["weight"]
    for f, (a, b) in by_field.items():
        out[f"t3_recall_{f}"] = a / b
    return out


def t4_metrics(run, judgment):
    res = judgment["result"]
    edits = res.get("edit_results", [])
    unsup = sum(u["label"] == "unsupported_flag" for u in res.get("unmatched_flags", []))
    total = res.get("total_flags", 0)
    out = {"t4_flags": total, "t4_unsupported_flags": unsup, "t4_fp_rate": (unsup / total) if total else 0.0,
           "t4_genuine_original": sum(u["label"] == "genuine_original_issue" for u in res.get("unmatched_flags", []))}
    if edits:
        out["t4_detection"] = mean([T4_CREDIT[e["outcome"]] for e in edits])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default="")
    ap.add_argument("--targets", default="haiku,sonnet,gpt,gemini,local")
    ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(argv)
    root = Path(a.root)
    jdir = root / "scoring" / "judgments" / (a.tag or "main")
    judgments = {}
    for p in jdir.glob("*.json"):
        if p.name == "blind_map.json" or p.name.startswith("T2_exact_"):
            continue
        j = json.loads(p.read_text(encoding="utf-8"))
        judgments[j["run_id"]] = j
    rows = []
    for target in [t for t in a.targets.split(",") if t]:
        rp = (root / "runs" / a.tag if a.tag else root / "runs") / f"{target}.jsonl"
        if not rp.exists():
            continue
        ex_path = jdir / f"T2_exact_{target}.json"
        exact = json.loads(ex_path.read_text()) if ex_path.exists() else []
        for line in rp.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("error") or not r.get("output") or r["task"] not in ("T2", "T3", "T4"):
                continue
            j = judgments.get(r["run_id"])
            base = {"target": target, "model": r["model"], "condition": r["condition"], "paper_id": r["paper_id"],
                    "task": r["task"], "variant": r["variant"], "sample": r["sample"], "input_tokens": r.get("input_tokens"),
                    "output_tokens": r.get("output_tokens"), "latency_s": r.get("latency_s"), "stop_reason": r.get("stop_reason"),
                    "judged": bool(j) or r["task"] == "T2"}
            if r["task"] == "T2":
                base.update(t2_metrics(r, j, exact, root))
            elif j and r["task"] == "T3":
                base.update(t3_metrics(r, j, root))
            elif j and r["task"] == "T4":
                base.update(t4_metrics(r, j))
            rows.append(base)
    if not rows:
        print("no runs found")
        return 0
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("target", "model", "condition", "paper_id", "task", "variant", "sample"), k))
    out = root / "analysis"
    out.mkdir(exist_ok=True)
    name = a.tag or "main"
    with open(out / f"{name}_runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    groups = defaultdict(list)
    for r in rows:
        groups[(r["target"], r["condition"], r["task"], r["variant"])].append(r)
    metric_cols = [c for c in cols if c.startswith(("t2_", "t3_", "t4_")) or c in ("input_tokens", "output_tokens", "latency_s")]
    summ = []
    for (tg, cond, task, var), rs in sorted(groups.items()):
        s = {"target": tg, "condition": cond, "task": task, "variant": var, "n_runs": len(rs)}
        for c in metric_cols:
            m = mean([r.get(c) for r in rs if isinstance(r.get(c), (int, float))])
            if m is not None:
                s[c] = round(m, 3)
        summ.append(s)
    scols = sorted({k for s in summ for k in s}, key=lambda k: (k not in ("target", "condition", "task", "variant", "n_runs"), k))
    with open(out / f"{name}_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=scols)
        w.writeheader()
        w.writerows(summ)
    print(f"{len(rows)} runs -> analysis/{name}_runs.csv; {len(summ)} groups -> analysis/{name}_summary.csv")
    key_cols = ["t2_accuracy", "t3_recall", "t3_f1", "t4_detection", "t4_fp_rate", "output_tokens"]
    print("target | condition | task | variant | n | " + " | ".join(key_cols))
    for s in summ:
        print(" | ".join([s["target"], s["condition"], s["task"], s["variant"], str(s["n_runs"])] + [str(s.get(c, "-")) for c in key_cols]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

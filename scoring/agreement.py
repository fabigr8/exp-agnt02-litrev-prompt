#!/usr/bin/env python3
"""Judge-vs-human agreement for the pilot (pilot plan sections 3-5).

Usage: python3 scoring/agreement.py --tag pilot [--min-kappa 0.6] [--min-corr 0.8]
Reads the filled sheets in scoring/human/<tag>/ and the judgments in scoring/judgments/<tag>/ (all targets).
Reports, with counts: weighted (linear) kappa for T3 item labels, T2 grades and T4 outcomes; raw agreement;
Pearson correlation of per-output T3 recall. Thresholds are the suggested values from docs/judge-rubric-T1-T3.md
and must be confirmed in PREREGISTRATION.md before the pilot.
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CREDIT = {"full": 1.0, "partial": 0.5, "none": 0.0}
ORD = {"T3": ["none", "partial", "full"], "T2": ["incorrect", "partial", "correct"],
       "T4": ["missed", "partially_detected", "detected"]}


def weighted_kappa(pairs, cats):
    """Linear-weighted Cohen's kappa; None if undefined (no pairs or no variation in expectation)."""
    k, n = len(cats), len(pairs)
    if n == 0:
        return None
    idx = {c: i for i, c in enumerate(cats)}
    obs = [[0.0] * k for _ in range(k)]
    for a, b in pairs:
        obs[idx[a]][idx[b]] += 1 / n
    ra = [sum(obs[i]) for i in range(k)]
    cb = [sum(obs[i][j] for i in range(k)) for j in range(k)]
    w = lambda i, j: 1 - abs(i - j) / (k - 1)  # noqa: E731
    po = sum(w(i, j) * obs[i][j] for i in range(k) for j in range(k))
    pe = sum(w(i, j) * ra[i] * cb[j] for i in range(k) for j in range(k))
    return None if pe >= 1 - 1e-12 else (po - pe) / (1 - pe)


def pearson(xs, ys):
    n = len(xs)
    if n < 3:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return None if sx == 0 or sy == 0 else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy)


def read_sheet(path, label_col):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if (r.get(label_col) or "").strip()]


def load_judgments(tag):
    d = ROOT / "scoring" / "judgments" / (tag or "main")
    by_rid = {}
    for p in d.glob("*.json"):
        if p.name == "blind_map.json" or p.name.startswith("T2_exact_"):
            continue
        j = json.loads(p.read_text(encoding="utf-8"))
        by_rid[j["run_id"]] = j
    return by_rid


def fmt(x):
    return "n/a" if x is None else f"{x:.2f}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="pilot")
    ap.add_argument("--min-kappa", type=float, default=0.6)
    ap.add_argument("--min-corr", type=float, default=0.8)
    a = ap.parse_args(argv)
    hdir = ROOT / "scoring" / "human" / (a.tag or "main")
    bmap = json.loads((hdir / "blind_map.json").read_text())
    judg = load_judgments(a.tag)
    report, ok = {}, True

    def jfor(bid):
        return judg.get(bmap.get(bid))

    # T3 item labels and per-output recall
    pairs, rec_h, rec_j = [], {}, {}
    keys = {}
    for r in read_sheet(hdir / "T3.csv", "label"):
        j = jfor(r["blind_id"])
        if not j:
            continue
        jm = {m["key_id"]: m["match"] for m in j["result"]["key_matches"]}
        if r["key_id"] not in jm:
            continue
        h = r["label"].strip()
        pairs.append((h, jm[r["key_id"]]))
        pid = j["paper_id"]
        if pid not in keys:
            keys[pid] = {i["key_id"]: i["weight"] for i in json.loads((ROOT / "data/answer_keys/T3" / f"{pid}.json").read_text())["items"]}
        w = keys[pid][r["key_id"]]
        b = r["blind_id"]
        rec_h.setdefault(b, [0, 0]); rec_j.setdefault(b, [0, 0])
        rec_h[b][0] += w * CREDIT[h]; rec_h[b][1] += w
        rec_j[b][0] += w * CREDIT[jm[r["key_id"]]]; rec_j[b][1] += w
    bids = sorted(rec_h)
    corr = pearson([rec_h[b][0] / rec_h[b][1] for b in bids], [rec_j[b][0] / rec_j[b][1] for b in bids])
    kap = weighted_kappa(pairs, ORD["T3"])
    report["T3"] = {"items": len(pairs), "outputs": len(bids), "kappa": kap, "raw_agreement": (sum(x == y for x, y in pairs) / len(pairs)) if pairs else None, "recall_corr": corr}

    # T2 grades
    pairs = []
    for r in read_sheet(hdir / "T2.csv", "grade"):
        j = jfor(r["blind_id"])
        if not j:
            continue
        jq = {q["qid"]: q["result"]["grade"] for q in j["questions"]}
        if r["qid"] in jq:
            pairs.append((r["grade"].strip(), jq[r["qid"]]))
    report["T2"] = {"questions": len(pairs), "kappa": weighted_kappa(pairs, ORD["T2"]), "raw_agreement": (sum(x == y for x, y in pairs) / len(pairs)) if pairs else None}

    # T4 edit outcomes
    pairs = []
    for r in read_sheet(hdir / "T4.csv", "outcome"):
        j = jfor(r["blind_id"])
        if not j:
            continue
        jq = {e["edit_id"]: e["outcome"] for e in j["result"]["edit_results"]}
        if r["edit_id"] in jq:
            pairs.append((r["outcome"].strip(), jq[r["edit_id"]]))
    report["T4"] = {"edits": len(pairs), "kappa": weighted_kappa(pairs, ORD["T4"]), "raw_agreement": (sum(x == y for x, y in pairs) / len(pairs)) if pairs else None}

    for task, v in report.items():
        n = v.get("items", v.get("questions", v.get("edits")))
        flag = ""
        if v["kappa"] is None:
            flag = "  (kappa undefined: too little data or no variation)"
        elif v["kappa"] < a.min_kappa:
            flag, ok = f"  BELOW {a.min_kappa}", False
        extra = f", recall corr {fmt(v['recall_corr'])} over {v['outputs']} outputs" + (f" BELOW {a.min_corr}" if v["recall_corr"] is not None and v["recall_corr"] < a.min_corr else "") if task == "T3" else ""
        if task == "T3" and v["recall_corr"] is not None and v["recall_corr"] < a.min_corr:
            ok = False
        print(f"{task}: n={n} weighted kappa {fmt(v['kappa'])}, raw agreement {fmt(v['raw_agreement'])}{extra}{flag}")
    (hdir / "agreement.json").write_text(json.dumps(report, indent=1))
    print("OVERALL:", "meets thresholds" if ok else "at least one threshold missed or undefined: apply pilot plan section 5")
    return 0


if __name__ == "__main__":
    sys.exit(main())

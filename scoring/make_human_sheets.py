#!/usr/bin/env python3
"""Make blinded sheets for human scoring of logged runs (pilot plan section 3).

Usage: python3 scoring/make_human_sheets.py --target haiku --tag pilot [--tasks T2,T3,T4]
Writes scoring/human/<tag>/:
  outputs/<blind_id>.txt     the model output with strategy step labels stripped (no condition shown anywhere)
  T3.csv, T2.csv, T4.csv     one row per label to fill in (last column blank)
  T3_extra.csv, T4_flags.csv header only: add one row per candidate item / flag that matches no key item or edit
  blind_map.json             blind_id -> run_id (keep it away from the scorer until you are done)
Fill in the last column, then run scoring/agreement.py. Score BEFORE looking at any judge output.
Labels: T3 full|partial|none; T3_extra supported_extra|unsupported|contradicts; T2 correct|partial|incorrect;
T4 detected|partially_detected|missed; T4_flags genuine_original_issue|unsupported_flag|collateral_issue.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scoring"))
sys.path.insert(0, str(ROOT / "harness"))
import judge  # noqa: E402
import run as harness  # noqa: E402
import t2lib  # noqa: E402


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--tasks", default="T2,T3,T4")
    a = ap.parse_args(argv)
    seed = harness.load_design()["seed"]
    secret = f"judge-blind-{seed}"
    tasks = {t.strip() for t in a.tasks.split(",")}
    out = ROOT / "scoring" / "human" / (a.tag or "main")
    (out / "outputs").mkdir(parents=True, exist_ok=True)
    rows = {"T2": [], "T3": [], "T4": []}
    bmap = {}
    runs = [r for r in judge.load_runs(a.tag, a.target) if r["task"] in tasks]
    for r in runs:
        text, _ = judge.strip_labels(r["output"], r["condition"])
        bid = judge.blind_id(secret, r["run_id"])
        bmap[bid] = r["run_id"]
        (out / "outputs" / f"{bid}.txt").write_text(text, encoding="utf-8")
        pid = r["paper_id"]
        if r["task"] == "T3":
            key = json.loads((ROOT / "data" / "answer_keys" / "T3" / f"{pid}.json").read_text(encoding="utf-8"))
            for it in key["items"]:
                rows["T3"].append([bid, it["key_id"], it["field"], it["statement"], "; ".join(it["specifics_required"]), ""])
        elif r["task"] == "T4":
            if r["variant"] == "control":
                continue
            log = json.loads((ROOT / "data" / "planted" / f"{pid}.json").read_text(encoding="utf-8"))
            for e in log["edits"]:
                rows["T4"].append([bid, e["edit_id"], e["type"], json.dumps(e["location"]), e["original"], e["modified"],
                                   " | ".join(e["acceptable_detections"]), ""])
        else:
            key = t2lib.load_t2_key(pid)
            ans = t2lib.candidate_answers(r["output"], key, r["seed"], pid, r["sample"])
            for q in key["questions"]:
                if q["scoring"] in judge.JUDGED_T2:
                    rows["T2"].append([bid, q["qid"], q["question"], q["answer"], "; ".join(q["required_points"]),
                                       ans[q["qid"]] if ans[q["qid"]] is not None else "(could not split; see outputs file)", ""])
    write_csv(out / "T3.csv", ["blind_id", "key_id", "field", "statement", "specifics_required", "label"], rows["T3"])
    write_csv(out / "T2.csv", ["blind_id", "qid", "question", "reference_answer", "required_points", "candidate_answer", "grade"], rows["T2"])
    write_csv(out / "T4.csv", ["blind_id", "edit_id", "type", "location", "original", "modified", "acceptable_detections", "outcome"], rows["T4"])
    write_csv(out / "T3_extra.csv", ["blind_id", "candidate_item", "label"], [])
    write_csv(out / "T4_flags.csv", ["blind_id", "flag", "label"], [])
    existing = json.loads((out / "blind_map.json").read_text()) if (out / "blind_map.json").exists() else {}
    existing.update(bmap)
    (out / "blind_map.json").write_text(json.dumps(existing, indent=1))
    print(f"{len(runs)} outputs -> {out} (T3 rows {len(rows['T3'])}, T2 rows {len(rows['T2'])}, T4 rows {len(rows['T4'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

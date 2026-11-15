#!/usr/bin/env python3
"""Run the LLM judge over logged runs (T2 rubric/llm_judge questions, T3, T4).

Judge model per target comes from config/models.json (judges.primary), or --judge.
The judge sees only task material: never the condition, strategy block or model name.
Strategy step labels are stripped from outputs first (counted). Judge ids are random hashes;
the id -> run_id map is stored in scoring/judgments/<tag>/blind_map.json.

Usage:
  python3 scoring/judge.py --target haiku --tag pilot --dry-run
  python3 scoring/judge.py --target haiku --tag pilot --tasks T3,T4
Output: scoring/judgments/<tag or 'main'>/<run_id>.json (one file per judged run).
Exact and numeric-tolerance T2 questions are scored by scoring/score_T2_exact.py, not here.
"""
import argparse
import hashlib
import json
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scoring"))
sys.path.insert(0, str(ROOT / "harness"))
import judge_prompts as P  # noqa: E402
import run as harness  # noqa: E402
import t2lib  # noqa: E402

JUDGED_T2 = {"rubric", "llm_judge"}
RETRIES_JSON = 2


# ------------------------------------------------------------------ helpers
def strategy_labels(cond):
    """Step labels of a strategy block, e.g. 'Survey', 'Recite', 'Know' (the 'N. Label:' lines)."""
    p = ROOT / "prompts" / f"{cond}.md"
    if cond == "C0" or not p.exists():
        return []
    return [m.group(1).strip() for m in re.finditer(r"(?m)^\d+\.\s+([^:\n]{2,40}):", p.read_text(encoding="utf-8"))]


def strip_labels(text, cond):
    """Remove strategy step labels used as line prefixes ('Survey:', '**Recite** -'); returns (text, count)."""
    n_total = 0
    for lab in strategy_labels(cond):
        rx = re.compile(r"(?im)^(\s*(?:[-*>#]+\s*|\d+[.)]\s*)?)(?:\*\*|__)?" + re.escape(lab) + r"(?:\*\*|__)?\s*[:\-–—]\s*")
        text, n = rx.subn(r"\1", text)
        n_total += n
    return text, n_total


def blind_id(secret, run_id):
    return hashlib.sha256(f"{secret}|{run_id}".encode()).hexdigest()[:12]


def extract_json(text):
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b < a:
        raise ValueError("no JSON object found")
    return json.loads(text[a:b + 1])


def v_t2(d):
    assert d.get("grade") in {"correct", "partial", "incorrect"}, "bad grade"
    assert isinstance(d.get("points_present", []), list)


def v_t3(d):
    assert isinstance(d.get("key_matches"), list) and isinstance(d.get("candidate_items"), list)
    for m in d["key_matches"]:
        assert m.get("match") in {"full", "partial", "none"}, "bad match value"
    for u in d.get("unmatched_candidate_items", []):
        assert u.get("label") in {"supported_extra", "unsupported", "contradicts"}, "bad label"


def make_v_t4(edit_ids):
    def v(d):
        got = {e.get("edit_id") for e in d.get("edit_results", [])}
        assert got == set(edit_ids), f"edit_results ids {sorted(got)} != {sorted(edit_ids)}"
        for e in d["edit_results"]:
            assert e.get("outcome") in {"detected", "partially_detected", "missed"}, "bad outcome"
        for u in d.get("unmatched_flags", []):
            assert u.get("label") in {"genuine_original_issue", "unsupported_flag", "collateral_issue"}, "bad flag label"
        assert isinstance(d.get("total_flags"), int), "total_flags must be an int"
    return v


def call_model(jt, prompt, max_tokens=6000):
    """One judge call at temperature 0. Replaced by a stub in tests."""
    d = harness.load_config()["defaults"]
    text, tin, tout, stop, _ = harness.call_with_retry(jt, prompt, 0, max_tokens, d["timeout_s"], d["retries"])
    return text


def ask(jt, prompt, validator):
    """Call the judge until the JSON validates (max 1 + RETRIES_JSON tries); returns (parsed, raw, reruns)."""
    last = None
    for attempt in range(RETRIES_JSON + 1):
        raw = call_model(jt, prompt)
        try:
            parsed = extract_json(raw)
            validator(parsed)
            return parsed, raw, attempt
        except (ValueError, AssertionError, json.JSONDecodeError, KeyError) as e:
            last = f"{e}"
    raise RuntimeError(f"judge output failed validation after {RETRIES_JSON + 1} tries: {last}")


# ------------------------------------------------------------------ per-task judging
def paper(pid):
    return (ROOT / "data" / "papers" / f"{pid}.txt").read_text(encoding="utf-8").strip()


def judge_t3(rec, text, jt):
    key = json.loads((ROOT / "data" / "answer_keys" / "T3" / f"{rec['paper_id']}.json").read_text(encoding="utf-8"))
    items = [{k: it[k] for k in ("key_id", "field", "statement", "weight", "specifics_required")} for it in key["items"]]
    prompt = (f"{P.T3}\n\n=== PAPER TEXT ===\n{paper(rec['paper_id'])}\n\n=== REFERENCE KEY (JSON) ===\n"
              f"{json.dumps(items, ensure_ascii=False, indent=1)}\n\n=== CANDIDATE EXTRACTION ===\n{text}\n")
    parsed, raw, reruns = ask(jt, prompt, v_t3)
    missing = {i["key_id"] for i in items} - {m.get("key_id") for m in parsed["key_matches"]}
    if missing:
        raise RuntimeError(f"judge omitted key items {sorted(missing)}")
    return {"result": parsed}, reruns


def judge_t4(rec, text, jt):
    pid = rec["paper_id"]
    log = json.loads((ROOT / "data" / "planted" / f"{pid}.json").read_text(encoding="utf-8"))
    control = rec["variant"] == "control"
    edits = [] if control else [{k: e[k] for k in ("edit_id", "type", "original", "modified", "location", "acceptable_detections")}
                                for e in log["edits"]]
    shown = paper(pid) if control else (ROOT / "data" / "planted" / f"{pid}-mod.txt").read_text(encoding="utf-8").strip()
    prompt = (f"{P.T4}\n\n=== PAPER SHOWN TO THE MODEL ===\n{shown}\n\n=== EDIT LOG (JSON; empty for an unmodified paper) ===\n"
              f"{json.dumps(edits, ensure_ascii=False, indent=1)}\n\n=== ORIGINAL (CONTROL) PAPER ===\n{paper(pid)}\n\n"
              f"=== MODEL'S ERROR REPORT ===\n{text}\n")
    parsed, raw, reruns = ask(jt, prompt, make_v_t4([e["edit_id"] for e in edits]))
    return {"result": parsed}, reruns


def judge_t2(rec, text, jt, seed):
    key = t2lib.load_t2_key(rec["paper_id"])
    order = t2lib.presented_order(key, rec["seed"] if rec.get("seed") is not None else seed, rec["paper_id"], rec["sample"])
    parsed_answers = t2lib.parse_numbered(text)
    results, reruns_total = [], 0
    for n, q in order:
        if q["scoring"] not in JUDGED_T2:
            continue
        cand = parsed_answers.get(n)
        note = ""
        if cand is None:
            cand = text
            note = f"(The candidate's numbered list could not be split; grade only the answer to question {n}.)\n"
        prompt = (f"{P.T2}\n\n=== QUESTION ===\n{q['question']}\n\n=== REFERENCE ANSWER ===\n{q['answer']}\n\n"
                  f"=== REQUIRED POINTS ===\n{json.dumps(q['required_points'], ensure_ascii=False)}\n\n"
                  f"=== ACCEPTED VARIANTS ===\n{json.dumps(q['accepted_variants'], ensure_ascii=False)}\n\n"
                  f"=== CANDIDATE ANSWER ===\n{note}{cand}\n")
        parsed, raw, reruns = ask(jt, prompt, v_t2)
        reruns_total += reruns
        results.append({"qid": q["qid"], "scoring": q["scoring"], "parsed_ok": parsed_answers.get(n) is not None, "result": parsed})
    return {"questions": results}, reruns_total


# ------------------------------------------------------------------ main
def load_runs(tag, target):
    p = (ROOT / "runs" / tag if tag else ROOT / "runs") / f"{target}.jsonl"
    if not p.exists():
        sys.exit(f"no run file {p}")
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not r.get("error") and r.get("output"):
            out.append(r)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True)
    ap.add_argument("--tag", default="", help="run tag, e.g. 'pilot' (runs/<tag>/<target>.jsonl)")
    ap.add_argument("--tasks", default="T2,T3,T4")
    ap.add_argument("--judge", default=None, help="override the judge model key from config/models.json")
    ap.add_argument("--rubric-version", default="draft", help="recorded in each judgment")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    harness.load_env()
    cfg = harness.load_config()
    design = harness.load_design()
    jname = a.judge or cfg["judges"]["primary"].get(a.target)
    if not jname:
        sys.exit(f"no judge configured for target '{a.target}' (set judges.primary in config/models.json or pass --judge)")
    jt = dict(cfg["judge_models"][jname])
    jt["name"] = jname
    jt["model"] = __import__("os").environ.get(jt["model_env"], "")
    jt["api_key"] = __import__("os").environ.get(jt["key_env"], "")
    if jt["provider"] == "openrouter":
        jt["base_url"] = __import__("os").environ.get("OPENROUTER_BASE_URL", harness.OPENROUTER_URL).rstrip("/")
        jt["token_param"] = "max_tokens"

    tasks = {t.strip() for t in a.tasks.split(",")}
    runs = [r for r in load_runs(a.tag, a.target) if r["task"] in tasks]
    outdir = ROOT / "scoring" / "judgments" / (a.tag or "main")
    outdir.mkdir(parents=True, exist_ok=True)
    seed = design["seed"]
    secret = f"judge-blind-{seed}"
    todo = [r for r in runs if a.redo or not (outdir / f"{r['run_id']}.json").exists()]
    random.Random(f"queue|{seed}").shuffle(todo)  # shuffled judging queue
    if a.limit:
        todo = todo[: a.limit]
    print(f"target={a.target} judge={jname} ({jt['model'] or 'model unset'}) runs={len(runs)} to_judge={len(todo)} tag={a.tag or 'main'}")
    if a.dry_run:
        by = {}
        for r in todo:
            by[r["task"]] = by.get(r["task"], 0) + 1
        print("dry run; runs per task:", by, "(T2 makes one judge call per rubric/llm_judge question)")
        return 0
    if not jt["model"] or not jt["api_key"]:
        sys.exit(f"{jt['model_env']} / {jt['key_env']} not set in .env")

    map_path = outdir / "blind_map.json"
    bmap = json.loads(map_path.read_text()) if map_path.exists() else {}
    failures = 0
    for r in todo:
        text, n_stripped = strip_labels(r["output"], r["condition"])
        bid = blind_id(secret, r["run_id"])
        bmap[bid] = r["run_id"]
        try:
            if r["task"] == "T3":
                body, reruns = judge_t3(r, text, jt)
            elif r["task"] == "T4":
                body, reruns = judge_t4(r, text, jt)
            else:
                body, reruns = judge_t2(r, text, jt, seed)
        except Exception as e:  # logged, can be rerun
            failures += 1
            print(f"[{r['run_id']} {r['task']}] FAILED: {e}")
            continue
        rec = {"run_id": r["run_id"], "blind_id": bid, "task": r["task"], "paper_id": r["paper_id"], "target": a.target,
               "judge": jname, "judge_model": jt["model"], "prompt_version": P.PROMPT_VERSION, "rubric_version": a.rubric_version,
               "ts": datetime.now(timezone.utc).isoformat(), "reruns": reruns, "labels_stripped": n_stripped, **body}
        (outdir / f"{r['run_id']}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        map_path.write_text(json.dumps(bmap, indent=1))
        print(f"[{r['run_id']} {r['task']}] judged (reruns {reruns}, labels stripped {n_stripped})", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Run harness for the reading-strategy prompt experiment (Part 1, prompt-only).

Zero third-party dependencies (stdlib only). Providers: openrouter (all hosted
models), openai-compatible (LM Studio), plus direct anthropic and gemini clients (currently unused).

Examples
  python harness/run.py list-prompts
  python harness/run.py run --target sonnet --dry-run          # Lean design (config/design.json)
  python harness/run.py run --target local --limit 5            # smoke test, first 5 pending jobs
  python harness/run.py run --target gpt --conditions C0,C2 --tasks T2 --papers all   # an ablation later

Prompt assembly (outline section 4):  [strategy block] + paper + task prompt.
C0 has an empty strategy block (task prompt only).
Each run appends one JSON line to runs/<target>.jsonl. Runs already logged
without error are skipped, so an interrupted run can simply be restarted.
"""
import argparse
import hashlib
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROMPTS = ROOT / "prompts"
TASKS_DIR = PROMPTS / "tasks"
PAPERS = ROOT / "data" / "papers"
PLANTED = ROOT / "data" / "planted"          # per docs/T4 section 3.1: <paper_id>-mod.txt
T2_KEYS = ROOT / "data" / "answer_keys" / "T2"
RUNS = ROOT / "runs"
CONFIG = ROOT / "config" / "models.json"
DESIGN = ROOT / "config" / "design.json"
OPENROUTER_URL = "https://openrouter.ai/api/v1"
TASKS = ["T1", "T2", "T3", "T4"]
T4_VARIANTS = ["modified", "control"]


# ---------------------------------------------------------------- env / config
def load_env(path=ROOT / ".env"):
    """Minimal .env loader. Existing environment variables win."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_config():
    return json.loads(CONFIG.read_text())


def load_design():
    return json.loads(DESIGN.read_text())


def resolve_target(cfg, name):
    t = dict(cfg["targets"][name])
    t["name"] = name
    t["model"] = os.environ.get(t["model_env"], "")
    t["api_key"] = os.environ.get(t.get("key_env", ""), "")
    if t["provider"] == "openrouter":
        t["base_url"] = os.environ.get("OPENROUTER_BASE_URL", OPENROUTER_URL).rstrip("/")
        t["token_param"] = "max_tokens"
    elif t.get("base_url_env"):
        t["base_url"] = os.environ.get(t["base_url_env"], "").rstrip("/")
    return t


# ---------------------------------------------------------------- prompts
def read_text(p):
    return Path(p).read_text(encoding="utf-8").strip()


def list_conditions():
    """C0 (empty block) plus every prompts/C*.md."""
    return ["C0"] + sorted(p.stem for p in PROMPTS.glob("C*.md") if p.stem != "C0")


def strategy_block(cond):
    if cond == "C0":
        return ""
    p = PROMPTS / f"{cond}.md"
    if not p.exists():
        raise FileNotFoundError(f"missing strategy block {p}")
    return read_text(p)


def approx_tokens(text):
    return max(1, len(text) // 4)  # rough; real counts come from the API usage field


def paper_text(paper_id, task, variant):
    if task == "T4" and variant == "modified":
        return read_text(PLANTED / f"{paper_id}-mod.txt")
    return read_text(PAPERS / f"{paper_id}.txt")


def task_text(paper_id, task, sample, seed):
    base = read_text(TASKS_DIR / f"{task}.md")
    if task != "T2":
        return base
    key = json.loads((T2_KEYS / f"{paper_id}.json").read_text())
    qs = [q["question"] for q in key["questions"]]
    # same shuffled order for every condition within one (paper, sample),
    # different across samples so no condition is favoured by order
    random.Random(f"{seed}|{paper_id}|{sample}").shuffle(qs)
    numbered = "\n".join(f"{i}. {q}" for i, q in enumerate(qs, 1))
    return base.replace("{QUESTIONS}", numbered)


def build_prompt(cond, paper_id, task, variant, sample, seed):
    parts = [strategy_block(cond), paper_text(paper_id, task, variant), task_text(paper_id, task, sample, seed)]
    return "\n\n".join(p for p in parts if p)


# ---------------------------------------------------------------- providers
def http_post(url, headers, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def call_anthropic(t, prompt, temperature, max_tokens, timeout):
    body = {"model": t["model"], "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}
    if temperature is not None:
        body["temperature"] = temperature
    d = http_post("https://api.anthropic.com/v1/messages",
                  {"x-api-key": t["api_key"], "anthropic-version": "2023-06-01"}, body, timeout)
    text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
    u = d.get("usage", {})
    return text, u.get("input_tokens"), u.get("output_tokens"), d.get("stop_reason"), {}


def call_openai(t, prompt, temperature, max_tokens, timeout):
    body = {"model": t["model"], "messages": [{"role": "user", "content": prompt}],
            t.get("token_param", "max_tokens"): max_tokens}
    if temperature is not None:
        body["temperature"] = temperature
    d = http_post(f"{t['base_url']}/chat/completions", {"Authorization": f"Bearer {t['api_key']}"}, body, timeout)
    ch = d["choices"][0]
    u = d.get("usage", {})
    extra = {}
    rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    if rt is not None:
        extra["reasoning_tokens"] = rt
    if d.get("provider"):  # OpenRouter: the upstream provider that served the call
        extra["served_provider"] = d["provider"]
    if d.get("model"):
        extra["served_model"] = d["model"]
    return ch["message"].get("content") or "", u.get("prompt_tokens"), u.get("completion_tokens"), ch.get("finish_reason"), extra


def call_gemini(t, prompt, temperature, max_tokens, timeout):
    gc = {"maxOutputTokens": max_tokens}
    if temperature is not None:
        gc["temperature"] = temperature
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": gc}
    d = http_post(f"https://generativelanguage.googleapis.com/v1beta/models/{t['model']}:generateContent",
                  {"x-goog-api-key": t["api_key"]}, body, timeout)
    cand = (d.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
    u = d.get("usageMetadata", {})
    thoughts = u.get("thoughtsTokenCount", 0) or 0
    out = (u.get("candidatesTokenCount") or 0) + thoughts
    extra = {"reasoning_tokens": thoughts} if thoughts else {}
    return text, u.get("promptTokenCount"), out, cand.get("finishReason"), extra


PROVIDERS = {"anthropic": call_anthropic, "openai": call_openai, "openrouter": call_openai, "gemini": call_gemini}


def call_with_retry(t, prompt, temperature, max_tokens, timeout, retries):
    fn = PROVIDERS[t["provider"]]
    for attempt in range(retries + 1):
        try:
            return fn(t, prompt, temperature, max_tokens, timeout)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:500]
            if e.code in (408, 429, 500, 502, 503, 529) and attempt < retries:
                time.sleep(min(60, 2 ** attempt * 2))
                continue
            raise RuntimeError(f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < retries:
                time.sleep(min(60, 2 ** attempt * 2))
                continue
            raise RuntimeError(f"network: {e}")


# ---------------------------------------------------------------- jobs
def run_id(target, cond, paper, task, variant, sample):
    s = f"{target}|{cond}|{paper}|{task}|{variant}|{sample}"
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def expand(arg, everything, lean=None):
    """'all' = everything available; 'lean' = the Lean design list; else a comma list."""
    if arg == "all":
        return everything
    if arg == "lean":
        return list(lean if lean is not None else everything)
    return [x.strip() for x in arg.split(",") if x.strip()]


def all_papers():
    return sorted(p.stem for p in PAPERS.glob("*.txt"))


def build_jobs(args):
    design = load_design()
    conds = expand(args.conditions, list_conditions(), design["conditions"])
    papers = expand(args.papers, all_papers())
    tasks = expand(args.tasks, TASKS, design["tasks"])
    control_conds = set(design["t4_control_conditions"])
    jobs = []
    for task in tasks:
        variants = T4_VARIANTS if task == "T4" else ["original"]
        for cond in conds:
            for paper in papers:
                for variant in variants:
                    if task == "T4" and variant == "modified" and not (PLANTED / f"{paper}-mod.txt").exists():
                        continue  # T4 runs only on the planted-error subset
                    if task == "T4" and variant == "control" and not args.t4_control_all and cond not in control_conds:
                        continue  # Lean design: control copies only for the conditions in the design file
                    for s in range(args.sample_offset, args.sample_offset + args.samples):
                        jobs.append({"cond": cond, "paper": paper, "task": task, "variant": variant, "sample": s})
    random.Random(args.seed).shuffle(jobs)  # seeded randomised run order
    return jobs


def done_ids(log):
    ids = set()
    if log.exists():
        for line in log.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not r.get("error"):
                ids.add(r["run_id"])
    return ids


# ---------------------------------------------------------------- run
def cmd_run(args):
    cfg = load_config()
    load_env()
    design = load_design()
    args.samples = design["samples"] if args.samples is None else args.samples
    args.seed = design["seed"] if args.seed is None else args.seed
    t = resolve_target(cfg, args.target)
    d = cfg["defaults"]
    temperature = d["temperature"] if args.temperature is None else (None if args.temperature < 0 else args.temperature)
    max_tokens = args.max_output_tokens or d["max_output_tokens"]
    timeout, retries = d["timeout_s"], d["retries"]

    jobs = build_jobs(args)
    log = (RUNS / args.out_tag if args.out_tag else RUNS) / f"{args.target}.jsonl"
    seen = done_ids(log)
    for j in jobs:
        j["run_id"] = run_id(args.target, j["cond"], j["paper"], j["task"], j["variant"], j["sample"])
    todo = [j for j in jobs if j["run_id"] not in seen]
    if args.limit:
        todo = todo[: args.limit]

    print(f"target={args.target} model={t['model'] or '(unset)'} provider={t['provider']} "
          f"jobs={len(jobs)} already_done={len(jobs) - len([j for j in jobs if j['run_id'] not in seen])} "
          f"to_run={len(todo)} temperature={temperature} max_output_tokens={max_tokens} seed={args.seed}")

    if args.dry_run:
        est = 0
        for j in todo:
            est += approx_tokens(build_prompt(j["cond"], j["paper"], j["task"], j["variant"], j["sample"], args.seed))
        print(f"dry run: ~{est:,} input tokens (chars/4 estimate) across {len(todo)} calls; no API calls made")
        for j in todo[:5]:
            print("  e.g.", j["cond"], j["paper"], j["task"], j["variant"], f"s{j['sample']}")
        return

    if not t["model"]:
        sys.exit(f"{t['model_env']} is not set in .env")
    if args.target != "local":
        if not t["api_key"]:
            sys.exit(f"{t['key_env']} is not set in .env")
    log.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def work(j):
        prompt = build_prompt(j["cond"], j["paper"], j["task"], j["variant"], j["sample"], args.seed)
        rec = {"run_id": j["run_id"], "ts": datetime.now(timezone.utc).isoformat(), "target": args.target,
               "provider": t["provider"], "model": t["model"], "condition": j["cond"], "paper_id": j["paper"],
               "task": j["task"], "variant": j["variant"], "sample": j["sample"], "seed": args.seed,
               "temperature": temperature, "max_output_tokens": max_tokens,
               "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
               "strategy_tokens_est": approx_tokens(strategy_block(j["cond"])) if j["cond"] != "C0" else 0}
        t0 = time.monotonic()
        try:
            text, tin, tout, stop, extra = call_with_retry(t, prompt, temperature, max_tokens, timeout, retries)
            rec.update(output=text, input_tokens=tin, output_tokens=tout, stop_reason=stop, error=None, **extra)
        except Exception as e:  # logged, rerun later
            rec.update(output=None, input_tokens=None, output_tokens=None, stop_reason=None, error=str(e))
        rec["latency_s"] = round(time.monotonic() - t0, 3)
        with lock:
            with log.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(f"[{rec['condition']} {rec['paper_id']} {rec['task']} s{rec['sample']}] "
                  f"{'ERR ' + rec['error'][:80] if rec['error'] else str(rec['output_tokens']) + ' out tok'} {rec['latency_s']}s",
                  flush=True)

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        list(ex.map(work, todo))


def cmd_list_prompts(args):
    for c in list_conditions():
        text = strategy_block(c)
        print(f"{c}: {len(text)} chars, ~{approx_tokens(text) if text else 0} tokens (chars/4 estimate)")
    if len(list_conditions()) == 1:
        print("no prompts/C*.md files yet (C0 is implicit: empty strategy block)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-prompts").set_defaults(fn=cmd_list_prompts)
    r = sub.add_parser("run")
    r.add_argument("--target", required=True, choices=sorted(load_config()["targets"]))
    r.add_argument("--conditions", default="lean", help="comma list, 'lean' (design file) or 'all' (every prompt file)")
    r.add_argument("--tasks", default="lean", help="comma list of T1..T4, 'lean' (design file) or 'all'")
    r.add_argument("--papers", default="all", help="comma list of paper ids or 'all'")
    r.add_argument("--samples", type=int, default=None, help="default from config/design.json")
    r.add_argument("--seed", type=int, default=None, help="global seed; default from config/design.json (set in PREREGISTRATION.md)")
    r.add_argument("--out-tag", default="", help="write to runs/<tag>/<target>.jsonl (use 'pilot' for pilot runs)")
    r.add_argument("--sample-offset", type=int, default=0, help="first sample index (use 1 for a fresh re-pilot)")
    r.add_argument("--t4-control-all", action="store_true", help="also run T4 control copies for every condition (ablations)")
    r.add_argument("--temperature", type=float, default=None, help="override config; negative = omit the parameter")
    r.add_argument("--max-output-tokens", type=int, default=None)
    r.add_argument("--workers", type=int, default=1, help="parallel calls; keep 1 for the local model")
    r.add_argument("--limit", type=int, default=0, help="run only the first N pending jobs (pilot / smoke test)")
    r.add_argument("--dry-run", action="store_true")
    r.set_defaults(fn=cmd_run)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

"""Shared T2 helpers: key loading, reconstructing the question order shown to the model, parsing numbered answers."""
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_t2_key(pid, root=None):
    root = ROOT if root is None else root  # looked up at call time so tests can patch ROOT
    return json.loads((Path(root) / "data" / "answer_keys" / "T2" / f"{pid}.json").read_text(encoding="utf-8"))


def presented_order(key, seed, pid, sample):
    """Questions in the order the harness showed them (same seeded shuffle as harness/run.py task_text)."""
    qs = [q["question"] for q in key["questions"]]
    random.Random(f"{seed}|{pid}|{sample}").shuffle(qs)
    by_text = {q["question"]: q for q in key["questions"]}
    return [(i, by_text[t]) for i, t in enumerate(qs, 1)]


_MARK = re.compile(r"(?m)^[ \t]*(?:\*\*|__)?(\d{1,2})(?:\*\*|__)?[.):][ \t]*")


def parse_numbered(output):
    """Split a numbered answer list into {n: text}. Only markers that continue the sequence 1, 2, 3... count."""
    marks, expect = [], 1
    for m in _MARK.finditer(output or ""):
        if int(m.group(1)) == expect:
            marks.append((expect, m.start(), m.end()))
            expect += 1
    out = {}
    for i, (n, _, end) in enumerate(marks):
        stop = marks[i + 1][1] if i + 1 < len(marks) else len(output)
        out[n] = output[end:stop].strip()
    return out


def candidate_answers(output, key, seed, pid, sample):
    """{qid: answer text or None}; None when the numbered list could not be matched."""
    order = presented_order(key, seed, pid, sample)
    parsed = parse_numbered(output)
    return {q["qid"]: parsed.get(n) for n, q in order}

"""Shared helpers for the key/log validation scripts (stdlib only)."""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPER_ID_RE = re.compile(r"^(emp|the|rev|rep)-\d{2}$")
CATEGORY_PREFIX = {"empirical": "emp", "theory": "the", "review": "rev", "report": "rep"}
MAX_QUOTE_WORDS = 25
FUZZY_MIN = 0.8


class Report:
    def __init__(self):
        self.errors, self.warnings = [], []

    def err(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)


def norm(s):
    """Lowercase, unify quotes, drop markdown emphasis and punctuation, collapse whitespace."""
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("*", "").replace("_", " ")
    return re.sub(r"[^\w]+", " ", s).strip()


def word_count(s):
    return len(s.split())


def load_text(path):
    p = Path(path)
    return p.read_text(encoding="utf-8") if p.exists() else None


def quote_match(norm_text, quote):
    """Return fuzzy match ratio 0..1: 1.0 if the normalized quote is a substring,
    else the fraction of its 4-word shingles that occur in the text."""
    q = norm(quote)
    if not q:
        return 0.0
    padded = f" {norm_text} "
    if f" {q} " in padded:
        return 1.0
    w = q.split()
    if len(w) < 4:
        return 0.0
    shingles = [" ".join(w[i:i + 4]) for i in range(len(w) - 3)]
    return sum(f" {s} " in padded for s in shingles) / len(shingles)


def check_quote(rep, where, quote, norm_text, allow_empty=False):
    """Validate one evidence quote: <=25 words, present in the paper text."""
    if not quote or not quote.strip():
        if not allow_empty:
            rep.err(f"{where}: empty quote")
        return
    n = word_count(quote)
    if n > MAX_QUOTE_WORDS:
        rep.err(f"{where}: quote has {n} words (max {MAX_QUOTE_WORDS})")
    if norm_text is None:
        return
    r = quote_match(norm_text, quote)
    if r < FUZZY_MIN:
        rep.err(f"{where}: quote not found in paper text (match {r:.2f})")
    elif r < 1.0:
        rep.warn(f"{where}: quote only fuzzy-matches the paper text ({r:.2f})")


def paper_tokens(root, paper_id, text, rep):
    """Token count from data/papers.csv if present, else a rough estimate (words x 1.33)."""
    csv_path = Path(root) / "data" / "papers.csv"
    if csv_path.exists():
        with csv_path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("paper_id") == paper_id and row.get("tokens"):
                    try:
                        return int(float(row["tokens"]))
                    except ValueError:
                        pass
    est = int(len(text.split()) * 1.33) if text else 0
    rep.warn(f"no token count for {paper_id} in data/papers.csv; using estimate ~{est}")
    return est


def require_fields(rep, obj, fields, where):
    missing = [f for f in fields if f not in obj]
    for f in missing:
        rep.err(f"{where}: missing field '{f}'")
    return not missing


def run_validator(kind, subdir, validate, manual_checks, argv=None):
    """Common CLI. validate(root, path, data, text, rep) fills the Report."""
    ap = argparse.ArgumentParser(description=f"Validate {kind} files.")
    ap.add_argument("paper_ids", nargs="*", help="paper ids to check (default: all files)")
    ap.add_argument("--root", default=str(ROOT), help="project root (default: repo root)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    d = root / subdir
    files = sorted(d.glob("*.json")) if not a.paper_ids else [d / f"{p}.json" for p in a.paper_ids]
    if not files:
        print(f"no {kind} files found in {d}")
        return 0
    bad = 0
    for path in files:
        rep = Report()
        pid = path.stem
        if not path.exists():
            rep.err(f"file not found: {path}")
            data, text = None, None
        else:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                rep.err(f"invalid JSON: {e}")
                data = None
            text = load_text(root / "data" / "papers" / f"{pid}.txt")
            if text is None:
                rep.err(f"paper text missing: data/papers/{pid}.txt")
        if data is not None:
            if data.get("paper_id") != pid:
                rep.err(f"paper_id '{data.get('paper_id')}' does not match file name '{pid}'")
            if not PAPER_ID_RE.match(pid):
                rep.err(f"file name '{pid}' does not match <emp|the|rev|rep>-NN")
            validate(root, path, data, text, rep)
        status = "FAIL" if rep.errors else "ok"
        bad += bool(rep.errors)
        print(f"[{status}] {path.name}: {len(rep.errors)} error(s), {len(rep.warnings)} warning(s)")
        for m in rep.errors:
            print(f"    ERROR   {m}")
        for m in rep.warnings:
            print(f"    warning {m}")
    print(f"\n{len(files) - bad}/{len(files)} {kind} files passed.")
    print("Not automated (check by hand): " + "; ".join(manual_checks))
    return 1 if bad else 0

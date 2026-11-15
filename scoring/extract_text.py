#!/usr/bin/env python3
"""Fixed PDF-to-text pipeline for the four frozen papers (protocol section 2).

One tool and one setting for every paper: `pdftotext -enc UTF-8` (reading order, no -layout).
Then only mechanical clean-up that is listed in data/EXTRACTION.md:
  - page numbers, running headers/footers and publisher banners
  - manuscript line numbers (emp-01)
  - supplementary figure pages and supplementary tables after the references (emp-01)
Headings are marked up from the explicit lists in HEADINGS below, which were checked by hand
against `--outline` output. Nothing else is edited.

Usage:
  python3 scoring/extract_text.py --outline the-01     # show heading candidates in the cleaned text
  python3 scoring/extract_text.py --write all          # write data/papers/<id>.txt
"""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIG = ROOT / "data" / "originals"
OUT = ROOT / "data" / "papers"
PAPERS = ["the-01", "emp-01", "rev-01", "rep-01"]

BANNERS = {
    "emp-01": [r"^bioRxiv preprint doi:", r"^preprint \(which was not certified", r"^perpetuity\. It is made available"],
    "rev-01": [r"^PLOS Neglected Tropical Diseases \| https://doi\.org/"],
    "rep-01": [r"^EN$"],  # page footer
}
# Heading rules per paper: (regex on the stripped line, markdown level). Checked by hand against --outline.
H = re.compile
HEADINGS = {
    "the-01": [(H(r"^(Abstract|References|Appendix)$"), 2),
               (H(r"^(1 Introduction|2 Distributional balance and estimation error|3 Pairwise exchange sampling|4 Numerical evaluation|5 Conclusion)$"), 2),
               (H(r"^(2\.[1-4] [A-Z].*|3\.[1-3] [A-Z].*|4\.1 Uniform populations|4\.2 Meuse population|4\.3 Variance estimation)$"), 3),
               (H(r"^Proof of (Theorem|Proposition) \d$"), 3)],
    "emp-01": [(H(r"^(ABSTRACT|INTRODUCTION|RESULTS|DISCUSSION|MATERIALS AND METHODS|AUTHORS CONTRIBUTIONS|ACKNOWLEDGMENTS|CONFLICT OF INTEREST|REFERENCES|FIGURE LEGENDS)$"), 2),
               (H(r"^(Stress intensity determines the form of anxiety|A downstream dopaminergic component of DRN-dependent anxiety|Conclusion|Animals|Hydrocortisone treatment|Chemogenetic DRN ablation|Drugs|Swimming plus-maze test|Immunohistochemistry|Confocal microscopy|Experimental design|Experiment [123]|Data analysis|Behavioral data|Whole-brain activity mapping|Image registration and preprocessing|MAP-map generation|Regional quantification|Random Forest and pattern analysis)$"), 3),
               (H(r"^Experiment \d: [A-Z]"), 3)],
    "rev-01": [(H(r"^(Abstract|Background|Methodology/principal findings|Conclusions/significance|Author summary|Supporting information|Acknowledgments|Author contributions|References)$"), 2),
               (H(r"^\d\. [A-Z].{2,140}$"), 2), (H(r"^\d\.\d\. [A-Z].{2,140}$"), 3)],
    "rep-01": [(H(r"^(EXPLANATORY MEMORANDUM|Whereas:)$"), 2), (H(r"^\d\. [A-Z][A-Z ,\-]+$"), 2),
               (H(r"^Chapter [IVX]+$"), 2), (H(r"^Article \d+$"), 3)],
}
# Title lines to join into one '# ' heading (first line text, number of lines).
TITLE = {"rep-01": ("Proposal for a", 5),
         "the-01": ("Unequal-probability distributional balance and the", 2),
         "emp-01": ("Serotonergic anxiety is a stress intensity-dependent state mediated by dopaminergic", 2)}
# Hand fixes, each logged in data/EXTRACTION.md: exact line -> replacement line.
FIXES = {"the-01": [("4.3 Lead", "Lead"), ("5.56 Variance estimation", "4.3 Variance estimation")]}
# Re-join runs of >=3 consecutive very short lines (pdftotext puts one word per line in justified text).
JOIN_SHORT = {"emp-01"}
# Cut the text at the first line equal to this (drops figure pages and supplementary tables).
CUT_AT = {"emp-01": "GRAPHICAL ABSTRACT"}
# headings printed as "1" on one line and the title on the next: per-paper regex (number, title)
MERGE_NUMBERED = {"the-01": r"(?m)^(\d+(?:\.\d+)*)\n\n([A-Z][^\n]{2,70})\n",
                  "rep-01": r"(?m)^(\d\.)\n\n([A-Z][A-Z ,\-]{3,70})\n"}


def pdftotext_bin():
    p = shutil.which("pdftotext") or "/opt/homebrew/bin/pdftotext"
    if not Path(p).exists():
        sys.exit("pdftotext not found (brew install poppler)")
    return p


def tool_version():
    r = subprocess.run([pdftotext_bin(), "-v"], capture_output=True, text=True)
    return (r.stderr or r.stdout).strip().splitlines()[0]


def extract_pages(pid):
    r = subprocess.run([pdftotext_bin(), "-enc", "UTF-8", str(ORIG / f"{pid}.pdf"), "-"],
                       capture_output=True, text=True, check=True)
    pages = r.stdout.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


def clean(pid):
    pats = [re.compile(p) for p in BANNERS.get(pid, [])]
    out_lines = []
    expected = 1  # manuscript line counter (emp-01)
    for page in extract_pages(pid):
        lines = [ln for ln in page.split("\n") if not any(p.search(ln.strip()) for p in pats)]
        # trailing page number: last non-empty line that is only digits
        for i in range(len(lines) - 1, -1, -1):
            if lines[i].strip():
                if re.fullmatch(r"\d{1,3}", lines[i].strip()) and pid != "emp-01":
                    lines[i] = ""
                break
        for ln in lines:
            s = ln.strip()
            if any(p.search(s) for p in pats):
                continue
            if pid == "emp-01" and re.fullmatch(r"\d{1,4}", s):
                n = int(s)
                if 0 <= n - expected <= 3:  # sequential line number, tolerate a few skipped numbers
                    expected = n + 1
                    continue
            out_lines.append(ln.rstrip())
    text = "\n".join(out_lines)
    cut = CUT_AT.get(pid)
    if cut:
        lines = text.split("\n")
        idx = next((i for i, l in enumerate(lines) if l.strip() == cut), None)
        if idx is None:
            sys.exit(f"{pid}: cut marker '{cut}' not found")
        text = "\n".join(lines[:idx])
    text = re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"
    if pid in MERGE_NUMBERED:
        text = re.sub(MERGE_NUMBERED[pid], r"\1 \2\n", text)
    lines = text.split("\n")
    for old, new in FIXES.get(pid, []):
        hits = [i for i, l in enumerate(lines) if l.strip() == old]
        if len(hits) != 1:
            sys.exit(f"{pid}: fix '{old}' matched {len(hits)} lines")
        lines[hits[0]] = new
    if pid in JOIN_SHORT:
        out, run = [], []
        for l in lines + [""]:
            if l.strip() and len(l.strip()) <= 16:
                run.append(l.strip())
                continue
            if len(run) >= 3:
                out.append(" ".join(run))
            else:
                out.extend(run)
            run = []
            out.append(l)
        lines = out[:-1]
    return "\n".join(lines)


def mark_headings(pid, text):
    lines = text.split("\n")
    if pid in TITLE:
        first, n = TITLE[pid]
        i = next(i for i, l in enumerate(lines) if l.strip() == first)
        lines[i:i + n] = ["# " + " ".join(l.strip() for l in lines[i:i + n])]
    out = []
    for ln in lines:
        s = ln.strip()
        lvl = next((lv for rx, lv in HEADINGS.get(pid, []) if rx.match(s)), 0) if not s.startswith("# ") else 0
        out.append(("#" * lvl + " " + s) if lvl else ln)
    return "\n".join(out)


def outline(pid):
    lines = clean(pid).split("\n")
    for i, l in enumerate(lines):
        s = l.strip()
        if not (3 <= len(s) <= 90) or s.endswith((".", ",", ";", ":")) or not (s[0].isupper() or s[0].isdigit()):
            continue
        prev_blank = i == 0 or not lines[i - 1].strip()
        next_text = i + 1 < len(lines) and lines[i + 1].strip()
        if prev_blank and next_text and sum(c.isdigit() for c in s) <= len(s) // 3:
            print(f"{i + 1:5d}  {s}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outline", metavar="ID")
    ap.add_argument("--write", metavar="ID|all")
    a = ap.parse_args()
    if a.outline:
        outline(a.outline)
    elif a.write:
        OUT.mkdir(parents=True, exist_ok=True)
        for pid in (PAPERS if a.write == "all" else [a.write]):
            text = mark_headings(pid, clean(pid))
            (OUT / f"{pid}.txt").write_text(text, encoding="utf-8")
            print(f"{pid}: {len(text.split())} words -> data/papers/{pid}.txt")
        print("pdftotext:", tool_version())
    else:
        ap.print_help()


if __name__ == "__main__":
    main()

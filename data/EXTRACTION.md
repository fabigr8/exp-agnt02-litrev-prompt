# Text extraction record (protocol section 2)

Script: `scoring/extract_text.py` (run `python3 scoring/extract_text.py --write all`). Tool: `pdftotext` from poppler 26.11.0 (Homebrew), `-enc UTF-8`, default reading order, no `-layout`. Originals are in `data/originals/` (git-ignored; the EU PDF also appears in earlier commits). Output: `data/papers/<id>.txt`, hashed in `data/papers.csv`. Dated 2026-11-15.

## Mechanical clean-up (all papers)

- Trailing page number on each page removed (not for `emp-01`, which has line numbers instead).
- Runs of 3 or more blank lines collapsed to 2.

## Per paper

| Paper | Removed | Hand fixes (exact line replacements) | Known problems |
|-------|---------|--------------------------------------|----------------|
| the-01 | page numbers; "1" + blank + title merged into "1 Introduction"-style headings | `4.3 Lead` -> `Lead`; `5.56 Variance estimation` -> `4.3 Variance estimation` (a table column had displaced the section number) | Tables 1-3 extract in scrambled reading order; some equations are linearised; lone `#` lines are literal `#` symbols from the text, not headings |
| emp-01 | bioRxiv banner (3 lines per page); manuscript line numbers (sequential counter); everything from "GRAPHICAL ABSTRACT" on (figure pages and supplementary tables, ~4.5k words); one-word-per-line runs re-joined | none | Figure legends and references kept; supplementary tables and figures are not in the frozen text, so no question may depend on them; a lone `#` line is a literal symbol |
| rev-01 | PLOS running footer (22 lines) | none | Wide tables extract column by column and read poorly |
| rep-01 | `EN` page footers; page numbers; "1." + blank + CAPS title merged into numbered headings | none | Footnote texts are not cleanly separated from the body; about 60 stray footnote-marker numbers remain; legal structure (memorandum, recitals, articles) |

Headings are marked with `#`/`##`/`###` from explicit per-paper rules in the script, checked against the section lists. A few subsection titles that wrap over two lines (for example "Experiment 1: ..." in `emp-01`) are marked on their first line only.

## Not done / still to check by hand

- Protocol section 2 step 5 asks for a manual check of every paper. So far this was a structural check (heading lists, leftover number-only lines, odd characters, word counts, tail and head of each file), not a read-through. Read at least the abstract, one results section and the tables of each paper before writing keys.
- Token counts are estimates (words x 1.33), not tokenizer counts.
- Questions in T2 and key items in T3 must avoid the table-dependent content flagged above.

## Freeze status

- 2026-11-15: paper texts frozen as tag `papers-v1.0` (hashes in `data/papers.csv`). No edits to `data/papers/` without a version bump and a changelog line here. `dataset-v1.0` is reserved for the complete dataset (texts + T2/T3 keys + T4 planted logs).

# Answer key and planted-error changelog

## v1.0, 2026-11-15

- Papers: frozen as `papers-v1.0` (hashes in `data/papers.csv`).
- T2 keys (`T2/<id>.json`), T3 keys (`T3/<id>.json`) and T4 logs with modified texts (`data/planted/<id>.json`, `<id>-mod.txt`) for the-01, emp-01, rev-01, rep-01 were drafted by Claude subagents from the frozen paper text, validated with `scoring/validate_T2.py`, `validate_keys.py` and `validate_T4.py` (0 errors), and committed as `1629c3f`.
- The experimenter reviewed them and reported (in chat) that they are fine. The files are unchanged since `1629c3f`: `author` fields still read `claude-draft` and the notes fields still say "DRAFT by Claude for human review". This is recorded here instead of editing the frozen files.
- Not done: the second-reader check on 30% of questions and keys; the closed-book probe (optional, see `PREREGISTRATION.md`). Keys were written before any model output existed.
- Known weaknesses (from the draft reports): some synthesis questions cite a quote from only one of their two sections; `the-01` has one `definitions_assumptions` item and one item whose number comes from a scrambled table; `rep-01` T3 has no recital items; `emp-01` and `rep-01` use a caveat-like sentence as the limitations item.

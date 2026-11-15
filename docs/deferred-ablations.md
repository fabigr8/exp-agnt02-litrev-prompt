# Deferred ablations and dropped design parts

Written 2026-11-15 when the design was cut to the **Lean** design (see `PREREGISTRATION.md`). Nothing here is run in stage 1. Everything is kept so it can be added later, for one model or all, without redesigning. The prompt blocks for the dropped conditions already exist in `prompts/`.

Rule for adding any of this later: decide it **before** looking at stage-1 results, and write the decision and date in `PREREGISTRATION.md`. Choosing extras because stage 1 looked interesting is peeking; report such additions as exploratory.

## 1. What the Lean design keeps

| Item | Lean design |
|------|-------------|
| Conditions | C0 baseline, C9 generic, CF filler, C1 SQ3R, C7 THIEVES, C8 SPE |
| Tasks | T2 held-out QA, T3 key-fact extraction, T4 planted errors (modified copies for all conditions, control copies for C0 and C1) |
| Papers | 4 (1 per category: empirical, theory, review, long report), fresh papers from 2026-11-02 to 2026-11-15 |
| Samples | 2 per paper x condition x task |
| Models | Haiku 5.5, Sonnet 5.5, GPT-5.6 Luna, Gemini 4 Argon (all via OpenRouter), one local model (LM Studio). Each model is compared only with itself. |
| Calls | 6 conditions x 4 papers x 2 samples x (T2 + T3) = 96, plus T4 = 48 + 16 control = 64; total 160 per model, 800 for 5 models, plus judge calls |

## 2. Dropped conditions (ablations)

| ID | What it is | Question it would answer | Cost to add (per model, Lean sizes: 4 papers, 2 samples, T2+T3+T4 modified) | Priority |
|----|-----------|--------------------------|------------------------------------------|----------|
| C2 | SQ3R without Recite | Does the Recite step matter? | ~24 | High: cheapest clean ablation of a named step |
| CS | SQ3R steps in reverse order | Does step order matter, or only the presence of the steps? | ~24 | High: tests whether the structure itself carries the effect |
| C3 | SQ4R (adds Record) | Does adding a note-taking step help over SQ3R? | ~24 | Medium |
| C4 | PQ4R (Preview, Question, Read, Reflect, Recite, Review) | Does Reflect help? Compares with C1 and C3 | ~24 | Medium |
| C5 | P2R (Preview, Read, Review) | Is a shorter, 3-step method as good as the 5-step ones? | ~24 | Medium |
| C6 | KWL (adapted: "Know" becomes expected content from the title and abstract) | Does prediction-before-reading help? Note the adaptation changes the method | ~24 | Low-medium: interesting for the post, weakest link to the original method |
| SOAR | Survey, Organize, Anticipate, Review | Near-duplicate of P2R/SQ3R | not written | Skip; mention in the post |

"~24" = 4 papers x 2 samples x 3 tasks. T4 control copies are not added for dropped conditions unless the false-positive rate is itself the question.

Suggested add-order if budget appears: C2 and CS first (they test why SQ3R works), then C5 (does fewer steps do the same), then C3/C4/C6.

## 3. Dropped tasks

| Task | Why dropped | How to add back |
|------|-------------|-----------------|
| T1 summary | Most judge calls and the least checkable signal; the 0-2 rubric (D1-D4) is the softest part of the scoring | Run a handful of unscored summaries side by side for a blog illustration; for a scored run use `docs/judge-rubric-T1-T3.md` (judge prompt and rubric already drafted) |

## 4. Dropped samples and scale

- **Third sample:** the original design used 3 samples per cell. Two give a visible run-to-run difference but not a variance estimate. Adding a third is +50% calls.
- **More papers:** the original design used 4 papers per category (16). The Lean design uses 1 per category, so results are four case studies, not category-level findings. If more papers are added later, pre-register that they will be added regardless of stage-1 results, and keep the same selection protocol (`data/SEARCH_PROTOCOL.md`).
- **Contamination:** fresh papers (published after 2026-11-02) replace the closed-book contamination probe as the main control. The probe (`docs/paper-selection-and-answer-key-protocol.md` section 1.5) can still be run cheaply as a check.

## 5. Dropped analysis

- Category-level breakdown (RQ3) and per-condition variance estimates: not supported with 1 paper per category and 2 samples.
- Second judge on a 20% subset (Opus 5.5) for the self-preference check: optional now, because the judge mapping already uses a different provider family where possible. Add it if a result depends on judge choice.
- Human spot-check of 10-15% of judged outputs: shrinks to a spot-check of a fixed small number of outputs per task. Decide the number before the pilot.

## 6. Part 2 (agent harness), unchanged and deferred

Three-Pass (Keshav) and Cornell with a notes tool, and enforced-skim THIEVES. Needs a separate harness and is not part of the first blog post. It would answer RQ4 and RQ5. Start here after the Lean results, using the same papers, tasks and scoring.

## 7. Open questions this raises (not answered by the Lean design)

- RQ2 (does the name matter or only "be systematic"?) is only partly answered: C0 vs C9 vs CF separates length and generic instruction from structure, but cannot tell which named method works best on which paper type.
- RQ3 (document type) and RQ4/RQ5 (Part 2) are not addressed.

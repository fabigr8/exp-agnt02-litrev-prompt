# Pre-registration (DRAFT, not frozen)

Fill every `TBD` and commit with tag `prereg-v1.0` **before the pilot is run**. After that, changes need a dated changelog entry at the bottom. This file supersedes the sizes in `docs/` (the docs describe the original, larger design). What was dropped and how to add it back: `docs/deferred-ablations.md`.

## Design: Lean (decided 2026-11-15)

| Item | Value |
|------|-------|
| Conditions | C0 baseline, C9 generic skim-then-read, CF length-matched filler, C1 SQ3R, C7 THIEVES, C8 SPE |
| Tasks | T2 held-out QA, T3 key-fact extraction, T4 planted errors |
| T4 copies | modified papers for all 6 conditions; unmodified control copies for C0 and C1 only |
| Papers | 4: one empirical, one theory, one review, one long report; each from a different domain; first posted on or after 2026-09-01 (`data/SEARCH_PROTOCOL.md`) |
| Samples | 2 per paper x condition x task |
| Calls per model | 160 (T2 48, T3 48, T4 64), plus judge calls. 4 hosted models + 1 local model, about 800 test calls |
| Analysis | Descriptive, per paper and per condition, each model compared only with itself. Four case studies; no category-level or significance claims. Report C0 vs C9 vs CF to separate structure from the generic instruction |
| Dropped | C2-C6, CS, SOAR, T1 as a scored task, third sample, 16-paper design, Part 2 (see the deferred doc) |

## Models (all hosted models through OpenRouter, one API key; local via LM Studio)

| Target key | Model slug | Notes |
|------------|------------|-------|
| `haiku` | `anthropic/claude-haiku-5.5` | slug from the OpenRouter page URL |
| `sonnet` | `anthropic/claude-sonnet-5.5` | |
| `gpt` | `openai/gpt-5.6-luna` | |
| `gemini` | `google/gemini-4-argon` | |
| `local` | TBD (name loaded in LM Studio) | OpenAI-compatible server on localhost |

Slugs were copied from the URLs you gave and are not yet confirmed against the pages. Every run log line records the requested model and, for OpenRouter, the model and upstream provider that actually served the call. OpenRouter may route to different upstream providers over time; check this in the logs before comparing runs.

## Judges (scoring phase; used for T3 and T4, and for T2 questions marked rubric or llm_judge)

- Haiku and Sonnet outputs: judged by Gemini 4 Argon.
- GPT and local outputs: judged by Sonnet 5.5.
- Gemini output: **undecided** (TBD). Gemini judging itself would be self-judging.
- Optional second judge on a small subset: Opus 5.5 (`anthropic/claude-opus-5.5`, slug unconfirmed).

## Still to decide

| Item | Value | Notes |
|------|-------|-------|
| Local model name | TBD | |
| Judge for the Gemini target | TBD | |
| Global seed | TBD | `config/design.json` has seed 0 as a placeholder |
| Temperature | TBD (config default 0.7) | Judge: 0. Some models may ignore or reject it |
| Max output tokens | TBD (config default 4096) | Same for all conditions within a model |
| Agreement thresholds | weighted kappa >= 0.6; T3 recall correlation >= 0.8 | Suggested values; confirm. Applied to a fixed small human-scored set (size TBD, decide before the pilot) |
| Model training cut-off dates | TBD | Record each model's vendor-stated cut-off; papers must post-date them for the freshness control to hold |
| Contamination rule | Fresh papers (first posted >= 2026-09-01) are the main control; closed-book probe optional | If run: flag a paper when closed-book T2 accuracy > 50% |
| C0 wording | T1 task text "Read this paper and summarize it." is not used in the Lean design | C0 gets only the task prompt for T2-T4 |
| Stage 2 | Optional | If more papers or ablations are added later, decide before seeing stage-1 results and record it here |

## Changelog

- 2026-11-15: Lean design adopted (cut from 10 conditions, 4 tasks, 3 samples, 16 papers). OpenRouter adopted as the API provider for hosted models. Earlier draft decisions (direct Anthropic/OpenAI/Google APIs, 4 papers per category, 3 samples) are superseded.
- 2026-11-15: Paper window relaxed to first posted on or after 2026-09-01 (see `data/SEARCH_PROTOCOL.md` v1.3).

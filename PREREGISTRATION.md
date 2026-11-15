# Pre-registration (DRAFT, not frozen)

Fill every `TBD` and commit with tag `prereg-v1.0` **before the pilot is run**. After that, changes need a dated changelog entry at the bottom.

## Decisions already made (from handover)

- Part 1 conditions: C0-C9, optional controls CF (length-matched filler) and CS (scrambled order).
- Part 2: Three-Pass, Cornell with notes tool, enforced-skim THIEVES.
- SOAR dropped as a near-duplicate of P2R/SQ3R (mention in post).
- Tasks: T1 summary, T2 held-out QA, T3 key-fact extraction, T4 planted errors (8 papers).
- Dataset: 4 categories, 4-5 papers each.

## Decided 2026-11-15

- Test targets: Haiku 5.5, Sonnet 5.5, a ChatGPT/OpenAI model, a Gemini model, and a local model via LM Studio. Each target is its own run, and conditions are compared only within the same target (Haiku vs Haiku, Sonnet vs Sonnet, and so on). No cross-model ranking.
- All runs go through API keys in `.env` (template: `.env.example`). Exact model IDs are pinned there and recorded in every run log line.
- Primary judges: Anthropic targets (Haiku, Sonnet) are judged by a Gemini model; the OpenAI target and the local target are judged by Sonnet 5.5.
- Second judge on the 20% subset: Opus 5.5 (the option "Fable 5.2 or Opus 5.5, whichever isn't primary" left a choice, since neither is a primary judge; Opus is the cheaper one).
- Samples: 3 per paper x condition x task. Papers: 4 per category (16 total).

## Still to decide

| Item | Value | Notes |
|------|-------|-------|
| OpenAI model ID | TBD | The name "Luna" is not one I can map to a model ID; fill `OPENAI_MODEL` |
| Gemini test model ID and Gemini judge ID | TBD | "Gemini 4" is not a model I can confirm; fill `GEMINI_MODEL` and `GEMINI_JUDGE_MODEL` |
| Judge for the Gemini test target | TBD | Not specified. If the Gemini judge also judges the Gemini target, that is self-judging; pick another judge |
| Local model name | TBD | Whatever is loaded in LM Studio; fill `LMSTUDIO_MODEL` |
| Temperature (test models) | TBD (config default 0.7) | Judge: 0. Some newer models may reject the parameter; the harness can omit it |
| Max output tokens | TBD (config default 4096) | Same for all conditions within a target |
| Agreement thresholds | weighted kappa >= 0.6; T3 recall correlation >= 0.8 | Suggested values from the rubric doc; confirm |
| Contamination rule | Flag if closed-book accuracy on T2 > 50%; replace the paper | Or "keep and report": choose one |
| Global seed | TBD | |
| C0 wording | TBD | Outline says "Read this paper and summarize it." for T1; for T2-T4 the baseline gets only the task instruction |
| Primary analysis | Per-condition mean with CI, effect size vs. C0, C9 and CF; no significance claims | |

## Changelog

(none)

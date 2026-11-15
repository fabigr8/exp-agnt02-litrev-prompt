# Pilot plan

Status: draft v0.1, written 2026-11-15 after `dataset-v1.0`. Applies to the Lean design in `PREREGISTRATION.md`. Replaces the pilot description in `docs/judge-rubric-T1-T3.md` section 6, which assumed T1 and a larger design.

## 1. What the pilot is for

1. **Plumbing:** every target (haiku, sonnet, gpt, gemini, local) answers through the harness, the model slugs are valid, token counts and latency are logged, and the provider that served each OpenRouter call is recorded.
2. **Cost and limits:** measured tokens per call and a projected cost for the main run; outputs are not cut off (`stop_reason`), and the local model's context fits the longest paper (`rep-01`, ~48k tokens).
3. **Judge validity:** each judge model (Gemini for the Haiku and Sonnet outputs, Sonnet for the GPT and local outputs) agrees with a blind human on T2, T3 and T4 labels well enough to use.
4. **Freeze:** after one revision round at most, tag the rubric and judge prompts `rubric-v1.0` and the pre-registration `prereg-v1.0`, then start the main run.

Pilot outputs are **not** used in the main analysis. They are only used to tune the rubric, so using them for results would leak the tuning.

## 2. Pilot design

| Part | Target (judge) | Papers | Conditions | Tasks | Samples | Calls |
|------|----------------|--------|------------|-------|---------|-------|
| Smoke test | each of the 5 targets | the-01 | C0 | T2 | 1 (3 calls per target for token/latency check) | ~15, plus 1 local call on rep-01 for the context test |
| Pilot A | haiku (Gemini judge) | the-01, emp-01 | C0, C1, C7, C9 | T2, T3, T4 (modified copies; plus T4 control copies for C0 and C1 per the design file) | 1 | 28 (checked with `--dry-run`) |
| Pilot B | gpt (Sonnet judge) | the-01, emp-01 | C0, C1 | T3, T4 (modified copies; plus T4 control copies for C0 and C1) | 1 | 12 |

Why these choices: `the-01` and `emp-01` are the two shortest papers (cheapest), one theory and one empirical, and each has clean prose for T2/T3. C0, C1, C7, C9 cover baseline, a long structured prompt, a skim-style prompt and the generic instruction. Two judge/target pairs are needed because the main run uses two different judge models. About 40 test calls and about 30 judge calls in total.

## 3. Human scoring (blind)

- **Set:** Pilot A: 8 T3 outputs, 8 T4 outputs, 8 T2 outputs (only the questions scored by `rubric` or `llm_judge`; exact and numeric-tolerance questions are scored by code). Pilot B: 4 T3 and 4 T4 outputs. About 32 outputs, an estimated 2-3 hours of your time. (This also fixes the "human-scored set size" open item.)
- **Blinding:** outputs are shuffled and relabelled with random IDs, with the condition mapping kept in a separate file. Strategy step labels in the output (for example "Survey", "Recite") are stripped before scoring, and the number of stripped outputs is recorded. You score before seeing any judge output.
- **What you label:**
  - T3: for each key item, full / partial / none; for each candidate item not matched, supported_extra / unsupported / contradicts (per `docs/judge-rubric-T1-T3.md` section 4).
  - T2: for each question, correct / partial / incorrect (per the T2 template section 5).
  - T4: for each planted edit, detected or not (per the T4 template section 5); each other flagged problem as false positive or genuine paper error.
- **Sheets:** one CSV per task, one row per label, produced by a script (to build, see section 6).

## 4. Agreement thresholds (to confirm and pre-register before the pilot runs)

| Measure | Data | Threshold |
|---------|------|-----------|
| Weighted Cohen's kappa | T3 key-item labels (full/partial/none) and T2 question verdicts | >= 0.6 |
| Cohen's kappa and raw agreement | T4 edit detection (detected/not) | >= 0.6; with only ~16 edits per judge, also report counts |
| Pearson correlation | per-output T3 recall, judge vs human | >= 0.8 |

Samples are small, so report the counts next to every number. A threshold miss triggers the rule in section 5. The suggested values come from `docs/judge-rubric-T1-T3.md`.

## 5. Decision rules

1. **Plumbing fails** (bad slug, empty outputs, truncated outputs, wrong token logs): fix the harness or config and repeat the smoke test. Do not start Pilot A until all five targets pass.
2. **Truncation:** if any output ends with `stop_reason` length, raise the max output tokens and rerun that call. Reasoning models may spend part of the budget on hidden reasoning (the harness logs `reasoning_tokens` when the API reports them).
3. **Local model:** if `rep-01` does not fit its context, the local target skips `rep-01` in the main run and the post says so.
4. **Agreement meets all thresholds:** freeze `rubric-v1.0` and the judge prompts as they are.
5. **A threshold is missed:** read the disagreements, fix the rubric or judge prompt wording where they cluster, record every change in the changelog, and run **one** re-pilot with fresh outputs (sample index 1) on the same set. If it still misses, run the main experiment anyway, but mark the affected task's results low-confidence and rely on a larger human-scored subset for it.
6. **No changes after the main run starts.** If something has to change, start a new rubric version and report both.

## 6. What must exist before the pilot

| Item | Who | State |
|------|-----|-------|
| `.env` with `OPENROUTER_API_KEY` and `LMSTUDIO_MODEL` (LM Studio running) | you | open |
| Model slugs confirmed on OpenRouter (haiku, sonnet, gpt-5.6-luna, gemini-4-argon; opus is optional) | you | open |
| Seed, temperature, max output tokens set in `PREREGISTRATION.md` and `config/design.json` | you decide, I edit | open |
| Judge for the Gemini target (needed for the main run, not for the pilot) | you | open |
| Model training cut-off dates recorded | you | open |
| Agreement thresholds confirmed, set size confirmed (section 4, 3) | you | open |
| Harness flags `--out-tag` (write pilot outputs to a separate file) and `--sample-offset` (fresh samples for the re-pilot) | me | built, tested with a stubbed judge |
| `scoring/judge.py`: runs the T2, T3 and T4 judge prompts (T2 template section 6, rubric doc section 4.4, T4 template section 6), validates the JSON output, retries, shuffles and blinds, strips strategy labels | me | built, tested with a stubbed judge |
| `scoring/score_T2_exact.py`: scores `exact` and `exact_numeric_tolerance` questions | me | built, tested with a stubbed judge |
| `scoring/make_human_sheets.py` and `scoring/agreement.py` (kappa, correlation, counts) | me | built, tested with a stubbed judge |
| `scoring/aggregate.py`: per-condition and per-paper tables | me | built, tested with a stubbed judge |

## 7. Order of work

1. You fill `.env`, confirm slugs and decide the open settings; I record them in the pre-registration.
2. I build the harness flags and the scoring scripts above; tests on the synthetic fixtures.
3. Smoke test (about 15 calls, minutes). Fix problems.
4. Run Pilot A and Pilot B with `--out-tag pilot`.
5. I generate the blinded sheets; you score them; I compute agreement and show disagreements.
6. Apply decision rules; optionally one re-pilot; freeze `rubric-v1.0` and tag `prereg-v1.0`.
7. Main run (Lean design: about 160 calls per model), then aggregate and analyse.

## 8. Risks specific to this pilot

| Risk | Mitigation |
|------|------------|
| Reasoning models (possible for gpt-5.6-luna and gemini-4-argon) ignore temperature or burn the token budget | Log reasoning tokens; check in the smoke test whether OpenRouter honours the parameter; set the max output tokens with headroom |
| OpenRouter routes the same slug to different upstream providers | `served_provider` and `served_model` are logged; check they are stable across the pilot |
| Judge sees strategy step labels and is biased | Strip labels before judging; count affected outputs |
| Small human set gives noisy kappa | Report counts and raw agreement; do not over-read a single threshold |
| Pilot tuning leaks into results | Pilot outputs excluded from the analysis (section 1) |
| Keys were drafted by Claude and test models include Claude models | Second-reader check on 30% of questions and keys; note the limitation in the post |

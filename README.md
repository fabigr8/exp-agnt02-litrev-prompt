# exp-agnt02-litrev-prompt

Do named reading-strategy prompts change how a model reads papers? See `docs/experiment-outline.md`.

Status: Lean design adopted (see `PREREGISTRATION.md`); papers not yet chosen. Dropped parts: `docs/deferred-ablations.md`. Reference checks: `docs/references-check.md`. The documents in `docs/` describe the original, larger design; where they differ, `PREREGISTRATION.md` wins.

## Running

```bash
cp .env.example .env        # fill in OPENROUTER_API_KEY and LMSTUDIO_MODEL
python3 harness/run.py list-prompts
python3 harness/run.py run --target sonnet --dry-run     # Lean design from config/design.json
python3 harness/run.py run --target sonnet --limit 5     # smoke test
```

Targets: `haiku`, `sonnet`, `gpt`, `gemini` (all via OpenRouter) and `local` (LM Studio). Output: `runs/<target>.jsonl`, resumable. Stdlib only, no installs. Ablations later: `--conditions C0,C2,CS --t4-control-all`.

## Validating keys and planted-error logs

```bash
python3 scoring/validate_T2.py        # data/answer_keys/T2/*.json
python3 scoring/validate_keys.py      # data/answer_keys/T3/*.json
python3 scoring/validate_T4.py        # data/planted/*.json (+ <id>-mod.txt)
python3 -m unittest discover -s tests # validator self-tests (fictional fixtures)
```

Each prints errors and warnings per file, lists the checks that stay manual, and exits 1 on any error. Key files go in `data/answer_keys/T2/` and `data/answer_keys/T3/`, planted logs in `data/planted/<id>.json` with the modified text at `data/planted/<id>-mod.txt` (paths per the templates; the protocol doc's flatter `data/answer_keys/<id>.json` is superseded).

## Pilot and scoring tools

```bash
python3 harness/run.py run --target haiku --out-tag pilot --conditions C0,C1,C7,C9 --papers the-01,emp-01 --samples 1
python3 scoring/judge.py --target haiku --tag pilot --dry-run          # judge model from config/models.json
python3 scoring/score_T2_exact.py --target haiku --tag pilot            # exact/numeric T2 questions, no LLM
python3 scoring/make_human_sheets.py --target haiku --tag pilot         # blinded CSV sheets for you to score
python3 scoring/agreement.py --tag pilot                                 # judge vs human, after you filled the sheets
python3 scoring/aggregate.py --tag pilot --targets haiku                 # metrics tables in analysis/
```

See `docs/pilot-plan.md`. `--sample-offset 1` gives fresh samples for the re-pilot.

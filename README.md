# exp-agnt02-litrev-prompt

Do named reading-strategy prompts change how a model reads papers? See `docs/experiment-outline.md`.

Status: Phase 0 (foundations). Open decisions in `PREREGISTRATION.md`. Reference checks in `docs/references-check.md`.

## Running

```bash
cp .env.example .env        # then fill in keys and model IDs
python3 harness/run.py list-prompts
python3 harness/run.py run --target sonnet --conditions all --tasks T1 --papers all --samples 3 --seed 0 --dry-run
```

Targets: `haiku`, `sonnet`, `openai`, `gemini`, `local` (LM Studio). Output: `runs/<target>.jsonl`, resumable. Stdlib only, no installs.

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

## Validating keys and planted-error logs

```bash
python3 scoring/validate_T2.py        # data/answer_keys/T2/*.json
python3 scoring/validate_keys.py      # data/answer_keys/T3/*.json
python3 scoring/validate_T4.py        # data/planted/*.json (+ <id>-mod.txt)
python3 -m unittest discover -s tests # validator self-tests (fictional fixtures)
```

Each prints errors and warnings per file, lists the checks that stay manual, and exits 1 on any error. Key files go in `data/answer_keys/T2/` and `data/answer_keys/T3/`, planted logs in `data/planted/<id>.json` with the modified text at `data/planted/<id>-mod.txt` (paths per the templates; the protocol doc's flatter `data/answer_keys/<id>.json` is superseded).

# Strategy blocks

One file per condition, used verbatim. C0 (baseline) has no file: its strategy block is empty, and T1 uses the task prompt "Read this paper and summarize it." (see `tasks/T1.md`). Task prompts are in `tasks/`.

**Lean design runs only C0, C9, CF, C1, C7, C8** (`config/design.json`). The others are written but deferred: see `docs/deferred-ablations.md`.

| ID | Condition | Notes |
|----|-----------|-------|
| C1 | SQ3R | Survey, Question, Read, Recite, Review |
| C2 | SQ3R-lite | C1 without Recite |
| C3 | SQ4R | Survey, Question, Read, Record, Recite, Review. Definitions of SQ4R vary by source (some use Reflect for the fourth R); this uses Record so it differs from C4 |
| C4 | PQ4R | Preview, Question, Read, Reflect, Recite, Review |
| C5 | P2R | Preview, Read, Review |
| C6 | KWL (adapted) | "Know" becomes "what do you expect this paper to say from the title and abstract alone?"; disclose in the post |
| C7 | THIEVES | Prompt-only variant |
| C8 | SPE | Structure, Proposition, Evaluation |
| C9 | Generic | "Skim first, then read carefully." Deliberately short; the filler control separates length from content |
| CF | Length-matched filler | Neutral note about text conversion, no reading guidance; length matched to the mean of C1-C8 |
| CS | Scrambled SQ3R | C1 steps in reverse order |

Token counts: `python3 harness/run.py list-prompts` (chars/4 estimate; replace with exact tokenizer counts per model before the main run). C1-C8 range ~90-172 tokens, mean ~133; CF ~135.

All blocks end with "Then complete the task given after the paper." and begin with an instruction that precedes the paper text, matching the assembly order strategy block, paper, task.

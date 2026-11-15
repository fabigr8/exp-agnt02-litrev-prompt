# Experiment Outline: Do Reading-Strategy Prompts Change How a Model Reads Literature?

Status: draft v0.1 | Intended use: blog post, informal benchmark (not a formal study)

## 1. Goal

Test whether prompting a model with a named human reading/skimming strategy changes the quality, faithfulness, or cost of its output on literature-reading tasks, compared to a plain "read and summarize" baseline.

## 2. Research Questions

- **RQ1:** Does any named reading-strategy prompt outperform the baseline?
- **RQ2:** Does the named structure matter, or only the generic instruction to be systematic? (tested via the generic and length-matched controls)
- **RQ3:** Do effects differ by document type (empirical, theory, review, long report)?
- **RQ4 (Part 2):** Does enforced skimming (the model only sees extracted parts) differ from prompt-only skimming?
- **RQ5 (Part 2):** Do agentic strategies with a notes tool (Three-Pass, Cornell) beat single-shot prompts?

## 3. Scope

| Part | Setting | Conditions |
|------|---------|------------|
| Part 1 | Prompt-only, single call, full paper in context | C0-C9 below |
| Part 2 | Agent harness with notes tool and/or preprocessing | Three-Pass, Cornell, THIEVES (enforced skim) |

## 4. Conditions (Part 1)

All conditions receive the same paper text and the same downstream task prompt (Section 6). Only the strategy block differs.

| ID | Condition | Notes |
|----|-----------|-------|
| C0 | **Baseline** | Exactly: "Read this paper and summarize it." |
| C1 | **SQ3R** | Survey, Question, Read, Recite, Review |
| C2 | **SQ3R-lite** | SQ3R without Recite (tests the Recite step) |
| C3 | **SQ4R** | Survey, Question, Read, Reflect/Record, Recite, Review |
| C4 | **PQ4R** | Preview, Question, Read, Reflect, Recite, Review |
| C5 | **P2R** | Preview, Read, Review |
| C6 | **KWL (adapted)** | "Know" reframed as "what do you expect this paper to say based on title and abstract?" Document this change in the post. |
| C7 | **THIEVES** | Title, Headings, Introduction, Every first sentence, Visuals/vocabulary, End-of-chapter questions, Summary (prompt-only variant) |
| C8 | **SPE** | Structure, Proposition, Evaluation |
| C9 | **Generic skim-then-read** | No named framework: "Skim first, then read carefully." Separates structure from the bare instruction. |

Optional controls (add if budget allows):

- **CF: Length-matched filler.** A neutral prompt of the same token length as the average strategy block, with no reading guidance.
- **CS: Scrambled order.** One method (e.g. SQ3R) with steps in reversed or shuffled order, to test whether step order matters.

Excluded near-duplicate (mention in post): **SOAR** (Survey, Organize, Anticipate, Review), structurally almost identical to P2R/SQ3R.

### Prompt template

```
[STRATEGY BLOCK: varies by condition]

[PAPER TEXT]

[TASK PROMPT: identical across conditions, see Section 6]
```

- Store each strategy block verbatim in `prompts/<condition_id>.md`.
- Target similar length across strategy blocks (record token counts).
- Publish the exact prompt text in the post; acronym definitions vary between sources.

## 5. Dataset

4 categories x 4-5 papers = 16-20 papers.

| Category | Examples of what to select | Selection notes |
|----------|---------------------------|-----------------|
| Empirical papers | Experiments, observational studies | Clear methods, results, numbers |
| Theory papers | Formal or conceptual arguments, proofs | Heavy on definitions and structure |
| Reviews | Survey or systematic review papers | Dense citation, taxonomy-style structure |
| Long reports | Technical or policy reports, 50+ pages | Stress-tests context length and skimming |

Selection criteria:

- Openly licensed or freely accessible (confirm redistribution rights before publishing any text).
- Published after or independent of likely training-data contamination concerns where possible; note the risk either way.
- Similar topical difficulty within each category; vary domain across papers.
- Record for each paper: title, source URL, category, page count, token count, extraction method.
- Convert to clean text once (same pipeline for every paper) and freeze it in `data/papers/<id>.txt`.
- Check that the longest report fits the model's context window with the strategy block. If not, truncate consistently or choose a different paper.

## 6. Tasks and Ground Truth

Prefer tasks with checkable answers over pure summary quality.

| Task | Description | Scoring |
|------|-------------|---------|
| T1: Summary | The baseline task: summarize the paper | Rubric-based (LLM judge + human spot-check) |
| T2: Held-out QA | 8-10 questions per paper written by you before running, mix of factual, numerical, and "where is X claimed" | Exact/rubric match against answer key |
| T3: Key-fact extraction | Fixed checklist: research question, method, main result, limitations, stated contribution | Checklist recall and precision |
| T4: Planted-error detection (subset) | Insert 1-2 altered claims or numbers into a copy of the paper; ask the model to flag inconsistencies | Detection rate, false-positive rate |

Notes:

- T1 is the only task where the baseline prompt is used verbatim as the task; for T2-T4 the strategy block is followed by the task instruction, while the baseline condition gets only the task instruction.
- Write the answer keys before running any condition. Version-control them.
- For T4, keep unmodified originals and the edit log in `data/planted/`.

## 7. Run Protocol

- Models: at least 2, ideally from different families. Fix model versions and record them.
- Temperature: > 0 (e.g. 0.7), at least 3 samples per paper per condition per task.
- Run order: randomize condition order and paper order; log seeds where supported.
- Same max output tokens for all conditions.
- Log per run: condition, paper ID, task, model, sample index, input tokens, output tokens, latency, raw output.
- Approximate run count: 10 conditions x 18 papers x 3 samples x 4 tasks x 2 models = about 4,300 calls. Trim by dropping SQ4R vs PQ4R, reducing to 1 model first, or running T4 on a subset.

Suggested repository layout:

```
experiment/
  prompts/            # one file per condition
  data/papers/        # frozen clean text
  data/answer_keys/   # T2, T3 keys
  data/planted/       # T4 modified papers + edit logs
  runs/               # raw outputs (jsonl)
  scoring/            # rubrics, judge prompts, scripts
  analysis/           # notebooks / scripts
  README.md
```

## 8. Evaluation

- **Primary metrics:** T2 accuracy, T3 checklist F1, T4 detection rate and false-positive rate, T1 rubric score.
- **Secondary metrics:** output tokens, input tokens, latency, cost per condition.
- **Judging:** fixed rubric, LLM judge with blinded condition labels, human spot-check on a random 10-15% sample; report judge-human agreement.
- **Analysis:** per-condition mean with variance across samples; breakdown by document category; compare each condition to baseline and to the generic and filler controls. With this sample size, report effect sizes and confidence intervals and avoid strong significance claims.

## 9. Part 2: Agent Harness

Separate chapter. Requires tooling beyond a single prompt.

- **Three-Pass (Keshav):** pass 1 (5-10 minute style bird's-eye skim), pass 2 (closer read, skip proofs and details), pass 3 (virtual re-implementation / critical re-derivation). Implement as three sequential calls with a notes tool carrying state between passes.
- **Cornell:** notes tool with cue column, notes column, and summary section; model fills it during reading, then answers tasks from the notes.
- **THIEVES (enforced skim):** a script extracts only title, headings, first sentence of each paragraph, figure/table captions, and conclusion; the model sees only that extract. Compare with prompt-only THIEVES (C7) to answer RQ4.
- Log notes-tool contents and tool-call counts as additional cost metrics.
- Use the same dataset, tasks, and scoring as Part 1.

## 10. Threats to Validity

- Training-data contamination of well-known papers.
- Full paper in context means "skimming" prompts change processing, not input (addressed partly by Part 2 enforced skim).
- Strategy prompts were designed for human learners; the KWL "Know" step is adapted and the adaptation changes the method.
- Prompt length and wording confounds (mitigated by length-matching and the filler control).
- LLM-judge bias toward longer or more structured outputs; check score correlation with output length.
- Small dataset, two models: results are indicative, not general.
- Acronym definitions vary across sources; results apply only to the exact prompts used.

## 11. Open Items / TODO

- [ ] Draft the nine-plus strategy prompt blocks and measure token lengths
- [ ] Select and freeze papers; record metadata
- [ ] Write answer keys (T2, T3) before any runs
- [ ] Create planted-error versions (T4)
- [ ] Write judge rubric and judge prompt; pilot on 2-3 papers
- [ ] Pilot run (1 paper per category, all conditions) to check harness and cost
- [ ] Decide final model list and sample count
- [ ] Build Part 2 harness (notes tool, extraction script)

## 12. Sources

Provided in your notes (verified links):

- University of York Study Guides, SQ3R method: https://subjectguides.york.ac.uk/study-revision/sq3r-method
- Iris Reading, "What are the reading techniques?" (SPE): https://irisreading.com/what-are-the-reading-techniques/

Original references from my own knowledge. I have not looked these up in this session, so please verify citation details before publishing:

- Robinson, F. P. (1946). *Effective Study.* Harper & Brothers. (SQ3R)
- Thomas, E. L., & Robinson, H. A. (1972). *Improving Reading in Every Class.* Allyn & Bacon. (PQ4R)
- Ogle, D. M. (1986). K-W-L: A teaching model that develops active reading of expository text. *The Reading Teacher, 39*(6). (KWL)
- Manz, S. L. (2002). A strategy for previewing textbooks: Teaching readers to become THIEVES. *The Reading Teacher, 55*(5). (THIEVES)
- Keshav, S. (2007). How to read a paper. *ACM SIGCOMM Computer Communication Review, 37*(3), 83-84. (Three-Pass)
- Pauk, W. (1962). *How to Study in College.* (Cornell notes)
- Adler, M. J., & Van Doren, C. (1972). *How to Read a Book.* (inspectional reading)

Not sourced: SQ4R, P2R, and SOAR definitions come from your notes and general study-skills literature; I did not locate a primary source for them.

# Protocol: Paper Selection and Answer-Key Construction

Companion to `experiment-outline.md` | Status: draft v0.1

## 0. Principles

1. **Freeze before running.** Papers, extracted text, and answer keys are finalized and committed before any condition is run.
2. **Keys are written from the paper, not from model outputs.** Never look at model outputs while writing or revising keys.
3. **Every answer has an evidence pointer** (section, page, quote location) so keys can be audited.
4. **Same pipeline for every paper.** Same extraction, same cleaning, same question quotas.

## 1. Paper Selection

### 1.1 Targets

| Category | N | Length guide (tokens of clean text) |
|----------|---|-------------------------------------|
| Empirical | 5 | 6k-15k |
| Theory | 4-5 | 8k-20k |
| Review | 4-5 | 15k-40k |
| Long report | 4-5 | 40k-100k (must fit context with strategy block + task; check per model) |

Total: 16-20 papers. Decide the exact N per category once and keep it equal across categories if possible.

### 1.2 Inclusion criteria

- Freely accessible full text with a license permitting use and (ideally) quotation or redistribution of excerpts (e.g. CC-BY, public-domain government reports). Record the license; if unclear, exclude.
- Self-contained: understandable without the supplementary material. Exclude papers whose key results live only in appendices or external data.
- Clear category fit (an empirical paper reports its own data; a review mainly synthesizes others' work; a theory paper's core contribution is formal or conceptual).
- Conventional structure with headings, so heading-based strategies (Survey, Preview, THIEVES) have something to work with. Include at most 1 unconventional-structure paper per category on purpose, and flag it in metadata.
- Cleanly extractable text (no scanned-only PDFs, tables not essential to every key question).

### 1.3 Exclusion criteria

- Famous or heavily discussed papers (high contamination risk).
- Papers about LLMs or prompting (topic overlap with the experiment itself).
- Papers by you or people you know well (answer-key bias).
- Papers whose main claims depend on figures that do not survive text extraction.
- Retracted or heavily corrected papers, unless used deliberately.

### 1.4 Diversity rules

- At least 3 distinct domains across each category; no more than 2 papers from one domain per category.
- Spread publication years; include at least 1 paper per category published in the last 12 months where possible.
- Do not pick all papers from one venue or publisher.

### 1.5 Contamination handling

- Prefer less-cited and recent papers. Record the approximate citation count and publication date.
- Run a **closed-book probe** per paper: ask each test model the T2 questions with only the title and abstract. Papers where a model answers more than 50% of questions correctly from title and abstract alone get flagged. Replace or keep-and-report, but decide the rule before looking at results.
- Report the closed-book scores in an appendix of the post.

### 1.6 Selection procedure

1. Define a search protocol per category (sources, search terms, date range) and write it down before searching.
2. Collect 8-10 candidates per category.
3. Screen against 1.2-1.4; record reasons for every rejection in `data/selection_log.csv`.
4. Rank remaining candidates by random draw (seeded) rather than by preference; take the first N that pass.
5. Run the contamination probe (1.5); apply the pre-registered replacement rule.
6. Freeze the final list.

### 1.7 Metadata schema (`data/papers.csv`)

| Field | Description |
|-------|-------------|
| `paper_id` | e.g. `emp-01`, `the-03`, `rev-02`, `rep-04` |
| `category` | empirical / theory / review / report |
| `title`, `authors`, `year`, `venue` | Bibliographic info |
| `source_url`, `doi` | Where obtained |
| `license` | License string |
| `domain` | Field (free text, normalized) |
| `pages`, `tokens` | Length of original and clean text |
| `has_figures`, `has_tables`, `has_equations` | Booleans |
| `structure_flag` | conventional / unconventional |
| `closed_book_score` | From contamination probe |
| `selection_notes` | Anything unusual |

## 2. Text Preparation

1. Download the original PDF/HTML; store in `data/originals/` (do not publish if the license forbids).
2. Convert to text with one fixed tool and settings; keep the tool name and version in `data/EXTRACTION.md`.
3. Preserve headings as Markdown headings; keep figure and table captions as text; keep reference lists (strategies like THIEVES and the Three-Pass method reference them).
4. Remove only: headers/footers, page numbers, running titles, and copyright watermark noise.
5. Manual check of every paper: headings correct, captions present, no garbled equations dominating, no truncated sections. Fix by hand and log the fix.
6. Tables: convert to Markdown tables or plain text; if a table cannot be rendered legibly, note it and avoid questions that depend on it.
7. Save to `data/papers/<paper_id>.txt`, compute token count and SHA-256, record in `data/papers.csv`.
8. Commit. After this point, no edits without a version bump and a changelog entry.

## 3. Answer Key: T2 Held-Out QA

### 3.1 Quotas per paper (8-10 questions)

| Type | Count | Example form |
|------|-------|--------------|
| Factual detail | 2-3 | "What sample size / dataset / definition does the paper use for X?" |
| Numerical | 2 | "What is the reported value of Y, and under what condition?" |
| Location/attribution | 1-2 | "Which section reports the limitation about Z?" or "Does the paper claim X?" |
| Synthesis (needs more than one section) | 2 | "How does the method in Section 3 relate to the main result?" |
| Negative/absence | 1 | "Does the paper test X?" (answer: no, and it says so or it clearly does not) |

Coverage rule: questions must draw from at least 4 distinct sections, with at least 2 from the middle or late body (not only abstract/intro), because skimming strategies are expected to be weakest there.

### 3.2 Question writing rules

- Self-contained: answerable without seeing other questions.
- Unambiguous with a single correct answer or a short enumerable set.
- Not answerable from title and abstract alone for at least half of the questions (this also tests skimming depth).
- No trick wording; no questions about references to other papers.
- Avoid yes/no unless paired with a required justification.
- Randomize question order per run (seeded) so order effects do not favor a condition.

### 3.3 Key format (`data/answer_keys/<paper_id>.json`)

```json
{
  "paper_id": "emp-01",
  "key_version": "1.0",
  "questions": [
    {
      "qid": "emp-01-q03",
      "type": "numerical",
      "question": "...",
      "answer": "...",
      "accepted_variants": ["...", "..."],
      "evidence": {"section": "4.2", "location": "paragraph 3", "quote": "<verbatim, 25 words max>"},
      "needs_sections": ["4.2"],
      "answerable_from_abstract": false,
      "scoring": "exact_numeric_tolerance:0.01"
    }
  ]
}
```

- `accepted_variants`: other correct phrasings and units.
- `scoring` options: `exact`, `exact_numeric_tolerance:<x>`, `rubric` (key points listed), `llm_judge` (with reference answer).
- For rubric items, list required key points (2-4) and what counts as partial credit (0, 0.5, 1).

### 3.4 Validation

- **Second-reader check:** someone else (or you, 1+ week later, blind to the first key) answers 30% of questions from the paper alone. Resolve disagreements, fix ambiguous questions.
- **Leakage check:** confirm no question wording gives away its answer.
- **Closed-book probe:** done in 1.5; flag questions answerable without the paper.
- Log every revision in `data/answer_keys/CHANGELOG.md`.

## 4. Answer Key: T3 Key-Fact Extraction Checklist

Fixed checklist, applied to every paper (fill from the paper text):

| Field | Applies to | Content |
|-------|-----------|---------|
| Research question / goal | all | 1 sentence |
| Method / approach | all | 2-3 key points |
| Main result(s) / main argument | all | 2-3 key points, with numbers if reported |
| Stated contribution | all | 1-2 points |
| Stated limitations | all | list; mark "none stated" if absent |
| Scope / data / population | empirical, review, report | key descriptors |
| Key definitions or assumptions | theory | list |

Scoring: each model-extracted item is matched against the key items; compute recall (key items found) and precision (extracted items that are correct per paper). Mark hallucinated items separately. Write key items as short atomic statements so matching is checkable.

## 5. Answer Key: T4 Planted Errors

Use on a subset: 2 papers per category (8 total) to limit effort.

### 5.1 Error types (1-2 per paper, different types across papers)

| Type | Example edit |
|------|-------------|
| Numerical inconsistency | Change a result in the body so it contradicts the abstract or a table |
| Claim reversal | Flip a stated direction ("increased" to "decreased") in one sentence |
| Conclusion overclaim | Strengthen the conclusion beyond what the results support |
| Method contradiction | State a different sample size or parameter in two places |

### 5.2 Rules

- Edits must be minimal and locally natural (match style, no markers).
- Place errors in varied locations: at least some in the middle of the body, not only intro or conclusion.
- Each error must be detectable from the paper alone (an internal contradiction, not an external fact).
- Keep an unmodified control copy; also run a subset of conditions on unmodified copies to measure the false-positive rate.
- Record each edit in `data/planted/<paper_id>.json`:

```json
{
  "paper_id": "emp-01",
  "edits": [
    {"edit_id": "emp-01-e1", "type": "numerical_inconsistency",
     "original": "...", "modified": "...", "location": "Section 4.2, paragraph 3",
     "detectable_via": "contradicts Table 2 and abstract"}
  ]
}
```

- Scoring: a detection counts only if the model identifies the location or the specific inconsistency (not a vague "check the numbers"). Model flags that match no planted edit are scored as false positives only after a check that they are not genuine errors in the original paper.

## 6. T1 Summary Rubric Inputs

Reuse the T3 checklist as the reference. Rubric dimensions (0-2 each): coverage of key points, accuracy (no unsupported claims), proportionality (emphasis matches the paper), concision. Write the rubric and judge prompt before running; pilot on 2-3 papers with human scoring.

## 7. Quality Gates (before freezing)

- [ ] All papers pass inclusion/exclusion criteria; selection log complete
- [ ] License recorded for every paper
- [ ] Contamination probe run; replacement rule applied as pre-registered
- [ ] Text extracted, manually checked, hashed
- [ ] T2 keys complete with evidence pointers; quotas and section coverage met
- [ ] T2 second-reader check done on at least 30%
- [ ] T3 checklists complete
- [ ] T4 edits logged; control copies saved
- [ ] Everything committed with a version tag (e.g. `dataset-v1.0`)

## 8. Effort Estimate

| Step | Approx. time per paper |
|------|------------------------|
| Selection and screening | 20-30 min |
| Text prep and checks | 20-40 min (longer for reports) |
| T2 key (9 questions with evidence) | 45-60 min |
| T3 checklist | 15-20 min |
| T4 planted edits (subset) | 20-30 min |
| Second-reader validation | 20 min |

Plan about 2-2.5 hours per paper, so roughly 35-50 hours for 18 papers. Reduce by writing 8 instead of 10 questions, or by running T4 on 4 papers.

## 9. Ethics and Licensing Notes

- Publish only what the license allows (typically: metadata, your questions and keys, and short excerpts). Link to the source for full text.
- Do not publish the full cleaned text of papers unless the license permits redistribution.
- If a paper has a Data/Code availability statement, you do not need those artifacts; the experiment uses the paper text only.

## 10. Sources and Caveats

This protocol is my own design based on common benchmark-construction practice (pre-registration of selection rules, held-out questions with evidence pointers, contamination probes, second-annotator validation). It is not taken from a specific published standard, and I did not look up references for it in this session. If you want citable grounding for the blog, useful topics to search are benchmark contamination detection and annotation-agreement practices for QA datasets.

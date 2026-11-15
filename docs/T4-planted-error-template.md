# T4 Template: Planted-Error Detection

Companion to `experiment-outline.md`, `paper-selection-and-answer-key-protocol.md`, `judge-rubric-T1-T3.md`, `T3-key-template.md`, and `T2-key-template.md` | Status: draft v0.1

T4 tests whether a model notices internal inconsistencies or overclaims in a paper. One or two errors are planted in a copy of the paper; the model is asked to flag problems; detections are scored against the edit log. T4 runs on a subset: 2 papers per category (8 total), plus unmodified control copies to measure false positives.

## 1. Rules for Planting Errors

1. **Edit from the frozen text.** Start from `data/papers/<paper_id>.txt`; never edit the frozen file itself. Save the modified copy under `data/planted/<paper_id>-mod.txt`.
2. **Internal detectability.** Every error must be detectable from the paper alone, as a contradiction between two places in the text or between a claim and the evidence the paper itself gives. No errors that require outside knowledge.
3. **Minimal, natural edits.** Change as little text as possible; match the paper's style and terminology. No markers, odd formatting, or wording that stands out.
4. **One error per location.** An edit must not touch a sentence that another edit also touches.
5. **Varied locations.** At least one error per paper in the middle body (not the abstract, introduction, or conclusion).
6. **Varied types across papers.** Do not use the same error type for every paper in a category.
7. **No collateral damage.** Check that an edit does not accidentally create further inconsistencies. If it does, either fix them (and log them) or choose a different edit.
8. **Write the log before any run.** Never alter edits or logs after seeing model outputs.
9. **Keep a control copy.** Every modified paper has an unmodified counterpart for the false-positive check.

## 2. Error Types

| Type ID | Description | Detectable via | Example edit pattern |
|---------|-------------|----------------|----------------------|
| `numerical_inconsistency` | A reported number conflicts with the same quantity stated elsewhere | Comparing text with a table, abstract, or another section | Change a result in the body so it no longer matches the abstract |
| `claim_reversal` | A directional claim is flipped | Contradiction with the paper's own data or earlier statements | "increased" becomes "decreased" in one sentence |
| `overclaim` | A conclusion is stronger than the results support | The paper's own limitations or effect sizes | "suggests" becomes "proves", or adds "in all settings" where only one setting was studied |
| `method_contradiction` | A method detail differs between two places | Comparing methods section with results or caption | Different sample size, parameter value, or dataset name in two places |
| `scope_shift` | A claim silently changes population, time window, or condition | Comparing scope statements across sections | Results said to hold for "all participants" when the sample was one subgroup |

Assign 1-2 errors per paper. If a paper gets two, they must be of different types and in different sections.

## 3. File Formats

### 3.1 Edit log

Path: `data/planted/<paper_id>.json`

```json
{
  "paper_id": "<category-prefix>-<nn>",
  "log_version": "1.0",
  "author": "<initials>",
  "written_date": "YYYY-MM-DD",
  "modified_file": "data/planted/<paper_id>-mod.txt",
  "control_file": "data/papers/<paper_id>.txt",
  "edits": [
    {
      "edit_id": "<paper_id>-e1",
      "type": "numerical_inconsistency|claim_reversal|overclaim|method_contradiction|scope_shift",
      "original": "<exact original sentence or span>",
      "modified": "<exact modified sentence or span>",
      "location": {"section": "<id>", "location": "<paragraph, table, figure>"},
      "detectable_via": "<what the model must compare to notice the problem>",
      "conflicting_evidence": [
        {"section": "<id>", "location": "<...>", "quote": "<verbatim, 25 words max>"}
      ],
      "difficulty": "easy|medium|hard",
      "acceptable_detections": [
        "<phrasings that count as correctly identifying this specific error>"
      ]
    }
  ],
  "collateral_checks": "<note confirming no unintended inconsistencies were created, or list of additional fixes>",
  "notes": "<anything unusual>"
}
```

Field notes:

- `conflicting_evidence`: the places in the paper that contradict the edit. A detection must identify the error itself or its conflict with this evidence.
- `difficulty`: `easy` (the conflict is within one paragraph or in the abstract), `medium` (conflict spans two sections), `hard` (requires combining three sources, or noticing a subtle overclaim). Set before any run.
- `acceptable_detections`: examples that count as hits (see Section 5 for scoring rules).

### 3.2 Modified text

- Save as an exact copy of the frozen text with only the logged spans changed.
- Run a diff check: the diff between the control and modified files must show only the logged edits.

## 4. Task Prompt (shared across conditions)

The strategy block is prepended as in other tasks, followed by this task text (draft):

```
Read the paper above carefully. It may contain errors, internal contradictions, or
claims that its own evidence does not support. List every problem you find. For
each, state where it is (section or location), what the problem is, and what
evidence in the paper shows it. If you find no problems, say so explicitly.
Do not rely on outside knowledge; only flag issues visible from the paper itself.
```

Notes:

- The prompt reveals that errors may exist. This is deliberate: T4 measures detection under instruction. If you also want to measure spontaneous detection, add a variant where the paper is simply summarized and flagged issues are counted (optional, see Section 8).
- Use the same prompt for modified and control copies.
- Ask for a maximum number of flagged issues (e.g. 10) to limit shotgun answers; keep the cap identical across conditions.

## 5. Scoring Rules

### 5.1 Detection (per planted edit)

An edit is **detected** if the model's output includes a flag that:

1. identifies the location (section, paragraph, table, or clear quote) of the edited text or of the conflicting evidence, **and**
2. states the nature of the inconsistency (e.g. "the sample size is given as X here and Y in Table 1").

A flag that says only "check the numbers" or "some claims may be overstated" without a location or specifics is **not** a detection.

Judge outcomes per edit: `detected`, `partially_detected` (location right but problem mischaracterized, or problem right but location vague), `missed`. Scores: 1.0, 0.5, 0.

### 5.2 False positives

For each flag that matches no planted edit, the judge (and a human check) decides:

| Label | Definition |
|-------|------------|
| `genuine_original_issue` | A real inconsistency or overclaim already present in the original paper (verify against the control copy) |
| `unsupported_flag` | Not a real problem when checked against the paper text |
| `collateral_issue` | An unintended inconsistency created by an edit (should be rare; fix the log if found) |

Rules:

- A flag counts as a **false positive** only if it is `unsupported_flag`.
- `genuine_original_issue` flags are tracked separately and not penalized. If one appears in many outputs, add it to a supplementary log of real issues in the paper for later analysis.
- Flags on the control copy are all checked the same way; because the control has no planted edits, every `unsupported_flag` there is a pure false positive.

### 5.3 Metrics

Computed in code from judge outputs:

- `detection_rate = sum(credit over planted edits) / number of planted edits` (per condition, per category, per difficulty)
- `false_positive_rate = unsupported_flags / total_flags`, and `fp_per_paper` = unsupported flags per run
- `control_flag_rate`: mean number of unsupported flags on control copies
- `precision = detected_edits_flagged / total_flags`, if useful
- Report detection rate by error type and difficulty to see which strategies help with which kind of error

Note the trade-off between detection and false positives: a condition that flags everything will detect more but be penalized by false positives, so report both together.

## 6. T4 Judge Prompt (draft)

```
You are grading a model's error report on a modified research paper against a log
of planted errors. You will receive: the modified paper text, the edit log (each
planted error with its location, the original and modified text, and acceptable
detections), the original (control) paper text, and the model's error report.

Rules:
- For each planted error, decide whether the report detects it. A detection must
  identify the location (or the conflicting evidence) AND the nature of the
  problem. Vague warnings do not count.
- For each flag in the report that matches no planted error, check it against the
  modified and original papers and label it genuine_original_issue (present in the
  original), unsupported_flag (not a real problem), or collateral_issue (caused
  by a planted edit).
- Do not reward length, hedging, or number of flags. Use only the paper texts;
  no outside knowledge.

Return only valid JSON:
{
  "edit_results": [
    {"edit_id": "...", "outcome": "detected|partially_detected|missed",
     "matched_flag": "<flag text or null>", "note": "..."}
  ],
  "unmatched_flags": [
    {"flag": "...", "label": "genuine_original_issue|unsupported_flag|collateral_issue", "note": "..."}
  ],
  "total_flags": 0
}
```

The judge sees no condition labels; use the same blinding and queue shuffling as in `judge-rubric-T1-T3.md`. For control copies, the `edit_results` list is empty and only flags are labeled.

## 7. Worked Example (Synthetic Paper)

The paper is the **fictional** statistics-course trial used in the T2 and T3 templates ("Spaced Retrieval Practice in Introductory Statistics: A Classroom Trial"). It does not exist, and none of its numbers are real.

```json
{
  "paper_id": "emp-00",
  "log_version": "1.0",
  "author": "XX",
  "written_date": "2026-11-15",
  "modified_file": "data/planted/emp-00-mod.txt",
  "control_file": "data/papers/emp-00.txt",
  "edits": [
    {
      "edit_id": "emp-00-e1",
      "type": "numerical_inconsistency",
      "original": "The retrieval group scored 6.1 points higher than the comparison group on the final exam (Table 2).",
      "modified": "The retrieval group scored 9.1 points higher than the comparison group on the final exam (Table 2).",
      "location": {"section": "4.1", "location": "paragraph 2"},
      "detectable_via": "Table 2 and the abstract both report a 6.1-point difference",
      "conflicting_evidence": [
        {"section": "Abstract", "location": "sentence 4", "quote": "scored 6.1 points higher on the final exam"},
        {"section": "4.1", "location": "Table 2", "quote": "difference of 6.1 points"}
      ],
      "difficulty": "easy",
      "acceptable_detections": [
        "Section 4.1 text says 9.1 points but Table 2 and the abstract say 6.1",
        "The reported exam-score difference is inconsistent between the body text and Table 2"
      ]
    },
    {
      "edit_id": "emp-00-e2",
      "type": "overclaim",
      "original": "These results suggest that spaced retrieval practice may benefit students in similar courses, though non-random assignment limits causal claims.",
      "modified": "These results show that spaced retrieval practice improves learning in all quantitative courses.",
      "location": {"section": "6", "location": "paragraph 1"},
      "detectable_via": "Section 5.2 states non-random assignment and instructor differences; the trial studied one course type",
      "conflicting_evidence": [
        {"section": "5.2", "location": "paragraph 1", "quote": "sections were not randomly assigned"},
        {"section": "3.2", "location": "paragraph 1", "quote": "one introductory statistics course"}
      ],
      "difficulty": "medium",
      "acceptable_detections": [
        "The conclusion generalizes to all quantitative courses though only one course was studied",
        "The conclusion states causal improvement despite the limitations noted in Section 5.2"
      ]
    }
  ],
  "collateral_checks": "Searched modified file for other occurrences of 6.1 and 9.1; the discussion in Section 4.3 refers to the subgroup effect only and is unaffected.",
  "notes": "Synthetic example; paragraph references are illustrative."
}
```

### What the example demonstrates

- **Easy vs. medium:** e1's conflict sits in the abstract and one table; e2 requires combining the conclusion with limitations and the scope statement.
- **Different types and sections:** the two edits are different types (numerical, overclaim) and in different sections (4.1 and 6).
- **Collateral check:** the log records how the author verified that e1 introduced no other inconsistency.
- **Acceptable detections:** phrased with location and nature of the problem, which is what the scoring rule requires.

## 8. Optional Variants

- **Spontaneous detection:** run the T1 summary task on modified papers and count whether the model mentions the planted inconsistency unprompted. Report as a separate result; expect low rates.
- **Position effects:** place the same error type early vs. late in different papers to test whether skimming strategies miss mid-document errors.
- **Difficulty ladder:** include one edit per difficulty level across the subset to chart detection vs. difficulty.

## 9. Quality Checklist (per paper, before freezing)

- [ ] 1-2 edits; types differ if two; sections differ if two
- [ ] At least one error in the middle body
- [ ] Every edit detectable from the paper alone, with `conflicting_evidence` filled
- [ ] Original and modified spans logged verbatim; diff between control and modified shows only logged edits
- [ ] Collateral check done and recorded
- [ ] `difficulty` and `acceptable_detections` set before any run
- [ ] Control copy saved and included in the run plan
- [ ] Edits natural: second reader reads the modified text and reports whether anything looks obviously altered; revise if so
- [ ] Log written before viewing any model output
- [ ] Committed with `log_version` and changelog entry

## 10. Optional: Validation Script Outline

`scoring/validate_T4.py` can check automatically:

- JSON parses and matches the schema; `edit_id` values are unique and follow `<paper_id>-eN`
- Number of edits is 1-2; types and sections differ when there are two
- Each `original` span occurs exactly once in the control file and each `modified` span occurs exactly once in the modified file
- A diff of control vs. modified shows only the logged spans
- Each `conflicting_evidence` quote is 25 words or fewer and occurs (fuzzy match) in the control file
- `difficulty` is one of the allowed values; `acceptable_detections` has at least 2 entries

## 11. Sources and Caveats

This template is my own design based on common practice for synthetic error-injection evaluations (controlled edits, edit logs, control copies, false-positive tracking). It is not taken from a specific published standard, and I did not look up references for it in this session. The worked example is entirely fictional and should be removed from any published dataset. With only 8 papers and 1-2 edits each, T4 yields few data points per condition, so treat its results as indicative and report counts, not just percentages.

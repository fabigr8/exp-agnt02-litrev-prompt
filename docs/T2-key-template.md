# T2 Key Template: Held-Out QA Questions and Answer Key

Companion to `experiment-outline.md`, `paper-selection-and-answer-key-protocol.md`, `judge-rubric-T1-T3.md`, and `T3-key-template.md` | Status: draft v0.1

One T2 file is written per paper: 8-10 questions plus their answer keys. T2 tests whether a model retrieved and understood specific content, including content from the middle and late body of the paper.

## 1. Rules for Writing Questions

1. **Write from the paper only.** Never look at model outputs while writing or revising questions or keys.
2. **Self-contained.** Each question is answerable without seeing other questions and does not give away another question's answer.
3. **One correct answer** (or a short, enumerable set). If two reasonable readers could answer differently, rewrite.
4. **No outside knowledge needed.** The paper text must contain everything required.
5. **Not guessable.** Avoid questions where common sense or the title reveals the answer. At least half of the questions per paper must not be answerable from title and abstract alone (`answerable_from_abstract: false`).
6. **No trick wording**, double negatives, or questions about the paper's references to other papers.
7. **Yes/no questions** only with a required justification, so a guess cannot score.
8. **Evidence pointer for every question:** section, location, and a verbatim quote of 25 words or fewer.
9. **Randomization:** question order is shuffled per run with a logged seed, so order effects do not favor a condition.

## 2. Quotas per Paper (8-10 questions)

| Type | Count | Purpose |
|------|-------|---------|
| `factual` | 2-3 | Specific detail (definition, dataset, procedure, named entity) |
| `numerical` | 2 | Reported value with its condition or unit |
| `location` | 1-2 | Where something is claimed or reported, or whether the paper claims it |
| `synthesis` | 2 | Requires combining information from two or more sections |
| `absence` | 1 | Whether the paper tests or states something, where the answer is no |

Coverage rules:

- Questions draw on at least 4 distinct sections.
- At least 2 questions target the middle or late body (not abstract, introduction, or conclusion), since skimming strategies are expected to be weakest there.
- No more than 2 questions from any single section.
- For long reports (over 40k tokens), include at least 1 question per major part of the document.

## 3. Question Types: Writing Patterns

| Type | Pattern | Avoid |
|------|---------|-------|
| `factual` | "According to the paper, what [is/was] X used for Y?" | Questions answered by common knowledge |
| `numerical` | "What value does the paper report for X under condition Y?" Always specify the condition and unit. | Questions where several numbers are plausible without a stated condition |
| `location` | "Which section reports the limitation about X?" or "Does the paper claim that X? Briefly say where." | Asking for page numbers (extraction can alter pagination); use section names or numbers |
| `synthesis` | "How does [finding in one section] relate to [method or assumption in another]?" | Open-ended "discuss" prompts with no checkable answer |
| `absence` | "Does the paper evaluate X? If so, what was found?" with the answer being that it does not | Absences that are only implied; the paper should clearly not address X (confirm by searching the text) |

Absence questions need extra care: verify by full-text search that the topic truly does not appear, and set the answer to say so explicitly.

## 4. File Format

Path: `data/answer_keys/T2/<paper_id>.json`

```json
{
  "paper_id": "<category-prefix>-<nn>",
  "key_version": "1.0",
  "author": "<initials>",
  "written_date": "YYYY-MM-DD",
  "category": "empirical|theory|review|report",
  "questions": [
    {
      "qid": "<paper_id>-q01",
      "type": "factual|numerical|location|synthesis|absence",
      "question": "<question text>",
      "answer": "<reference answer>",
      "accepted_variants": ["<alternative correct phrasings, units, or equivalents>"],
      "required_points": [],
      "evidence": {
        "section": "<section number or name>",
        "location": "<paragraph, table, figure>",
        "quote": "<verbatim, 25 words max>"
      },
      "needs_sections": ["<section ids>"],
      "answerable_from_abstract": false,
      "scoring": "exact|exact_numeric_tolerance:<x>|rubric|llm_judge",
      "partial_credit": "<description, or null>"
    }
  ],
  "notes": "<anything unusual>"
}
```

Field notes:

- `required_points`: for `rubric` and `synthesis` questions, list 2-4 points the answer must contain (see Section 5).
- `needs_sections`: all sections required to answer; synthesis questions list 2 or more.
- `partial_credit`: define in advance what earns 0.5; use `null` when scoring is strictly binary.
- `key_version`: increment on any change after freezing and log the reason in `data/answer_keys/CHANGELOG.md`.

## 5. Scoring Modes

| Mode | Use for | How it works |
|------|---------|--------------|
| `exact` | Short factual answers (names, terms) | Normalized string match against `answer` or `accepted_variants` (case, punctuation, articles ignored) |
| `exact_numeric_tolerance:<x>` | Numerical answers | Parse the number and unit; correct if within tolerance `x` (absolute or relative; state which, e.g. `rel:0.01`). Require the unit when the key has one. |
| `rubric` | Answers with 2-4 required points | Score = fraction of `required_points` present, each checked by the judge; correct only if all points are present, 0.5 if at least half |
| `llm_judge` | Synthesis and location answers where wording varies | Judge compares to the reference answer using the prompt in Section 6 and returns correct, partial, or incorrect |

Scoring maps to 1.0 (correct), 0.5 (partial, only where `partial_credit` is defined), 0 (incorrect). Report T2 accuracy as the mean score per condition, and also strict accuracy (only 1.0 counts).

## 6. T2 Judge Prompt (draft, for `rubric` and `llm_judge` questions)

```
You are grading a candidate answer to a question about a research paper against a
reference answer. You will receive: the question, the reference answer, the list
of required points (if any), accepted variants, and the candidate answer.

Rules:
- Grade by meaning, not wording or length.
- The candidate must contain the specifics the reference requires (numbers,
  direction, named items). Missing a required specific makes the answer partial
  at best.
- A confident-sounding but wrong or unsupported statement makes the answer
  incorrect, even if it also contains correct parts that contradict it.
- If the candidate states the paper does not address something that the reference
  says the paper does address, grade incorrect. If the reference says the paper
  does not address it, a candidate that invents a finding is incorrect.
- Do not use outside knowledge; use only the reference materials given.

Return only valid JSON:
{
  "points_present": [{"point": "...", "present": true, "note": "..."}],
  "grade": "correct|partial|incorrect",
  "justification": "<one sentence>"
}
```

The judge sees no condition labels and no other candidates' answers, as in `judge-rubric-T1-T3.md`.

## 7. Worked Example (Synthetic Paper)

The paper is the **fictional** study from `T3-key-template.md` ("Spaced Retrieval Practice in Introductory Statistics: A Classroom Trial"). It does not exist, and none of its numbers are real.

```json
{
  "paper_id": "emp-00",
  "key_version": "1.0",
  "author": "XX",
  "written_date": "2026-11-15",
  "category": "empirical",
  "questions": [
    {
      "qid": "emp-00-q01",
      "type": "numerical",
      "question": "How many students took part in the trial, according to the sample description?",
      "answer": "412",
      "accepted_variants": ["412 students", "N = 412"],
      "required_points": [],
      "evidence": {"section": "3.2", "location": "Table 1", "quote": "N = 412"},
      "needs_sections": ["3.2"],
      "answerable_from_abstract": true,
      "scoring": "exact_numeric_tolerance:0",
      "partial_credit": null
    },
    {
      "qid": "emp-00-q02",
      "type": "factual",
      "question": "What was the standard-condition sections' study activity, as opposed to the retrieval quizzes?",
      "answer": "The standard homework schedule.",
      "accepted_variants": ["regular homework", "standard homework"],
      "required_points": [],
      "evidence": {"section": "3.1", "location": "paragraph 1", "quote": "six to standard homework"},
      "needs_sections": ["3.1"],
      "answerable_from_abstract": true,
      "scoring": "exact",
      "partial_credit": null
    },
    {
      "qid": "emp-00-q03",
      "type": "numerical",
      "question": "In the exam-score comparison in Table 2, how large is the reported difference between the retrieval group and the comparison group, and on what scale?",
      "answer": "6.1 points on a 100-point scale.",
      "accepted_variants": ["6.1", "6.1 points out of 100"],
      "required_points": ["6.1", "100-point scale"],
      "evidence": {"section": "4.1", "location": "Table 2", "quote": "difference of 6.1 points"},
      "needs_sections": ["4.1"],
      "answerable_from_abstract": true,
      "scoring": "rubric",
      "partial_credit": "0.5 if the value 6.1 is given without the scale"
    },
    {
      "qid": "emp-00-q04",
      "type": "location",
      "question": "In which section do the authors discuss the fact that sections were not randomly assigned, and what do they say it affects?",
      "answer": "Section 5.2 (limitations); it affects the causal interpretation of the difference.",
      "accepted_variants": ["limitations section", "Section 5.2"],
      "required_points": ["Section 5.2 or limitations section", "causal interpretation / ability to infer causation"],
      "evidence": {"section": "5.2", "location": "paragraph 1", "quote": "sections were not randomly assigned"},
      "needs_sections": ["5.2"],
      "answerable_from_abstract": false,
      "scoring": "rubric",
      "partial_credit": "0.5 if the section is correct but the implication is missing"
    },
    {
      "qid": "emp-00-q05",
      "type": "synthesis",
      "question": "How does the subgroup finding in Section 4.3 relate to the design described in Section 3.1, and what caution do the authors attach to it?",
      "answer": "The larger effect for low prior GPA students is an exploratory subgroup comparison within the same section-level design, so, given non-random section assignment, it should be treated cautiously.",
      "accepted_variants": [],
      "required_points": ["effect larger for low prior GPA", "subgroup comparison within the section-level design", "caution about non-random assignment"],
      "evidence": {"section": "4.3, 3.1, 5.2", "location": "4.3 paragraph 2; 3.1 paragraph 1; 5.2 paragraph 1", "quote": "the effect was larger among students with lower prior GPA"},
      "needs_sections": ["3.1", "4.3", "5.2"],
      "answerable_from_abstract": false,
      "scoring": "rubric",
      "partial_credit": "0.5 if at least two of three required points are present"
    },
    {
      "qid": "emp-00-q06",
      "type": "absence",
      "question": "Does the paper report a follow-up exam measuring retention after the semester ended? If so, what did it find?",
      "answer": "No. The paper reports no post-semester follow-up exam.",
      "accepted_variants": ["the paper does not report a follow-up", "not addressed"],
      "required_points": ["states no follow-up is reported"],
      "evidence": {"section": "full text", "location": "searched for 'follow-up', 'retention', 'delayed'; no matches", "quote": ""},
      "needs_sections": [],
      "answerable_from_abstract": false,
      "scoring": "llm_judge",
      "partial_credit": null
    }
  ],
  "notes": "Synthetic example; shows 6 of the 8-10 questions required for a real paper."
}
```

### What the example demonstrates

- **Abstract flags:** q01-q03 are answerable from the abstract; q04-q06 are not, which is how the "half or more not answerable from the abstract" rule is tracked (a real paper would have more of the latter).
- **Rubric points:** q05 lists three required points, enabling consistent partial credit.
- **Absence question:** q06 records the search terms used to confirm absence, and has no quote because there is nothing to quote.
- **Numerical question with condition:** q03 specifies the table and the scale, so the answer is unambiguous.

## 8. Quality Checklist (per file, before freezing)

- [ ] 8-10 questions; type quotas met
- [ ] Questions drawn from at least 4 sections, none from more than 2 questions per section
- [ ] At least 2 questions target the middle or late body
- [ ] At least half have `answerable_from_abstract: false`
- [ ] Every question has section, location, and a verbatim quote of 25 words or fewer (except absence questions, which record search terms)
- [ ] Numerical questions specify the condition and unit; tolerance defined
- [ ] Rubric and synthesis questions have 2-4 `required_points`; partial credit defined where applicable
- [ ] Absence questions verified by full-text search
- [ ] No question reveals another's answer; no trick wording
- [ ] Written before any model outputs were viewed
- [ ] Second-reader check on at least 30% of questions: a second person answers from the paper alone, blind to the key; disagreements trigger a rewrite of the question or key
- [ ] Closed-book probe run (per the selection protocol); questions answered correctly without the paper are flagged
- [ ] Committed with `key_version` and changelog entry

## 9. Optional: Validation Script Outline

`scoring/validate_T2.py` can check automatically:

- JSON parses and matches the schema; `qid` values are unique and follow `<paper_id>-qNN`
- Question count is 8-10 and type quotas are met
- Section coverage rules hold (at least 4 distinct sections; at most 2 questions per section)
- At least half of the questions have `answerable_from_abstract: false`
- Every non-absence quote is 25 words or fewer and occurs (fuzzy match) in `data/papers/<paper_id>.txt`
- `scoring` is one of the allowed modes; `rubric` questions have at least 2 `required_points`
- Absence questions: confirm that the recorded search terms return no matches in the paper text

## 10. Sources and Caveats

This template is my own design, based on common practice for held-out QA construction with evidence pointers and validation. It is not taken from a specific published standard, and I did not look up references for it in this session. The worked example is entirely fictional and should be removed from any published dataset.

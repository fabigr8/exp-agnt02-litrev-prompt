# T3 Key Template: Key-Fact Extraction Reference

Companion to `experiment-outline.md`, `paper-selection-and-answer-key-protocol.md`, and `judge-rubric-T1-T3.md` | Status: draft v0.1

One T3 key is written per paper. The same key serves as the reference for T3 scoring and as the coverage reference for the T1 summary rubric.

## 1. Rules for Writing a Key

1. **Write from the paper only.** Never look at model outputs while writing or revising a key.
2. **One fact per item (atomic).** If an item contains "and" joining two facts, split it.
3. **Self-contained statements.** Each item must be understandable and checkable without the other items.
4. **Include specifics the paper gives.** Numbers, direction of effect, scope, and conditions belong in the statement, because the judge awards partial credit when they are missing.
5. **Use the paper's own claims.** Record what the paper states, not what you think is true. Attribute stated limitations to the authors.
6. **Evidence pointer for every item.** Section and location, plus a short verbatim quote (25 words max) so the item can be audited.
7. **Weights:** default 1. At most 2 items per paper get weight 2 (the main result or central argument). Decide while writing; do not change after the pilot.
8. **Item count:** 8-16 items per paper, scaled to paper length (see Section 4).
9. **No outside knowledge.** If an item requires context not in the paper, drop it or rewrite it.
10. **Wording independence.** Paraphrase the paper; the judge matches by meaning, so avoid wording that only matches the paper's exact phrasing.

## 2. Fields (Checklist)

| Field ID | Applies to | What to capture | Typical items |
|----------|-----------|------------------|---------------|
| `research_question` | all | The question, goal, or purpose the paper states | 1 |
| `method` | all | Approach, design, or proof strategy | 2-3 |
| `main_result` | all | Main findings (empirical), main argument or theorem (theory), main synthesis (review), main conclusions (report) | 2-4 (up to 2 weight-2) |
| `contribution` | all | What the authors say is new or useful | 1-2 |
| `limitations` | all | Limitations the authors state; use `none stated` if absent | 1-3 |
| `scope_data` | empirical, review, report | Data, population, sample size, time window, inclusion criteria, coverage | 1-3 |
| `definitions_assumptions` | theory | Key definitions, assumptions, or conditions the results depend on | 2-3 |
| `recommendations` | report | Recommendations or implications stated | 1-3 |

Items from fields that do not apply to the paper's category are omitted, not left empty.

## 3. File Format

Path: `data/answer_keys/T3/<paper_id>.json`

```json
{
  "paper_id": "<category-prefix>-<nn>",
  "key_version": "1.0",
  "author": "<initials>",
  "written_date": "YYYY-MM-DD",
  "category": "empirical|theory|review|report",
  "items": [
    {
      "key_id": "<paper_id>-k01",
      "field": "research_question",
      "statement": "<atomic, self-contained statement>",
      "weight": 1,
      "evidence": {
        "section": "<section number or name>",
        "location": "<paragraph, table, figure, or page>",
        "quote": "<verbatim, 25 words max>"
      },
      "specifics_required": ["<number, direction, or scope that must appear for a full match>"]
    }
  ],
  "limitations_stated": true,
  "notes": "<anything unusual about the paper, e.g. unconventional structure>"
}
```

Field notes:

- `specifics_required`: lists exactly what separates a `full` match from a `partial` one. Empty list means the gist alone earns a full match.
- `limitations_stated`: set `false` if the paper states none; then include one `limitations` item with statement `"The paper states no limitations."`
- `key_version`: increment on any change after freezing and record the reason in `data/answer_keys/CHANGELOG.md`.

## 4. Item-Count Guide

| Paper length (clean-text tokens) | Items |
|----------------------------------|-------|
| Under 15k | 8-10 |
| 15k-40k | 10-13 |
| Over 40k (long reports) | 13-16 |

Keep the count comparable across papers in the same category so T3 scores are comparable.

## 5. Worked Example (Synthetic Paper)

The paper below is **invented for illustration only**. It does not exist, and none of its numbers are real.

> **"Spaced Retrieval Practice in Introductory Statistics: A Classroom Trial"** (fictional)
> Abstract (summarized): The authors ran a one-semester trial in 12 sections of an introductory statistics course (n = 412 students). Six sections received weekly spaced retrieval quizzes; six used the standard homework schedule. The retrieval group scored 6.1 points higher (on a 100-point scale) on the final exam. The effect was larger for students with low prior GPA. Limitations: sections were not randomly assigned, and instructors differed.

Example key:

```json
{
  "paper_id": "emp-00",
  "key_version": "1.0",
  "author": "XX",
  "written_date": "2026-11-15",
  "category": "empirical",
  "items": [
    {
      "key_id": "emp-00-k01",
      "field": "research_question",
      "statement": "The study asks whether weekly spaced retrieval quizzes improve exam performance in an introductory statistics course.",
      "weight": 1,
      "evidence": {"section": "1", "location": "paragraph 4", "quote": "we test whether weekly spaced retrieval quizzes improve final exam performance"},
      "specifics_required": ["spaced retrieval quizzes", "exam performance"]
    },
    {
      "key_id": "emp-00-k02",
      "field": "method",
      "statement": "The trial compared six course sections receiving weekly retrieval quizzes with six sections following the standard homework schedule.",
      "weight": 1,
      "evidence": {"section": "3.1", "location": "paragraph 1", "quote": "six sections were assigned to the retrieval condition and six to standard homework"},
      "specifics_required": ["12 sections split 6 vs 6", "retrieval quizzes vs standard homework"]
    },
    {
      "key_id": "emp-00-k03",
      "field": "method",
      "statement": "The trial ran for one semester.",
      "weight": 1,
      "evidence": {"section": "3.1", "location": "paragraph 2", "quote": "the trial ran for one semester"},
      "specifics_required": []
    },
    {
      "key_id": "emp-00-k04",
      "field": "scope_data",
      "statement": "The sample comprised 412 students enrolled in an introductory statistics course.",
      "weight": 1,
      "evidence": {"section": "3.2", "location": "Table 1", "quote": "N = 412"},
      "specifics_required": ["412 students"]
    },
    {
      "key_id": "emp-00-k05",
      "field": "main_result",
      "statement": "Students in the retrieval condition scored 6.1 points higher on the final exam (100-point scale) than the comparison group.",
      "weight": 2,
      "evidence": {"section": "4.1", "location": "Table 2", "quote": "difference of 6.1 points"},
      "specifics_required": ["retrieval group higher", "6.1 points"]
    },
    {
      "key_id": "emp-00-k06",
      "field": "main_result",
      "statement": "The benefit of retrieval practice was larger for students with lower prior GPA.",
      "weight": 1,
      "evidence": {"section": "4.3", "location": "paragraph 2", "quote": "the effect was larger among students with lower prior GPA"},
      "specifics_required": ["larger effect", "low prior GPA"]
    },
    {
      "key_id": "emp-00-k07",
      "field": "contribution",
      "statement": "The authors present the trial as classroom evidence for retrieval practice in a quantitative course, a setting with little prior field evidence.",
      "weight": 1,
      "evidence": {"section": "1", "location": "paragraph 5", "quote": "few field trials exist in quantitative courses"},
      "specifics_required": []
    },
    {
      "key_id": "emp-00-k08",
      "field": "limitations",
      "statement": "The authors note that sections were not randomly assigned to conditions.",
      "weight": 1,
      "evidence": {"section": "5.2", "location": "paragraph 1", "quote": "sections were not randomly assigned"},
      "specifics_required": ["non-random assignment"]
    },
    {
      "key_id": "emp-00-k09",
      "field": "limitations",
      "statement": "The authors note that different instructors taught the different sections.",
      "weight": 1,
      "evidence": {"section": "5.2", "location": "paragraph 2", "quote": "instructors differed across sections"},
      "specifics_required": ["instructor differences"]
    }
  ],
  "limitations_stated": true,
  "notes": "Synthetic example; not a real paper."
}
```

### What the example demonstrates

- **Atomicity:** the two stated limitations are separate items (k08, k09) rather than one combined item.
- **Specifics:** k05 requires both the direction and "6.1 points" for a full match; a candidate that says "retrieval group did better" earns `partial`.
- **Weights:** only k05 (the main result) has weight 2.
- **Method split:** design (k02) and duration (k03) are separate facts, since a candidate may get one without the other.
- **Authors' claims:** k07 records what the authors claim, phrased as such.

## 6. Category-Specific Guidance

**Empirical:** capture sample size, design, comparison, effect direction and magnitude, and stated limitations. Do not include p-values or statistics unless they are central to the claim.

**Theory:** items cover the definitions and assumptions, the main theorem or argument stated in words, the proof strategy at a high level, and stated scope or open problems. Avoid items that require reproducing formal notation; state results verbally, with the condition they depend on.

**Review:** items cover scope and inclusion criteria, the organizing taxonomy or themes, the main synthesized conclusions, identified gaps, and future directions. Keep taxonomy items at the level the review itself emphasizes.

**Long reports:** items cover mandate and scope, data sources, headline findings, recommendations, and stated caveats. Choose findings the executive summary and the body both emphasize, and spread items across at least 4 sections so skimming strategies are tested on mid-document content.

## 7. Quality Checklist (per key, before freezing)

- [ ] 8-16 items, within the guide for the paper's length
- [ ] Every item is atomic and self-contained
- [ ] Every item has section, location, and a verbatim quote of 25 words or fewer
- [ ] `specifics_required` filled for every item containing a number, direction, or scope
- [ ] At most 2 weight-2 items
- [ ] Applicable fields all represented; no empty fields included
- [ ] Limitations item(s) present (or `none stated` handled)
- [ ] Items drawn from at least 4 sections for long papers
- [ ] No outside knowledge; no wording copied wholesale from the paper
- [ ] Written before any model outputs were viewed
- [ ] Second-reader check done on at least 30% of keys (a second person extracts key facts blind, then compare; resolve differences and revise unclear items)
- [ ] Committed with `key_version` and changelog entry

## 8. Optional: Validation Script Outline

A small script (`scoring/validate_keys.py`) can check each key file automatically:

- JSON parses and matches the schema above
- `key_id` values are unique and follow the `<paper_id>-kNN` pattern
- Every item has a non-empty `evidence.quote` of 25 words or fewer
- Count of weight-2 items is at most 2
- Item count falls within the guide for the paper's token count (read from `data/papers.csv`)
- Each quote actually occurs (fuzzy match) in `data/papers/<paper_id>.txt`, flagging items whose evidence cannot be found

## 9. Sources and Caveats

This template is my own design, building on common practice for atomic fact-based evaluation. It is not taken from a specific published standard, and I did not look up references for it in this session. The worked example is entirely fictional and should be deleted from any published dataset.

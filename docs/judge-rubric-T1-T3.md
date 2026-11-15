# Judge Rubric: T1 (Summary) and T3 (Key-Fact Extraction)

Companion to `experiment-outline.md` and `paper-selection-and-answer-key-protocol.md` | Status: draft v0.1

## 0. Design Principles

1. **Reference-based.** The judge scores against the frozen T3 key (atomic key points per paper), not against its own impression of the paper.
2. **Blinded.** The judge never sees the condition ID, strategy block, model name, or run metadata. Outputs are shuffled and relabeled.
3. **Atomic matching over holistic scores.** Where possible, judge item-by-item (match / partial / no match) and compute scores in code, not by asking the judge for a number.
4. **Length-resistant.** Longer or more structured output must not score higher by default. Precision and proportionality dimensions penalize padding.
5. **Pilot before use.** Calibrate on 2-3 papers with human scoring; revise the rubric before the main run. Never revise after the main run starts.

## 1. Judge Inputs

For each judged output the judge receives:

- `paper_text`: the frozen clean text (needed to verify accuracy claims)
- `reference_key`: the T3 key for the paper (atomic key points, see Section 4)
- `candidate_output`: the model output, with no condition labels
- `task_type`: `T1` or `T3`

The judge does not receive other candidates' outputs (no pairwise or ranking context), to avoid cross-candidate contamination.

## 2. T1: Summary Rubric

Score each dimension on a 0-2 scale. The judge returns a short justification and evidence for each.

### 2.1 Dimensions

| Dimension | 0 | 1 | 2 |
|-----------|---|---|---|
| **D1 Coverage** | Misses most key points, or covers only the introduction | Covers about half of the key points, or covers key points only partly | Covers nearly all key points from the reference key, including the main result or argument |
| **D2 Accuracy** | Contains one or more claims that contradict the paper, or several unsupported claims | Mostly accurate with 1-2 minor unsupported or imprecise claims | All claims verifiable in the paper; no contradictions |
| **D3 Proportionality** | Emphasis is badly off (e.g. mostly background, little on results; or minor detail dominates) | Emphasis is partly right but skewed | Emphasis matches the paper's own weight: main contribution and results receive the most space |
| **D4 Concision** | Padded, repetitive, or reproduces large passages of the paper | Some redundancy or filler | Dense, no filler, appropriate length for the content |

Notes:

- D1 is also computed automatically from item matching (Section 4); report both the judged D1 and the computed coverage, and flag disagreements above 0.5 points on a normalized scale.
- D2 uses the paper text as ground truth. A claim that is true in the world but not supported by this paper counts as unsupported.
- D4 is judged relative to content, not raw word count: a long summary of a long report can score 2.

### 2.2 Aggregate

- `T1_score = D1 + D2 + D3 + D4` (0-8), also reported as the mean per dimension.
- Do not weight dimensions in the main analysis. Optionally report an accuracy-weighted variant (D2 x 2) as a sensitivity check.

### 2.3 Severe-error flag

The judge sets `severe_error = true` if the summary contains a claim that reverses or fabricates a main result, method, or conclusion. Report the severe-error rate per condition separately from the score.

## 3. T1 Judge Prompt (draft)

```
You are evaluating a candidate summary of a research paper against a reference key.
You will receive: (1) the full paper text, (2) a reference key listing the paper's
key points, (3) a candidate summary.

Evaluate the candidate summary only. Do not reward length, formatting, or confident
tone. Verify every claim against the paper text, not against your own knowledge.

Score each dimension from 0 to 2 using these definitions:
[INSERT TABLE FROM SECTION 2.1]

Procedure:
1. For each key point in the reference key, decide whether the summary covers it:
   "full", "partial", or "none". Quote or point to the relevant summary text.
2. List any claims in the summary that are not supported by the paper or that
   contradict it. Mark each as "unsupported" or "contradicts".
3. Assign D1-D4 with a one-sentence justification each.
4. Set severe_error to true only if a main result, method, or conclusion is
   reversed or fabricated.

Return only valid JSON in this format:
{
  "key_point_coverage": [{"key_id": "...", "coverage": "full|partial|none", "evidence": "..."}],
  "problem_claims": [{"claim": "...", "type": "unsupported|contradicts", "note": "..."}],
  "scores": {"D1": 0, "D2": 0, "D3": 0, "D4": 0},
  "justifications": {"D1": "...", "D2": "...", "D3": "...", "D4": "..."},
  "severe_error": false
}
```

## 4. T3: Key-Fact Extraction Scoring

### 4.1 Reference key structure

Written once per paper, as atomic statements (one fact per item), following the T3 checklist in the protocol:

```json
{
  "paper_id": "emp-01",
  "key_version": "1.0",
  "items": [
    {"key_id": "emp-01-k01", "field": "research_question",
     "statement": "...", "weight": 1, "evidence": "Section 1, paragraph 2"},
    {"key_id": "emp-01-k02", "field": "method",
     "statement": "...", "weight": 1, "evidence": "Section 3.1"}
  ],
  "limitations_stated": true
}
```

- All items have weight 1 by default; mark at most 2 items per paper as weight 2 (main result, central argument). Decide this when writing the key, not later.
- If the paper states no limitations, include a `field: "limitations"` item with statement `"none stated"`.

### 4.2 Matching rules

For each key item, the judge decides whether the candidate output contains a matching item:

| Match | Credit | Definition |
|-------|--------|------------|
| `full` | 1.0 | Same fact, same specifics (numbers, direction, scope) |
| `partial` | 0.5 | Correct gist but missing a required specific, or overly vague (e.g. gives direction but no magnitude where the key has one) |
| `none` | 0 | Absent, or contradicts the key |

For each candidate item that matches no key item, the judge decides:

| Label | Definition |
|-------|------------|
| `supported_extra` | Not in the key but verifiably correct per the paper (not penalized in precision, but not credited in recall) |
| `unsupported` | Not verifiable in the paper |
| `contradicts` | Conflicts with the paper |

### 4.3 Metrics (computed in code from the judge JSON)

- `recall = sum(weight x credit) / sum(weight)`
- `precision = (matched_candidate_items + supported_extra) / total_candidate_items`
- `F1 = 2PR / (P + R)`
- `hallucination_rate = (unsupported + contradicts) / total_candidate_items`
- Report separately: contradiction count, and field-level recall (per checklist field), since strategies may differ on e.g. limitations vs. results.

### 4.4 T3 Judge Prompt (draft)

```
You are scoring a candidate's key-fact extraction for a research paper against a
reference key. You will receive: (1) the full paper text, (2) the reference key
(atomic items), (3) the candidate extraction.

Rules:
- Match by meaning, not wording. A match requires the same facts and specifics.
- "partial" means correct gist but a required specific (number, direction, scope)
  is missing or vague.
- Verify any candidate item that does not match a key item against the paper text.
  Label it supported_extra, unsupported, or contradicts.
- Do not reward length or formatting. Do not use outside knowledge.

Procedure:
1. Split the candidate extraction into atomic items (one fact each).
2. For each reference key item, find the best-matching candidate item (or none)
   and assign full / partial / none.
3. For each candidate item not used in a match, assign supported_extra /
   unsupported / contradicts.

Return only valid JSON:
{
  "candidate_items": [{"cid": "c1", "text": "..."}],
  "key_matches": [{"key_id": "...", "match": "full|partial|none", "cid": "c1|null", "note": "..."}],
  "unmatched_candidate_items": [{"cid": "c2", "label": "supported_extra|unsupported|contradicts", "note": "..."}]
}
```

## 5. Judge Configuration

- **Judge model:** a strong model different from the models under test, if possible (reduces self-preference bias). If the same family must be used, note it as a limitation and report results from a second judge on a subset.
- **Temperature:** 0 for the judge. Run 2 passes on a 20% subset to measure judge self-consistency.
- **Output validation:** reject and rerun any judge output that fails the JSON schema; log the rerun count.
- **Randomization:** shuffle candidate order across the judging queue; relabel candidate IDs with random hashes; store the mapping separately.
- **Length control:** strip formatting differences that reveal a condition (e.g. headers named after SQ3R steps like "Survey" or "Recite"). If a candidate output contains the strategy's own step labels, remove those labels before judging and record that you did so.

## 6. Human Calibration and Agreement

1. **Pilot set:** 2-3 papers x (baseline + 3 strategies) x 1 sample = about 12 outputs. You score them independently of the judge, blind.
2. **Compare:** per-dimension agreement (weighted Cohen's kappa or simple exact/within-1 agreement for 0-2 scores), and correlation of T3 recall/precision.
3. **Revise rubric wording** where disagreements cluster. Document changes in the changelog. Re-pilot once with fresh outputs.
4. **Freeze** the rubric and judge prompts (version tag, e.g. `rubric-v1.0`).
5. **Main run spot-check:** human-score a random 10-15% of judged outputs, stratified by category and condition. Report agreement in the post. If agreement falls below your pre-set threshold (suggested: weighted kappa under 0.6, or T3 recall correlation under 0.8), flag affected results as low-confidence.

## 7. Known Biases and Checks

| Bias | Check |
|------|-------|
| Verbosity bias | Correlate scores with output token count within each condition; report the correlation; compare against D4 and precision |
| Format bias | Compare scores for bullet vs. prose outputs from the same condition |
| Self-preference | Rescore a subset with a second judge from a different family |
| Position/order effects | Randomized queue (Section 5); check score drift over queue position |
| Key-writer bias | Second-reader validation of keys (protocol Section 3.4); keep keys independent of model outputs |
| Anchoring on strategy labels | Strip labels (Section 5) |

## 8. Outputs

Per judged output, save to `scoring/judgments/<run_id>.json`:

- the judge's raw JSON
- computed metrics (T1: D1-D4, total, severe_error; T3: recall, precision, F1, hallucination_rate, field-level recall)
- judge model, prompt version, rubric version, timestamp, rerun count

Aggregation scripts live in `scoring/aggregate.py`; analysis consumes only the computed metrics, never the raw judge text.

## 9. Open Items

- [ ] Decide judge model(s) and second-judge subset
- [ ] Write T3 keys for the pilot papers
- [ ] Human-score the pilot set and compute agreement
- [ ] Set the agreement thresholds before the pilot (pre-register)
- [ ] Decide whether to add a pairwise comparison mode as a robustness check (not in v0.1)
- [ ] Freeze rubric and prompts as `rubric-v1.0`

## 10. Sources and Caveats

This rubric is my own design based on common LLM-as-judge practice (reference-based scoring, blinding, atomic item matching, human calibration, bias checks). It is not taken from a specific published standard, and I did not look up references for it in this session. If you want citable grounding for the blog, useful search topics are LLM-as-a-judge reliability and bias studies, and atomic-fact-based evaluation of summaries and long-form text.

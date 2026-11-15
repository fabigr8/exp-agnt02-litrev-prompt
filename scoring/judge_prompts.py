"""Judge prompts, copied from the docs (draft v0.1). Frozen as rubric-v1.0 after the pilot.

T2: docs/T2-key-template.md section 6; T3: docs/judge-rubric-T1-T3.md section 4.4; T4: docs/T4-planted-error-template.md section 6.
"""
PROMPT_VERSION = "draft-v0.1"

T2 = """You are grading a candidate answer to a question about a research paper against a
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
}"""

T3 = """You are scoring a candidate's key-fact extraction for a research paper against a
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
}"""

T4 = """You are grading a model's error report on a modified research paper against a log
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
}"""

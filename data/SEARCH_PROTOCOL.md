# Paper search protocol (written before any searching)

Implements protocol sections 1.1-1.6 (`docs/paper-selection-and-answer-key-protocol.md`). Status: v1.4 (v1.0 committed before the first search; amended several times, see changelog).

## Targets

4 categories x **1 paper** = 4 papers (Lean design; was 16). Candidate pool: 3-4 per category, each from a different domain slot below. If you collect more, the seeded draw picks among them.

## Eligibility (screen every candidate; log every rejection in `data/selection_log.csv`)

1. Full text freely available and **licence recorded and verified on the source page**: CC BY / CC BY-SA / CC0 / public domain (US federal works) / CC BY IGO. Exclude NC/ND licences and anything unclear, because the text is sent to third-party model APIs and excerpts may be published.
2. **First publicly posted on or after 2026-09-01 (up to the search date, 2026-11-15); prefer the newest.** The date is that of the first public version (v1 for preprints); a later revision of an older preprint does not count. Recent papers are the main contamination control: they are assumed to post-date the training data of the models used (vendor cut-off dates to be recorded in `PREREGISTRATION.md`; the local model's is likely earlier, and none of this is verified). The closed-book probe can still be run as a check. Record the exact first-posted date. (Amended twice from v1.0, see changelog.)
3. Category fit and length (clean-text tokens, estimated at ~1.33 x words): empirical 6k-15k, theory 8k-20k, review **10k-40k** (lower bound amended from 15k, see changelog v1.4), report 40k-100k.
4. Conventional heading structure (at most 1 unconventional per category, flagged).
5. Cleanly extractable text; key results not only in figures or appendices.
6. Exclusions: papers about LLMs, prompting or AI evaluation; authors the experimenter knows; heavily covered or famous papers; retracted or heavily corrected papers.

## Domain slots (one search slot each; one query per slot, top results in rank order)

| Category | Slot 1 | Slot 2 | Slot 3 | Slot 4 |
|----------|--------|--------|--------|--------|
| Empirical | public health | ecology / environment | psychology / education | economics |
| Theory | pure mathematics | theoretical computer science | economic theory | theoretical physics |
| Review | clinical medicine (systematic review) | ecology / climate | neuroscience / psychology | engineering / materials |
| Report | government audit or oversight | technical standards | energy / climate policy | development economics |

Rules: with 1 paper per category, each category's paper comes from one slot; use a different domain across categories where possible. (If the design grows back to 4 per category, they come from 4 different slots.)

## Sources and query templates

- Empirical, review: PLOS journals, eLife, Frontiers, BMC / other fully open-access journals (CC BY). Query: `"<slot topic>" open access CC BY <article type> November 2026`, article type = research article / systematic review.
- Theory: arXiv papers with a CC BY licence (check the arXiv abstract page licence line). Query: `arXiv CC BY <slot topic> theorem 2026`.
- Report: US GAO, NIST, CBO (public domain); OECD, World Bank (CC BY IGO); EU Commission publications (CC BY 4.0). Query: `<slot topic> report <source> 2026 pdf`.
- Search tool: web search (US-only index). Take results in rank order, skipping ineligible ones; take at most 3 eligible candidates per slot. Candidate collection is not a random sample of the literature; this is a stated limitation.

## Selection steps

1. Collect candidates by the queries above; record them in `data/candidates.csv` (metadata and licence status only, no downloads).
2. Screen against eligibility by opening each source page; set `licence_verified`, `pages`, `status` (accepted / rejected) and a reason for each rejection in `data/selection_log.csv`.
3. From accepted candidates, make the seeded draw with `scoring/select_papers.py` (seed in `PREREGISTRATION.md`): shuffle accepted candidates with the seed, then take the first accepted candidate from each of 4 distinct domain slots per category.
4. Download, extract, check and hash the text (protocol section 2); run the closed-book contamination probe; apply the replacement rule (replacement is the next candidate in the same category's shuffled order, from an unused slot where possible).
5. Freeze: `dataset-v1.0` tag.

## Known limitations

- Candidates come from one search engine, in rank order within slot, which favours popular results.
- Recent papers may be new enough to avoid contamination but are harder to find in quantity; the probe, not the date, is the contamination test.
- Licence data in search snippets is unreliable: nothing is accepted until the source page says so.

## Changelog

- **v1.1, 2026-11-15:** Date window changed from 2025-01-01 to 2026-10-31 (prefer recent) to **2026-11-02 to 2026-11-15**, at the experimenter's request, so that every paper post-dates all model training data. The "at least 1 per category in the last 12 months" rule is dropped as redundant. This change was made after one batch of 8 searches (empirical and theory slots) under v1.0. Those searches returned only snippets with unverified licences and no paper was recorded as a candidate or accepted, so no selection depended on the old window. The review and report slots had not been searched. Newly relevant limitation: the search index lags real publication dates, so very recent papers may be hard to surface; if a slot yields no eligible paper, widen it to the last 30 days and log that here.
- **v1.2, 2026-11-15:** Design cut to Lean: 1 paper per category (4 total), candidate pool 3-4 per category. Candidate collection is done by the experimenter by hand (no collector scripts); screening and the seeded draw (`scoring/select_papers.py`, not yet written) still apply if more than one candidate per category is collected. The 2026-11-02 to 2026-11-15 window is unchanged.
- **v1.3, 2026-11-15:** Date window relaxed from 2026-11-02..2026-11-15 to **first posted on or after 2026-09-01**, at the experimenter's request, after screening showed too few eligible papers in a two-week window (a bioRxiv paper first posted 2026-09-03 was otherwise a good empirical fit). Rule clarified: the first-posting date counts, not the date of a later version. This change was made after 7 candidates had been looked at; the effect on selection is visible in `data/selection_log.csv` (candidates rejected or accepted under each window are noted there).
- **v1.4, 2026-11-15:** Review length range lowered from 15k-40k to **10k-40k tokens**, at the experimenter's request. Reason: within the freshness window, the PLOS review articles checked (6 of about 30 listed) estimated at 5.4k-10.4k tokens, so the original lower bound excluded all of them. The recommended review (PLOS NTDs, 10.1371/journal.pntd.0014843, estimated ~10.4k tokens from the API body word count) was found under this deviation; its length must be re-measured on the cleaned text. Consequence: the review is closer in length to the empirical and theory papers, so the review category stresses long-document reading less than planned, and the long report remains the only long-context test.

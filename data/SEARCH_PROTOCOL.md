# Paper search protocol (written before any searching)

Implements protocol sections 1.1-1.6 (`docs/paper-selection-and-answer-key-protocol.md`). Status: v1.0, committed before the first search.

## Targets

4 categories x 4 papers = 16 papers. Candidate pool: 8-12 per category (2-3 per domain slot below).

## Eligibility (screen every candidate; log every rejection in `data/selection_log.csv`)

1. Full text freely available and **licence recorded and verified on the source page**: CC BY / CC BY-SA / CC0 / public domain (US federal works) / CC BY IGO. Exclude NC/ND licences and anything unclear, because the text is sent to third-party model APIs and excerpts may be published.
2. Published 2025-01-01 to 2026-10-31. Prefer the most recent; at least 1 per category published in the last 12 months (since 2025-11-15). Newer than the models' training cut-offs is better; the closed-book probe decides.
3. Category fit and length (clean-text tokens, estimated at ~1.33 x words): empirical 6k-15k, theory 8k-20k, review 15k-40k, report 40k-100k.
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

Rules: final 4 papers per category come from 4 different slots (so at least 3 domains, at most 2 per domain, as the protocol requires).

## Sources and query templates

- Empirical, review: PLOS journals, eLife, Frontiers, BMC / other fully open-access journals (CC BY). Query: `"<slot topic>" open access CC BY <article type> 2026`, article type = research article / systematic review.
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

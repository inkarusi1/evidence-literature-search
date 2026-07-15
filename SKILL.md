---
name: evidence-literature-search
description: Search, screen, and synthesize scholarly literature with auditable evidence trails. Use when Codex needs to find academic papers, map a research field, answer a question from published research, trace citations, prepare a narrative or scoping review, or support a reproducible systematic-search workflow. Queries OpenAlex, Crossref, and Semantic Scholar; normalizes and deduplicates metadata; and validates claim-to-source evidence ledgers without pretending that metadata checks prove semantic support.
---

# Evidence Literature Search

Retrieve current scholarly metadata with deterministic tools, then use model judgment for query design, screening, full-text reading, and synthesis.

## Guardrails

- Treat API results as candidates, not evidence.
- Support substantive claims with inspected abstracts or full text. Prefer full text for methods, numbers, comparisons, limitations, and causal claims.
- Record an exact supporting excerpt and locator for every load-bearing claim.
- Distinguish metadata verification from semantic verification. A valid DOI proves identity, not support for a claim.
- Never fabricate result counts, screening decisions, quotes, locators, access status, or review completeness.
- Do not rank quality by citation count, author prestige, institution, or journal brand alone.
- Label preprints, non-peer-reviewed material, inaccessible full text, retractions, and corrections when known.
- Do not call a search systematic or exhaustive unless its protocol, databases, exact queries, dates, counts, exclusions, and limitations are recorded.

## Choose The Mode

- **Discovery**: Find anchors, terminology, reviews, and adjacent work. Optimize for learning and iteration.
- **Narrative review**: Search multiple framings, inspect the most relevant evidence, and synthesize themes and disagreements.
- **Systematic-search support**: Define criteria before screening and preserve a reproducible search log. Read [review-protocols.md](references/review-protocols.md) before proceeding.

Do not imply that this skill alone performs a publishable systematic review or meta-analysis. Human dual screening, domain databases, risk-of-bias assessment, and statistical analysis may still be required.

## Retrieve Candidates

Run the bundled search tool from the skill directory:

```bash
python scripts/search_literature.py \
  --query "retrieval-augmented generation factuality evaluation" \
  --sources openalex,crossref,semantic-scholar \
  --from-year 2022 \
  --limit 25 \
  --output search-results.json
```

`--limit` applies per source. Set `S2_API_KEY` to improve Semantic Scholar rate limits; the other sources do not require keys. Pass `--mailto` for polite OpenAlex and Crossref API usage.

Use multiple query framings when concepts have synonyms or disputed terminology. Preserve every exact query, source, date filter, execution time, and source error from the output. Do not merge separate search runs in prose; retain their machine-readable files.

The script:

- queries sources concurrently;
- preserves source-specific identifiers and ranks;
- normalizes DOI values;
- deduplicates by DOI, then normalized title plus year;
- merges metadata without inventing missing values;
- reports partial API failures explicitly.

It does not assess study quality, peer-review status, relevance, or whether a paper supports a claim.

## Screen And Inspect

1. Define the question and constraints from context. Ask only when a missing choice materially changes the search.
2. Generate query variants and run the retrieval script.
3. Screen titles and abstracts against explicit criteria. Record exclusion reasons for systematic-search work.
4. Use strong seed papers to inspect references and citing papers when available through the current tool environment.
5. Obtain and read full text for load-bearing evidence. If only an abstract is available, say so.
6. Check corrections, retractions, duplicate reports, and later versions when consequential.
7. Synthesize across studies. Separate consensus, disagreement, uncertainty, and absence of evidence.

Prefer relevance and evidentiary fit over popularity. Include credible negative results and methodological critiques when they bear on the question.

## Build An Evidence Ledger

Create JSON in this shape:

```json
{
  "claims": [
    {
      "claim": "The precise claim used in the synthesis.",
      "assessment": "supports",
      "evidence": [
        {
          "source_id": "10.1234/example",
          "quote": "Exact excerpt from the inspected source.",
          "scope": "full-text",
          "locator": {"type": "page", "value": "7"},
          "url": "https://doi.org/10.1234/example"
        }
      ],
      "notes": "Limits on interpretation or transferability."
    }
  ]
}
```

Validate its structure and source linkage:

```bash
python scripts/validate_evidence.py evidence.json --sources search-results.json
```

The validator catches missing quotes, locators, source IDs, unknown source IDs, and metadata-only evidence. It cannot determine whether a quotation logically supports the claim; inspect that relationship yourself.

## Deliver Results

Adapt the format to the request, but normally include:

1. Scope and search date
2. Search strategy and limitations
3. Main findings with source-linked claims
4. Areas of agreement and disagreement
5. Evidence limitations and open questions
6. Selected paper table with stable identifiers
7. Search log and evidence-ledger paths when files were created

Use calibrated language. State `no evidence found in this search` rather than `no evidence exists`.

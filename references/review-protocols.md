# Review Protocols

Read this reference only for scoping reviews, systematic searches, or work that must be reproducible.

## Contents

1. Review type
2. Protocol record
3. Search construction
4. Screening
5. Evidence extraction
6. Quality boundaries
7. Reporting

## Review Type

Choose the label that matches the work actually performed:

- **Narrative review**: Selective synthesis intended to explain a field or question.
- **Scoping review**: Structured mapping of concepts, evidence types, and gaps.
- **Systematic review**: Protocol-driven search, screening, appraisal, and synthesis designed to answer a focused question.
- **Meta-analysis**: Statistical combination of compatible effect estimates. This skill does not implement it.

Do not upgrade the label because the output looks formal.

## Protocol Record

Record before screening:

- research question and review type;
- population, intervention/exposure, comparator, outcome, or domain-specific equivalents;
- date, language, publication-type, geography, and study-design constraints;
- inclusion and exclusion criteria;
- databases and interfaces;
- planned query variants;
- deduplication rule;
- screening and conflict-resolution procedure;
- data fields and appraisal instrument;
- protocol deviations with reasons.

## Search Construction

For each concept, identify controlled vocabulary where supported, free-text synonyms, abbreviations, spelling variants, and earlier terminology. Combine synonyms with `OR` and concepts with `AND`; use `NOT` sparingly.

Use the bundled APIs for broad discovery and cross-database deduplication. For a publishable systematic review, also use the authoritative domain databases required by the field, such as PubMed/MEDLINE, Embase, PsycINFO, Web of Science, Scopus, IEEE Xplore, ACM Digital Library, or discipline-specific indexes. Document the exact interface because coverage and syntax differ.

Save for every run:

- exact query as executed;
- source and interface;
- UTC execution timestamp;
- filters and requested limit;
- returned count and pagination limits;
- raw result artifact;
- errors, retries, and inaccessible sources.

API limits mean a returned candidate count is not necessarily the database's total hit count.

## Screening

Apply criteria in a declared order:

1. Deduplicate records.
2. Screen title and abstract.
3. Retrieve full text.
4. Screen full text and record one primary exclusion reason.
5. Link multiple reports of the same study.

For high-stakes or publishable work, use two independent human screeners and a resolution process. An LLM may assist prioritization or extraction but should not be represented as independent human screening.

Maintain counts for identification, deduplication, title/abstract screening, full-text assessment, exclusions by reason, and final inclusion. Build a PRISMA diagram only from recorded counts, never estimated values.

## Evidence Extraction

Extract only what the inspected source supports:

- stable identifiers and version;
- study design, setting, population, sample size, and dates;
- intervention/exposure and comparator;
- outcomes and measurement definitions;
- effect estimates with uncertainty;
- limitations, funding, and conflicts;
- exact excerpts and locators supporting synthesized claims.

Separate author-reported conclusions from reviewer interpretation. Mark evidence derived only from abstracts.

## Quality Boundaries

Use a domain-appropriate appraisal tool rather than a universal score. Examples include RoB 2, ROBINS-I, QUADAS-2, Newcastle-Ottawa, CASP, and AMSTAR 2. Do not claim an appraisal was completed unless its required judgments were actually recorded.

Citation count, journal impact factor, author h-index, institution, and model-generated relevance are discovery signals, not substitutes for appraisal.

Do not statistically pool studies without checking compatible estimands, populations, outcomes, designs, and variance information.

## Reporting

Report:

- what was searched and when;
- what was not searched;
- screening counts and reasons;
- characteristics of included studies;
- appraisal method and judgments;
- findings with uncertainty and heterogeneity;
- publication, language, access, and indexing biases;
- deviations from the protocol;
- raw search and evidence artifacts.

Use `the search did not identify` instead of universal absence claims.

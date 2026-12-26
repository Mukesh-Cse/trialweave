# Product and system design

## Decision contract

A review team imports a screened bibliography and any existing study assignments. A research librarian checks candidate reports, a reviewer accepts or rejects links, and a lead resolves disputes. The output is a versioned study-to-report map with cited evidence, unresolved records and a decision log. The review team owns eligibility, outcome extraction and clinical interpretation.

Start with English-language reports of randomized cardiovascular trials. Support one review at a time and 50–500 references. A study may have a protocol, primary report, follow-up, subgroup analysis or correction. One report can cover several trials. A shared trial does not guarantee identical participants or interchangeable outcome measurements.

**Example workflow**

1. Import RIS or a CSV with titles, years and optional identifiers. Display duplicates, invalid IDs and missing abstracts. Preserve each input row and its original key.
2. Present a proposed SPRINT group with the primary cardiovascular report and a later cognitive follow-up. The reviewer sees publication roles, the common trial identity and changes in follow-up. A separate ACCORD candidate shares treatment targets but has conflicting population evidence. [SPRINT protocol](https://cdn.clinicaltrials.gov/large-docs/62/NCT01206062/Prot_000.pdf) [Primary report](https://pubmed.ncbi.nlm.nih.gov/26551272/) [Follow-up](https://pubmed.ncbi.nlm.nih.gov/39819096/) [ACCORD](https://pubmed.ncbi.nlm.nih.gov/20228401/)
3. Click a reason to inspect both evidence spans. Accept the SPRINT link, reject the ACCORD link and defer an ambiguous report. A rejected edge blocks indirect merging. Preserve all original citations.
4. Export study IDs, report IDs, roles, review status and evidence pointers. Reopen an import after a correction. Only affected decisions are flagged for renewed review. An explicit split restores prior assignments and generates a new export version.

This is a walkthrough grounded in public records. The grouping and UI are proposed behavior.

## Architecture

```mermaid
flowchart LR
    A[Reviewer] --> B[FastAPI and authorization]
    B --> C[(PostgreSQL and pgvector)]
    B --> D[Object storage]
    C --> E[Durable jobs]
    E --> F[Ingestion worker]
    F --> G[Registry and publication adapters]
    F --> D
    F --> C
    E --> H[Matching worker]
    H --> I[Candidate retrieval]
    I --> J[Pair scoring and evidence checks]
    J --> K[Constrained assignment]
    K --> C
    C --> B
    B --> L[Reviewed export]
```

**Data model**

- SourceRecord stores corpus, external identifier, retrieval time, source version, license and content digest. An immutable revision references its raw object. A withdrawal creates a tombstone and invalidates derived evidence.
- Report represents a publication. Study represents a trial, with optional registry aliases. ReviewMembership links them many-to-many with scope, role and state. A bibliographic duplicate maps to the same report. A separate follow-up stays a distinct report.
- Evidence stores document revision, field or section path, start and end offsets, text digest and extraction version. A claim points to one or more spans. Evidence for a match should cover both sides.
- Proposal stores candidates, score, conflicts, alternative assignment, feature and model versions. Decision stores actor, prior revision, resulting revision and reason. A review snapshot fixes source, decision and model versions for export.

## Ingestion and data rights

| Source and access | Purpose and preprocessing | Restrictions and limitations |
|---|---|---|
| [ClinicalTrials.gov API v2](https://www.clinicaltrials.gov/data-about-studies/learn-about-api) | Fetch study JSON by NCT ID or paged search. Parse arms, eligibility, enrollment, dates, titles, sponsor and references. Distinguish planned from actual enrollment and results references from background. | Review [terms](https://www.clinicaltrials.gov/about-site/terms-conditions) before download. Attribute, keep distributed data current, display processing date and describe changes. Check third-party rights. Exclude contacts. Registry references can be incomplete or unrelated. |
| [PubMed](https://pubmed.ncbi.nlm.nih.gov/download/) and [E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25497/) | Batch fetch by PMID and search for missing records. Parse XML into structured abstract sections, publication types, authors, identifiers and correction links. Reconcile updates and deletions. | Follow [NCBI policies](https://www.ncbi.nlm.nih.gov/home/about/policies/) and request limits. Start at ≤3 requests per second without an API key. Abstracts may carry copyright. Restrict storage and processing to authorized uses. Publish IDs and derived metrics only. |
| [PMC Open Access subset](https://pmc.ncbi.nlm.nih.gov/tools/openftlist/) | Retrieve eligible full text through supported services. Parse JATS methods, registration statements, tables and captions. Separate references from study methods. | Check each article license and attribution requirements. Exclude restricted use cases and unlicensed text. Coverage varies by journal and date. |
| [IntoValue v1](https://zenodo.org/records/5141343) | Download the CSV and dictionary. Map trial IDs and publication identifiers, normalize registry-specific fields and retain provenance. A historical German university sample supplies independently searched positive links. | CC BY 4.0 with attribution. Pin the version. The earliest results publication was retained when several existed. Use for retrieval checks only. Missing links are unknown. |
| Reviewer-provided RIS, CSV and adjudications | Import screened records, assigned study IDs and explicit negative decisions. Map vendor fields, preserve aliases and reconcile review versions. | Require permission for processing and evaluation. Isolate workspaces. Record separate opt-in for training. Exclude participant-level data and private notes from public artifacts. |
| Synthetic records | Generate fictional near-matches, date changes, missing IDs, duplicate rows and contradictory eligibility fields. | Release only original fixtures. Keep separate from real evaluation. Synthetic cases establish behavior under controlled perturbations. |

**Processing sequence**

1. Validate file size, format and declared rights. Store a manifest with digest, parser version and retrieval time. Reject malformed records individually. Never fetch arbitrary submitted URLs.
2. Normalize DOI, PMID and NCT identifiers, titles, author names, dates, numeric units and intervention aliases. Keep raw values. Preserve date precision and distinguish subgroup counts from randomized totals. Missing fields remain unknown.
3. Deduplicate identical reports by verified identifiers. Conflicting metadata triggers review. Parse structured sections into coherent passages, retaining headings and table context. Split long sections at sentence boundaries and carry forward section labels.
4. Index normalized text and eligible embeddings. Store a revision pointer for every chunk. Reprocess only changed records and dependent proposals. A failed parse remains visible in the import report.
5. Produce versioned candidates, evidence and assignments. A reviewer can rerun a snapshot using pinned artifacts where retention permits. Record deleted material as unavailable.

## Models and reasoning

**Candidate generation.** Use explicit identifiers, registry references and citation neighbors first. Search sparse title, author, intervention and acronym fields with BM25. Add dense retrieval over population, intervention and methods passages. Compare a compact sentence encoder with a biomedical encoder on held-out recall and CPU cost. Fuse ranks with reciprocal rank fusion. Use topic and date as soft features because follow-up papers can appear years later. Apply workspace and license filters before retrieval.

For a 500-report import, score all 124,750 unordered pairs with cheap features. This makes blocking losses measurable. Reserve expensive comparisons for the top 20 candidates per report plus known links and unresolved contradictions. For larger collections, use candidate blocking and measure recall against exhaustive samples. PostgreSQL full-text search is useful for filtering. Use a separate BM25 implementation for actual BM25 scoring. Start with exact pgvector search and benchmark approximate indexing only when justified.

**Scoring.** Train a logistic baseline inspired by Aggregator. Compare gradient-boosted trees using author overlap, trial acronym, intervention and comparator agreement, sample-size ratios, eligibility, recruitment windows, citation context, registry evidence and missingness indicators. Include hard negatives from neighboring trials. Use grouped validation and calibrate probabilities on untouched data at realistic prevalence. Train a separate report-role classifier with an unknown option. Benchmark a cross-encoder only for borderline pairs.

**Evidence extraction.** Prefer deterministic field parsing. For ambiguous candidates, compare a small instruction model with a larger model and a rules-only extractor. Request structured values for population, arms, recruitment period, report role and supporting offsets. Validate schema, source revision, exact span and normalized values. An identifier in a bibliography is weak evidence. Unsupported claims become unknown. Never allow a model to approve a merge.

**Assignment.** Represent candidate links as a weighted graph. Optimize single-trial components with pairwise log odds, transitivity constraints and reviewer-confirmed must-link and cannot-link constraints. Penalize unsupported joins. Score missing cross-pairs before proposing a group. Use a bounded solver on small components and defer oversized or infeasible components. Separate multi-trial papers into explicit scoped memberships. Keep registry aliases distinct from study identity. Two registry IDs can describe the same trial. Reject incompatible assignments and expose the best competing group.

**Bounded tool use.** A persisted workflow can request registry lookup, publication lookup, eligible full text or comparison of two spans. A controller chooses the next read based on the missing evidence and expected ambiguity reduction. Cap at three lookups and one model call per ambiguous pair. Stop on sufficient evidence, exhausted budget or conflicting sources. Record tool arguments, status and provenance. Treat source text as untrusted data. No arbitrary web requests or write tools. Require human approval for all exports of accepted assignments.

## Production operation

- FastAPI serves import, job status, proposal inspection, decision, undo and export endpoints. Use OIDC authentication, workspace roles and PostgreSQL row-level policies. Test tenant isolation in API and worker paths.
- Store durable jobs in PostgreSQL with transactional enqueue, leases and idempotency keys derived from workspace, input revision, operation and model version. Workers claim jobs with row locks. Retry transient errors with backoff, expire leases and quarantine repeat failures. Use revision checks to reject stale decisions and serialize conflicting edits.
- Deploy separate Docker API and CPU worker services with managed PostgreSQL and encrypted object storage. Scale workers by queue age within upstream rate limits. Use Redis only if measured contention warrants shared rate limiting or caching. A dedicated vector service and graph database add operational cost at this scale.
- Cache by content digest, model, prompt, policy and workspace. Invalidate on revision or permission changes. Keep raw text and credentials out of logs. Record tracing spans for fetch, parse, retrieve, score, solve and export. Monitor queue age, failed imports, missing evidence, drift in abstention, review reversals, latency and cost.
- GitHub Actions runs lint, type checks, tests, migration checks, fixture evaluations and image builds. Use a protected staging deployment, a smoke test with licensed fixtures and a manually promoted release. Pin model artifacts and retain the prior image for rollback. Rehearse database restore and worker recovery. Publish aggregate metrics and model cards separately from protected inputs.

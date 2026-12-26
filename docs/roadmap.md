# Engineering roadmap

Plan for 16 weeks of solo engineering with reviewer time booked separately. The schedule assumes access to permitted review sets. The first two weeks can end the project. Later milestones depend on measured value.

| Stage | Objective and implementation | Deliverable, tests and definition of done |
|---|---|---|
| 1 · Weeks 1–3 | Validate the workflow, then build a functional MVP. Use Python, FastAPI, PostgreSQL and a minimal HTML form. Import RIS and CSV, match IDs, support accept, reject, split and export. | Timed manual pilot and a complete import-to-export path. Test malformed rows, duplicate imports, undo and conflicting IDs. Done when a reviewer can reproduce the pilot map and a team commits to evaluation. |
| 2 · Weeks 4–5 | Build the core pipeline with registry and PubMed adapters, normalized evidence fields, logistic regression and boosted trees. Use scikit-learn and a versioned feature manifest. | Reproducible training run, candidate queue and model card. Test missing values, weak label contamination and study-level leakage. Done when the model beats exact-ID recall on development data at matched precision. |
| 3 · Weeks 6–8 | Add BM25, pgvector, optional cross-encoding, structured extraction, evidence validation and bounded graph optimization. | Inspectable proposals and competing assignments. Test misleading citations, conflicting bridges, multi-trial papers, changed follow-up and solver timeout. Done when every proposed link has valid evidence or an explicit uncertainty state. |
| 4 · Weeks 9–10 | Run the comparison protocol. Optimize candidate counts, batch inference and cache policy on development data. Freeze the final evaluation. | Reproducible report with intervals, ablations and cost curves. Check split integrity, baseline parity and repeatability. Done when the investment gate passes or the project pauses for further evidence. |
| 5 · Weeks 11–12 | Add OIDC, roles, durable jobs, versioned decisions, tracing, migrations and Docker builds. | Staging services and recovery runbook. Test cross-tenant access, concurrent decisions, retry after worker termination and database restore. Done when replay creates one logical result and an unauthorized caller cannot inspect another review. |
| 6 · Weeks 13–14 | Build the reviewer interface with React and TypeScript. Add keyboard navigation, evidence highlights, conflict resolution, undo and export preview. | Accessible review queue. Test keyboard operation, source navigation, stale decisions and actual reviewer tasks. Done when reviewers can complete a batch without developer assistance. Repeat timing with the final interface. |
| 7 · Weeks 15–16 | Deploy through GitHub Actions to managed containers and PostgreSQL. Write operating procedures and a reproducible demo. | Versioned release, benchmark report, model card, architecture decisions and rollback guide. Run smoke, load, rollback and recovery tests. Done when a fresh deployment completes the demo and independently reproduces the published evaluation within declared tolerances. |

## Proposed repository layout

| Path | Responsibility |
|---|---|
| README.md and docs/ | Decision, workflow, architecture, provenance, experiments and operating guides |
| src/api/ | FastAPI contracts, access checks and review endpoints |
| src/ingest/ | Adapters, parsers, permissions, source revisions and identity normalization |
| src/retrieval/ | Sparse and dense indexes, candidate fusion, filtering and evidence selection |
| src/models/ | Feature extraction, training, calibration, inference and role assignment |
| src/evidence/ | Structured extraction, span validation and citation rendering |
| src/linkage/ | Graph constraints, scoped memberships, alternative assignments and abstention |
| src/workflows/ | Bounded tool calls, jobs, retries, incremental recomputation and exports |
| src/storage/ and migrations/ | Database transactions, tenant policies, object storage and schema evolution |
| web/ | Review queue, comparison panels, decision history and export preview |
| evaluation/ | Split manifests, baselines, metrics, ablations, paired trials and report generation |
| tests/ and fixtures/ | Unit, integration, recovery, security and licensed or fictional regression cases |
| deploy/ and .github/workflows/ | Containers, infrastructure configuration, CI, staged releases and rollback |

## Ten hardest engineering problems

1. **Incomplete truth.** Missing references do not establish unrelated trials. Use positive and unlabeled examples for training, then independently adjudicate complete review sets.
2. **Leakage.** Related papers and cross-registered records can cross splits. Resolve families first and quarantine ambiguous overlap. Mask identifier variants in stress tests.
3. **Candidate loss.** A classifier cannot recover excluded pairs. Compare blocking with exhaustive small batches and report recall before reranking.
4. **Lookalike trials.** Common interventions and investigators inflate similarity. Train on difficult negatives and inspect opposing eligibility and recruitment evidence.
5. **Changing populations.** Follow-up counts may shrink legitimately. Model counts by role and timepoint, document scope and flag incompatible enrollment claims for humans.
6. **Transitive errors.** An ambiguous paper can merge two otherwise separate studies. Score cross-pairs, enforce exclusions and use explicit multi-trial memberships.
7. **Misleading citations.** A valid identifier can refer to prior work. Require section-aware attribution and verify every span against the source revision.
8. **Confidence drift.** A threshold calibrated on one topic may fail elsewhere. Monitor per-topic reliability and reviewer reversals. Revert to manual review when evidence is sparse.
9. **Concurrency and revisions.** Reviewers may disagree while a source changes. Use optimistic revision checks, immutable decisions, invalidation of dependent proposals and reversible exports.
10. **Cost and latency.** Exhaustive neural scoring grows quadratically. Profile each stage, batch cheap scoring, bound model calls and expose unresolved cases when the budget is exhausted.

## Portfolio and interview material

The eventual README should open with a one-sentence user problem and a short recorded walkthrough. Follow with measured outcomes and confidence intervals, a diagram, a reproducible quickstart, fixture provenance, an evaluation command, limitations and release history. Link architecture decisions for each expensive component. Include contributor setup and a data-rights guide.

Show the SPRINT and ACCORD contrast, a fictional ambiguous bridge, a missing-ID case and a corrected source that reopens a prior decision. Record both an accepted match and a refusal to merge. Show the reviewer’s export and undo history.

Publish a precision–recall plot with operating points, coverage versus false merge risk, a calibration diagram, a paired reviewer-time plot with intervals and a latency/cost breakdown by stage. Label each plot with the test cohort, sample size, model revision and exclusions. Include the strongest baseline and a table of failures.

| Demonstrated capability | Evidence to bring to an interview |
|---|---|
| Retrieval and knowledge engineering | Candidate recall by source, section-level evidence and a counterexample where semantic similarity fails |
| Reliable LLM integration | Schema rejection trace, groundedness audit, model routing comparison and fallback behavior |
| Tool-using workflows | Bounded lookup trace showing why an extra search was requested and when execution stopped |
| ML and reasoning | Feature ablations, calibration curve, constrained assignment example and a multi-study exception |
| Scientific evaluation | Frozen split manifest, reviewer agreement, paired time analysis and confidence intervals |
| Backend scalability and operations | Load profile, job replay, concurrent review test, recovery drill and cost per completed task |

**Interview questions**

- How do you distinguish a false negative from a missing annotation?
- Why can two high-scoring edges produce an invalid group?
- When does a smaller follow-up sample support the same study identity?
- Which evidence survives masking all registration numbers?
- How do you quantify the benefit of the model call over a rules-only pipeline?
- How would a new specialty change your calibration policy?
- Which parts of the system must replay exactly after a source revision?
- How would you detect a time saving caused by reviewers accepting more erroneous proposals?
- At what corpus size does approximate indexing become worthwhile?
- What result would lead you to abandon the product?

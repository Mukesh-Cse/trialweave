# Evaluation protocol

**Status** · Proposed experiment. No TrialWeave measurements exist. Published results below provide context only.

## Hypothesis and investment gate

Can a reviewer produce a correct study map faster with a ranked, evidence-backed queue than with manual ID search and merging? Test this before building a scalable service. Recruit two independent evidence reviewers and a third adjudicator. Ask teams to walk through their last completed review and supply permitted examples. Record frequency, current minutes, corrections and how many cases really require inference. Seek a repeat pilot from at least one team. If grouping is rare, exact IDs solve almost every case or no team can label records, stop.

**First two weeks** · Assemble 50–100 real reports from at least two reviews, plus a separate challenge set. Manually prepare candidate cards from public evidence and compare against normal practice. Measure active time and missed links. This tests the workflow, not model accuracy. Use the paired time variance and observed error prevalence to size the larger experiment. Require a plausible time saving and a partner willing to adjudicate before investing further.

## Reference data

1. **Training pool** · Use registry-linked publications and verified methods-section identifiers as weak positives. Separate background references and mixed reports. Sample hard negatives among similar interventions, overlapping investigators and nearby years. Treat unknown pairs as unlabeled. Enrich only the training pool. Use manually checked examples for calibration.
2. **External retrieval check** · Use [IntoValue v1](https://zenodo.org/records/5141343) for trial-to-known-results-publication retrieval. Restrict to resolvable ClinicalTrials.gov records with publication IDs. Report exclusions and coverage relative to all eligible records. Remove overlapping trials from training. The dataset selects one results paper and cannot establish complete groups or negative labels.
3. **Primary test** · Target 12 or more independent review sets and roughly 1,200 reports across several topics. Collect consecutive screened imports and preserve natural prevalence, singleton studies and unresolved cases. Include at least one unseen specialty. Expand if confidence intervals remain wide. A small pilot may yield descriptive results only.
4. **Annotation** · Two reviewers independently group reports, assign roles, mark multi-trial scope and select supporting and opposing spans. Blind them to model predictions. Resolve conflicts with a third reviewer and document indeterminate cases. Report agreement before adjudication, prevalence and exclusions. Audit samples of apparent singletons for missed links.
5. **Leakage control** · Split by study family and review before training. Group aliases, corrections and cross-registered studies. Quarantine overlaps across sources. Hold out a later publication window and a distinct topic. Freeze the corpus, model, prompt, candidate budget and thresholds before running the final test. Use only evidence available at the cutoff. If publication-time snapshots are unavailable, label the test retrospective.
6. **Stress set** · Mask IDs across all fields and citations, perturb names, remove abstracts, change units, add misleading registry mentions, introduce inconsistent counts and mix closely related studies. Include duplicate records, secondary analyses, multi-trial papers and retractions. Report this separately from naturally missing evidence.

## Comparators

| System | Configuration |
|---|---|
| Manual | Existing reference manager, ID lookup and manual grouping with the same source access. |
| Rules | Exact verified identifiers, normalized title and author/year matches. |
| Sparse | BM25 with acronym and title queries. |
| Standard LLM | Same candidate pairs, titles and abstracts. Ask for same, different or unknown plus evidence. No external tools. |
| Naive RAG | Fixed 512-token chunks, dense top five, one prompt and the same model as the standard LLM. No structured comparison or graph constraints. |
| Classical ML | Pairwise logistic regression on metadata with a fixed threshold and connected components. |
| TrialWeave | Hybrid retrieval, calibrated ranking, verified evidence, constrained grouping and abstention. |

Measure retrieval independently. For the decision-only experiment feed every model the same candidate pool. For the end-to-end experiment use each system's own retrieval with capped review effort. Lock model versions and repeat stochastic runs three times. Report cost and variability. Compare both equal-budget and best-achievable configurations.

Published context includes an F1 of 0.859 for Aggregator on its own article-pair experiment and recall@1 of 80.8% versus 34.9% for a separate registration-to-article classifier and baseline. Neither is a TrialWeave score. Reproduce the method on the same held-out inputs before claiming superiority. [Aggregator](https://pubmed.ncbi.nlm.nih.gov/33215068/) [Registration linkage](https://pubmed.ncbi.nlm.nih.gov/34970844/)

## Proposed acceptance criteria

| Measure | Definition | Proposed target |
|---|---|---|
| Candidate retrieval | Macro precision@10 and recall@10 over adjudicated report neighbors. Report singleton false hits separately. | Recall ≥95%. Improve precision over dense retrieval at matched recall. |
| Context relevance | Graded nDCG@5 using reviewer relevance labels for passages. Include counterevidence. | ≥0.80 |
| Decision correctness | Same-study pair precision, recall and F1, plus exact group recovery and role macro F1. Report multi-trial membership separately. | Pair F1 ≥0.90 and ≥5 points above naive RAG. Role F1 ≥0.80. |
| False merge risk | Incorrect high-confidence links divided by all high-confidence links. Count impacted studies and reports after transitive closure. | Precision ≥99% at ≥50% coverage of eligible link decisions. |
| Calibration | Reliability plot, Brier score and expected calibration error with predeclared bins. | ECE ≤0.05. Improve Brier score over uncalibrated model. |
| Groundedness | Supported atomic claims divided by all claims, judged by blinded reviewers. | ≥98% |
| Citation accuracy | Correct document revision, field, offsets and support for the precise claim. Track missing citations separately. | 100% resolvable pointers and ≥98% correct attribution. |
| End-to-end task | Complete reviewed exports with correct memberships, roles and provenance. Count unresolved required assignments as failures. | ≥90% correct study groups and no increase in adjudicated false merges versus manual. |
| Reviewer effort | Active minutes per 100 reports including corrections, lookups, deferred cases and export. | ≥30% reduction against manual practice. |
| Robustness | Natural missing-ID slice and separately masked-ID stress cases. | ≥85% recall@10 without IDs. No silent merges on explicit conflicts. |
| Latency | Report cold and warm p50/p95 per 100-report import and interactive request, with source wait time. | Cached corpus import p95 ≤60 seconds and queue reads p95 ≤500 ms on declared hardware. |
| Tokens and cost | Count input, output, cached and retry tokens. Include embedding, CPU, storage and model costs at dated rates. | ≤30,000 total model tokens and ≤US$1 variable cost per 100-report import. |

A 99% precision point estimate is insufficient for a reliability claim. Even 299 independent successes with zero errors only just support a one-sided 95% lower bound of 99%. Correlated pairs require more evidence. Report uncertainty at review level. Keep human approval mandatory.

## Analysis and release rules

- Randomize reviewer order and assign distinct matched batches to each condition to avoid memory effects. Balance difficulty and experience. Use a common independent reference set. Log pauses and include rework. Compute paired differences and review-level bootstrap intervals with reviewer sensitivity analysis. Declare the primary endpoint before the test.
- Count abstentions as missed decisions in unconditional recall. Plot risk against coverage. Report error rates by missingness, role, specialty and cluster size. Include singleton accuracy and exact partition recovery so large groups cannot dominate the results.
- Run ablations removing identifiers, dense retrieval, sparse retrieval, citation context, full text, hard negatives, the extractor, calibration and graph constraints one at a time. Compare with and without abstention at equal coverage. Measure added recall, error cost and latency per component.
- Audit missed candidates, wrong ranking, unsupported evidence, false transitive joins, source errors and reviewer overrides. Assign the earliest failing stage. Convert failures into development fixtures and reserve fresh test sets for future releases.
- Use custom Python evaluation with pinned manifests and human span judgments. Generic answer-similarity metrics cannot determine study identity. Validate citation offsets mechanically and meaning independently. Report per-task cost as model charges plus amortized compute, storage and retries. Report reviewer labor separately.
- Advance only when the time-saving interval excludes zero, observed false merges do not increase and the evidence checks pass. If intervals are inconclusive, expand the trial before making performance claims. Publish denominators, confidence intervals, missing cases and failure examples with permission.

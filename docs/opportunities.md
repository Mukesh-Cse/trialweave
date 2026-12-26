# Opportunity assessment

## Decision method

I screened 16 workflows across 10 sectors using public research, software documentation, government audits, issue trackers and practitioner discussions. Evidence of friction earns a place here. Product demand requires separate validation. A forum post illustrates a failure mode, a survey estimates reported burden, and a benchmark establishes feasibility on its own sample. None establishes willingness to pay. The analysis is a targeted scan, with stronger coverage of English-language sources and US institutions.

Each score is a judgment from 1 to 10. A 5 indicates a plausible case with substantial uncertainty. A 9 indicates strong support or unusually good fit. Higher complexity rewards a challenging but tractable engineering problem. Feasibility separately penalizes dependencies outside a solo developer’s control. All dimensions carry equal weight. Ties favor data, feasibility, AI depth, demand and finally alphabetical order. Small score differences are weak signals.

- **Impact** weighs harm or lost effort. **Demand** weighs evidence of recurring need and identifiable buyers.
- **Complexity** measures engineering difficulty. **AI** measures the opportunity to train, calibrate and evaluate models.
- **Business** reflects a plausible budget owner and repeat use. **Data** reflects access, labels and rights.
- **Solo** reflects ability to ship and test independently. **Distinct** measures differentiation against current tools. **Measure** reflects feasible outcome measurement.

| Rank | Opportunity | Impact | Demand | Complexity | AI | Business | Data | Solo | Distinct | Measure | /90 |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Trial report grouping | 9 | 9 | 9 | 9 | 9 | 8 | 7 | 9 | 9 | 78 |
| 2 | Trial outcome change review | 9 | 8 | 8 | 9 | 8 | 7 | 7 | 8 | 8 | 72 |
| 3 | Duplicate invoice review | 9 | 8 | 9 | 9 | 9 | 4 | 7 | 9 | 8 | 72 |
| 4 | Interconnection queue forecasts | 9 | 9 | 8 | 8 | 8 | 8 | 6 | 8 | 7 | 71 |
| 5 | Food lot reconciliation | 9 | 9 | 9 | 9 | 9 | 3 | 6 | 9 | 8 | 71 |
| 6 | Review screening prioritization | 8 | 8 | 8 | 8 | 7 | 9 | 9 | 5 | 8 | 70 |
| 7 | Procurement record repair | 8 | 7 | 8 | 8 | 8 | 8 | 7 | 8 | 8 | 70 |
| 8 | Incident chronology | 8 | 8 | 8 | 8 | 8 | 7 | 7 | 8 | 8 | 70 |
| 9 | Prior authorization evidence checks | 9 | 9 | 9 | 9 | 9 | 3 | 5 | 7 | 8 | 68 |
| 10 | Column impact analysis | 7 | 7 | 8 | 8 | 8 | 7 | 8 | 7 | 7 | 67 |
| 11 | Cross-state benefit reconciliation | 9 | 9 | 9 | 9 | 8 | 3 | 4 | 8 | 8 | 67 |
| 12 | Freight dispute evidence | 8 | 8 | 8 | 8 | 9 | 4 | 6 | 8 | 7 | 66 |
| 13 | Dependency alert prioritization | 8 | 8 | 8 | 8 | 7 | 8 | 6 | 5 | 7 | 65 |
| 14 | Maintenance failure coding | 7 | 7 | 8 | 8 | 8 | 4 | 7 | 7 | 7 | 63 |
| 15 | Stale runbook detection | 7 | 7 | 8 | 8 | 8 | 4 | 7 | 7 | 7 | 63 |
| 16 | Bibliographic duplicate groups | 6 | 7 | 7 | 6 | 7 | 9 | 9 | 5 | 6 | 62 |

## Investment decision

1. **Trial report grouping** offers public records, a directly documented workflow, published comparators and a consequential error with a clear unit of measurement. The difficult part is deciding when a proposed group survives contradictory data. A small blinded pilot can test the premise before months of engineering.
2. **Trial outcome change review** is attractive for temporal reasoning and structured alignment. It loses on access to historical versions and the expertise needed to distinguish legitimate changes from mismatches. The existing model repository requires contacting investigators for data. [Research repository](https://github.com/Machine-Learning-for-Medical-Language/outcome-switching)
3. **Duplicate invoice review** has the clearest financial metric and a practical model design. A synthetic ledger can establish that the software runs, but it cannot validate the false-alarm rate on actual transactions. Reconsider with a finance team willing to supply adjudicated records.

The winner leads by six points. Even doubling business potential alone leaves it first. If reviewer access fails, reduce its data and feasibility scores by three points each and the lead disappears. If a partner supplies labeled invoices, revisit that ranking. Prioritize a small pilot over building a platform.

Excluded ideas include general chat, paper summaries, generic document search and single-call API demonstrations. They lack a specific decision, credible reference labels or an attributable operational outcome. Each candidate below has an observable task and a failure cost.

## Evidence and proposed interventions

### 1. Trial report grouping · Clinical research

Review teams must associate different reports of the same experiment. Citation tracking found 1,030 related publications across a sample of 133 trials. Covidence supports merges and reversals. Aggregator already predicts same-trial pairs. A follow-up may describe a smaller subset, while two different trials may share treatments. Rank competing study assignments, cite both supporting and conflicting details and let reviewers undo a decision. Evidence consultancies could reduce review minutes per correctly grouped report. [Cochrane Handbook §4.6](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04) [Covidence merge workflow](https://support.covidence.org/help/merging-and-unmerging-studies) [Aggregator study](https://pubmed.ncbi.nlm.nih.gov/33215068/) [133-trial analysis](https://pubmed.ncbi.nlm.nih.gov/32360508/)

### 2. Trial outcome change review · Life sciences

Journal editors and research integrity teams compare planned and reported outcomes. Research documents changes in definitions and priorities. Existing automation detects changes within registry records. Legitimate amendments, different units and missing time windows complicate comparisons. Align outcome variables, measures, timepoints and versions with source spans. Measure recall of expert-confirmed changes at fixed review effort. A change alone cannot establish intent. Version access and adjudication limit feasibility. [Registry change study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13778191/) [Outcome switching repository](https://github.com/Machine-Learning-for-Medical-Language/outcome-switching) [CONSORT 2025](https://www.bmj.com/content/389/bmj-2024-081124)

### 3. Duplicate invoice review · Finance

Accounts payable teams face altered invoice numbers and cross-system duplicates. A QuickBooks discussion describes the difficulty. ERPNext documents a fiscal-year uniqueness boundary and GAO found cross-system detection gaps in a specific VA program. Exact checks miss variants. Recurring bills, credits and installments resemble duplicates. Train a pair classifier on vendor aliases, line items and payment history, then surface counterexamples. Controllers could measure confirmed duplicate value per review hour. Private ledgers constrain external validation. [QuickBooks discussion](https://www.reddit.com/r/QuickBooks/comments/1nog8xi/small_business_ap_how_do_you_catch_duplicate/) [ERPNext issue](https://github.com/frappe/erpnext/issues/36345) [VA audit](https://files.gao.gov/reports/GAO-26-107596/index.html)

### 4. Interconnection queue forecasts · Energy

Grid planners and project developers face growing connection backlogs. DOE describes a mismatch between queue design and request volume. Queue reports show historical progress but withdrawals and changing rules complicate project-level forecasts. Fit competing-risk survival models for completion and withdrawal with uncertainty bands. Measure calibration and schedule error on later cohorts. Local utility milestones and comparable historical records are needed before operational use. [DOE roadmap](https://www.energy.gov/sites/default/files/2025-01/i2X%20DER%20Interconnection%20Roadmap.pdf#page=47)

### 5. Food lot reconciliation · Supply chain

Food safety teams need to trace lots across suppliers. GAO recorded industry concerns about incompatible systems, units and lot sizes. Scanners and standardized records help when partners supply consistent fields. Splits, repacking and missing records break simple joins. Learn shipment matches from dates and quantities, then enforce mass balance and flag missing handoffs. Measure time to reconstruct a mock recall and fraction of affected lots missed. Real partner records are the gating dependency. [GAO food traceability](https://www.gao.gov/assets/870/866083.pdf#page=38)

### 6. Review screening prioritization · Research

Evidence reviewers screen large numbers of records. SYNERGY contains 2,834 inclusions among 169,288 works across 26 reviews. Active learning already prioritizes likely inclusions. Rare eligible subgroups and topic shifts complicate stopping. Model residual risk and prioritize uncertain subgroups. Measure records screened at 99% recall on held-out reviews. Strong open benchmarks make this feasible, but established tools narrow the product opportunity. [Screening guide](https://pmc.ncbi.nlm.nih.gov/articles/PMC6621996/) [SYNERGY](https://github.com/asreview/synergy-dataset)

### 7. Procurement record repair · Compliance

Procurement analysts need to connect tender, award and contract records. The German procurement dataset documents widespread missing tender IDs. UK guidance illustrates how stable IDs enable tracking. A shared supplier can win several similar lots. Rank candidate links by agency, lot text, dates and value, then enforce cardinality limits. Measure verified links per analyst hour and false joins. Public records help, but missing IDs make ground truth costly. [OCP data quality](https://data.open-contracting.org/en/publication/136) [UK procurement guide](https://assets.publishing.service.gov.uk/media/66b24baf0808eaf43b50de08/CCS0524204542-001_Transforming_public_procurement_Combined__3_.pdf#page=133)

### 8. Incident chronology · IT operations

Reliability teams reconstruct incidents from chat and telemetry. Engineers discuss manual timeline capture on HN and PagerDuty describes reviewing Slack for decisions. Timeline tools depend on selected events. Concurrent incidents, missing logs and clock skew leave gaps. Align event streams and rank candidate links with timestamps and provenance. Measure time to a verified chronology and missed critical events. Synthetic incidents can test ordering but real chat access is needed for validation. [HN discussion](https://news.ycombinator.com/item?id=32825070) [PagerDuty guidance](https://github.com/PagerDuty/postmortem-docs/blob/master/docs/how_to_write/writing.md)

### 9. Prior authorization evidence checks · Healthcare

Clinic staff assemble documentation for insurer review. The AMA survey reports that 40% of responding physicians have staff dedicated exclusively to prior authorization. Staff check forms and payer policies manually. Policy versions and clinical evidence are scattered across systems. Match explicit requirements to dated chart fields and flag absent evidence for staff. Measure preparation time and missing-document rate. Patient-record permissions and payer variation make independent validation difficult. [AMA survey](https://www.ama-assn.org/system/files/prior-authorization-survey.pdf?mod=article_inline#page=2)

### 10. Column impact analysis · Software engineering

Data engineers need to know which reports a schema change affects. A SQLGlot issue describes identifier normalization breaking lineage lookup. dbt and SQL parsers already expose lineage. Dialect differences and generated SQL can obscure dependencies. Combine static analysis with learned candidate matching and validate on compiled queries. Measure missed downstream dependencies on seeded schema changes. The issue shows a specific failure, with limited evidence for a standalone buyer. [SQLGlot issue](https://github.com/tobymao/sqlglot/issues/7733) [dbt lineage](https://github.com/dbt-labs/docs.getdbt.com/blob/current/website/docs/docs/explore/column-level-lineage.md)

### 11. Cross-state benefit reconciliation · Insurance

Public insurance administrators face overlapping enrollment. GAO matched records across states and identified weaknesses in prevention processes. Existing data matching depends on access and timely updates. Moves and reporting delays can mimic duplicates. Use probabilistic record linkage with time intervals and a human review queue. Measure confirmed overlaps per audit hour and mistaken flags. Restricted data and the consequences of errors make this unsuitable for independent deployment. [GAO enrollment audit](https://www.gao.gov/products/gao-25-106976)

### 12. Freight dispute evidence · Logistics

Carrier collections teams assemble bills of lading, rate confirmations, proof of delivery and invoices. FreightWaves describes these dependencies. Document checklists help but inconsistent shipment references and revisions complicate reconciliation. Extract shipment identifiers and align charges with signed rate versions. Measure preparation time and missed evidence per case. Private contracts limit training. The report supports a documentation need, with weaker evidence for a specific AI product. [FreightWaves](https://www.freightwaves.com/news/as-brokers-go-bankrupt-transportation-collections-has-become-about-more-than-just-getting-paid)

### 13. Dependency alert prioritization · Cybersecurity

Defensive engineering teams must triage dependency alerts. GitHub already offers reachability verdicts, including unavailable results for unsupported or failed scans. An internal tool could rank remediation queues using existing verdicts, ownership and service criticality. Measure time to assign actionable tickets and overlooked high-priority items. Missing inventory and limited incident labels make calibration difficult. Existing platform capabilities reduce differentiation. [GitHub reachability](https://docs.github.com/en/code-security/concepts/supply-chain-security/about-reachability-analysis-for-dependabot-alerts)

### 14. Maintenance failure coding · Manufacturing

Maintenance planners describe spreadsheet tracking and the need for a consistent asset hierarchy. CMMS software stores work orders but shorthand and inconsistent asset identifiers complicate comparisons. Learn a hierarchical classifier for failure modes and asset aliases, requiring technician confirmation. Measure macro F1 and correction time. Site-specific terminology and limited labeled histories weaken transfer. The practitioner discussion establishes a workflow, with limited evidence about frequency. [Manufacturing discussion](https://www.reddit.com/r/manufacturing/comments/snjjdq)

### 15. Stale runbook detection · Enterprise knowledge

Support and operations teams report outdated wikis and undocumented rewrites. Guru offers verification workflows and teams assign owners. Manual checks go stale when changes occur elsewhere. Align runbook claims with release notes, configuration and observed behavior, then route contradictions to owners. Measure confirmed stale steps per hour and false alerts. Ground truth depends on internal systems and the discussion is anecdotal. [HN documentation discussion](https://news.ycombinator.com/item?id=15637194)

### 16. Bibliographic duplicate groups · Education and research

Graduate researchers importing search results describe repeated copies surviving pairwise deduplication. Rayyan supports duplicate review. Inconsistent metadata and preprints make transitive matches risky. Group candidate copies with normalized identifiers and constrained clustering, then measure duplicate recall and mistaken deletions. The potential time savings are limited and existing reference tools offer close substitutes. A single user report provides weak evidence of market size. [Rayyan discussion](https://www.reddit.com/r/PhD/comments/1lnr4jb) [Campbell review guide](https://pmc.ncbi.nlm.nih.gov/articles/PMC11386270/)

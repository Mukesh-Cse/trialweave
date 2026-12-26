# TrialWeave

**Help systematic review teams group publications by the trial that produced them, with evidence for every proposed link.**

**Pilot stage · MVP on hold.** The GitHub-hosted screen used 65 public PubMed records. Title matching recovered 28.27% of same-trial pairs with identifiers masked. The TF-IDF model recovered 20.68%. Both produced 13 false pairs. These are exploratory registry-label results. Reviewer time and adjudicated accuracy remain unmeasured. [Pilot results and reviewer protocol](pilot/README.md) [GitHub Actions run](https://github.com/Mukesh-Cse/trialweave/actions/runs/51984772289)

## Why this problem

Reviewers search for papers but synthesize evidence by study. A protocol, a primary paper and a later follow-up can describe the same experiment. Two similar papers may also describe different trials. A mistaken split risks counting participants twice. A mistaken merge can hide an independent study. Cochrane describes manual linking and Covidence documents the reviewer’s merge workflow. [Cochrane Handbook §4.6](https://www.cochrane.org/authors/handbooks-and-manuals/handbook/current/chapter-04) [Covidence](https://support.covidence.org/help/merging-and-unmerging-studies)

A study of 133 randomized trials found 1,030 related publications through citation tracking. That illustrates the scale of the relationship problem in one sample. It does not establish how many reports a typical reviewer must process or how much time a tool would save. [Study](https://pubmed.ncbi.nlm.nih.gov/32360508/)

Existing tools are strong. Aggregator learned article-pair similarity and clustered reports. Trials to Publications combines ML, registry references and full-text identifiers. The proposed differentiator is a review-specific queue that shows conflicting evidence, tests group consistency, supports multi-trial papers and records reversible decisions. This is a product hypothesis to test with users. [Aggregator](https://pubmed.ncbi.nlm.nih.gov/33215068/) [Trials to Publications](https://pubmed.ncbi.nlm.nih.gov/42035165/)

## A concrete decision

| Report | Evidence | Expected reviewer action |
|---|---|---|
| [SPRINT primary report](https://pubmed.ncbi.nlm.nih.gov/26551272/) | 9,361 randomized participants without diabetes. | Create a SPRINT study. |
| [SPRINT cognitive follow-up](https://pubmed.ncbi.nlm.nih.gov/39819096/) | Secondary analysis with extended follow-up. | Attach to SPRINT and retain its distinct role. |
| [ACCORD blood pressure](https://pubmed.ncbi.nlm.nih.gov/20228401/) | Same systolic targets, 4,733 participants with type 2 diabetes. | Keep separate. |

The expected outcome is two studies with three reports. The system should surface both the shared treatment targets and the conflicting population evidence. The reviewer decides.

## Investment case

The first users are evidence synthesis teams, research librarians and review consultancies. The likely buyer is a team lead accountable for review quality and turnaround. Start with a per-review pilot. Estimate labor value from measured hours saved times the team's loaded hourly cost, less verification and operating costs. Test repeat use before considering a subscription. Public evidence supports the workflow. Customer demand and pricing remain unvalidated.

The primary target is **30% less active reviewer time per 100 reports without an increase in mistaken merges**. Require cited evidence and explicit review of uncertainties. Compare with manual practice, exact identifiers, classical ML, a standard LLM and naive RAG. If a simple baseline delivers the same benefit, use it.

## Research and engineering plan

- [Opportunity assessment](docs/opportunities.md) · 16 ranked problems, evidence, scores and investment decision.
- [Product and system design](docs/design.md) · User journey, architecture, data rights, ingestion, retrieval, model selection and deployment.
- [Evaluation protocol](docs/evaluation.md) · Pilot, reference labels, baselines, targets, ablations and release gates.
- [Engineering roadmap](docs/roadmap.md) · Seven milestones, module responsibilities, risks, demonstrations and interview questions.

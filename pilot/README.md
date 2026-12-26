# Validation pilot · 65 public PubMed records

**Decision · Hold the MVP.** The automated screen exposed missed links and mistaken merges. The human workflow still needs a timed comparison before product development. The intended technology customer is a vendor building evidence-review software. These data cover clinical trial literature and cannot establish demand in other industries.

## Measured results

The [GitHub Actions run](https://github.com/Mukesh-Cse/trialweave/actions/runs/51984772289) passed four tests and generated the prediction file and reviewer worksheets. Both methods used the same [fixed publication list](manifest.json). Counts below were independently recomputed from the per-record decisions.

| Method with NCT numbers masked | Assigned reports | Correct pairs | False pairs | Missed pairs | Pair precision | Pair recall |
|---|---:|---:|---:|---:|---:|---:|
| Title acronym | 35/65 | 190 | 13 | 482 | 93.60% | 28.27% |
| TF-IDF similarity to reference reports | 29/65 | 139 | 13 | 533 | 91.45% | 20.68% |

The lexical model lost 51 correct links and did not reduce false links. One ALLHAT report was assigned to SPRINT and one SPRINT report to ACCORD. Those two mistakes created 13 false pairs. The model deferred the separate [multi-trial challenge](https://pubmed.ncbi.nlm.nih.gov/37646208/) because both names were visible in the title. This single case tests a rule, not general multi-trial handling.

The [initial run](https://github.com/Mukesh-Cse/trialweave/actions/runs/51984279522) reported 184 correct title pairs. Use the pinned comparison above for the decision. The initial result was obtained from live retrieval. The difference in counts remains unexplained. A subsequent run caught an overlapping anchor before scoring. The affected PMID was replaced and the disjoint-set check remains in the pipeline.

## Scope and reproducibility

The initial sample queried PubMed by registry secondary identifier, limited to journal articles excluding reviews, with up to 24 returned per trial in publication-date order. It retained records with one distinct matching NCT identifier. The eligible sample contained 22 SPRINT, 21 ACCORD and 22 ALLHAT records. The fourth query returned no eligible records. The pinned run re-fetches records via [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25497/) and checks each registry ID against the manifest. No publication text is committed.

These are proxy labels. A registry mention can describe prior work or a related analysis. The 65 records are a targeted sample from three trial families, not consecutive references from two systematic reviews. Exact ID matching recovers the labels by construction. The masked experiment examines what happens if that field is unavailable. It cannot estimate how frequently real reviews need inference.

The title baseline uses one unambiguous trial acronym. The lexical model uses term frequencies, inverse document frequencies and author tokens from eight disjoint reference papers. It selects the strongest cosine match when the score and margin clear fixed exploratory thresholds. Both methods count abstentions as missed positive pairs. The 672 positive pairs share records and are not independent observations. Avoid interpreting them as 672 separate trials.

## Reviewer pilot

Run the [workflow](../.github/workflows/pilot.yml) on GitHub Actions. Its artifact contains four CSV sheets and the scoring JSON. Give each reviewer only their assigned worksheets. Keep the manifest, predictions and reference assignments with the pilot coordinator. The sheets contain PubMed links, not copied abstracts.

1. Recruit two reviewers who work on evidence synthesis and a third adjudicator. Ask a software vendor or review team to identify the current workflow and describe its last real review.
2. Reviewer one uses A-manual then B-assisted. Reviewer two uses A-assisted then B-manual. The batches contain 33 and 32 distinct papers. Both conditions use the same source access. The assisted condition includes provisional title suggestions. Reviewers must check each suggestion.
3. Record active seconds per batch, including research, corrections and export. Exclude breaks. Record assignments, supporting source links and uncertainty. Use SPRINT, ACCORD, ALLHAT, multiple, unrelated or unresolved. Keep names and private notes out of the repository.
4. Adjudicate disagreements against source evidence. Record false merges, false splits and unresolved reports. Compare minutes per 100 reports by condition and batch. Record whether the team will repeat the pilot on its own screened bibliography.
5. The small exercise tests usability. Before advancing, repeat on at least two real review sets and check the [evaluation protocol](../docs/evaluation.md). Require a credible reduction in time without increased false merges, an evaluation partner and evidence that missing identifiers are frequent enough to matter. The proposed target is 30% less active time.

No reviewer timing, adjudicated accuracy or buyer commitment has been collected. A technical screen alone cannot establish the business case.

# Paired retrieval evaluation

The [first paired run](https://github.com/Mukesh-Cse/trialweave/actions/runs/52002913370) evaluated the same candidates with the previous hybrid scorer and the new scorer. Both use a single shared embedding matrix per cohort. Neither uses the feedback model or reference labels for masked retrieval.

## What changed

The earlier score combines character n-grams, MiniLM and author overlap. The new ranker adds TF-IDF over two- to four-word phrases, distinct uppercase terms weighted by their rarity in the import, and a bounded coauthor boost. It computes cosine similarity between squared affinity profiles of the six strongest neighbors, including ties. A shared neighborhood can connect different outcomes of a trial. The additional score is capped at one. Multiple identifiers remain visible as warnings and conflicting identifiers receive a larger penalty in the application. This penalty has no effect on masked results.

## Reproduction

Run `docker compose exec -T api python benchmark.py` after startup. The [pilot manifest](../pilot/manifest.json) and [external manifest](../pilot/external.json) fix the two disjoint PMID sets. The external sample used the 24 most recent journal articles per registry number returned by PubMed ESearch, excluding reviews, before filtering for a title and one matching NCT number. The [discovery code](https://github.com/Mukesh-Cse/trialweave/blob/1add01571932ecfc3fcaa9b475e4ae8709f3c8cc/benchmark.py) records the queries. The application fetches live metadata, which can change. The benchmark checks the labels on retrieval.

Every report serves as a query against the rest of its cohort. A hit means the neighbor shares the query's registry label. Precision divides hits by ten. Recall divides hits by all other reports in the same family. Both metrics are averaged over reports. The score counts directed query-neighbor results, so a pair can contribute twice. The original pilot has 20 or 21 relevant reports per query and a maximum mean recall@10 of 48.39%.

| Registry | Queries | Previous hits | Enhanced hits | Difference |
|---|---:|---:|---:|---:|
| NCT01032629 | 7 | 40 | 42 | +2 |
| NCT01035255 | 11 | 72 | 100 | +28 |
| NCT01131676 | 20 | 182 | 198 | +16 |
| NCT01179048 | 18 | 162 | 169 | +7 |
| NCT01730534 | 21 | 208 | 206 | −2 |
| NCT03036124 | 15 | 100 | 150 | +50 |
| NCT03057977 | 12 | 115 | 120 | +5 |
| NCT03619213 | 14 | 99 | 139 | +40 |
| **Total** | **118** | **978** | **1,124** | **+146** |

## Uncertainty and limitations

A two-sided sign-flip diagnostic enumerates all 256 possible sign patterns for the eight family-level hit differences. Six yield an absolute sum at least as large as observed (p = 0.0234). The pilot has only three families (p = 0.25). The calculation assumes independently flippable family effects. All queries in a cohort share candidates and the sample is purposive, so these figures are exploratory. Two families account for 90 of the 146 additional hits.

Masking removes NCT numbers but retains names and acronyms available to reviewers. Acronyms can also refer to diseases or measurements, and registry mentions can refer to related research. This experiment evaluates candidate ranking in two closed collections. It cannot establish how often reviewers merge correctly, how much time they save, or how the model handles a collection dominated by singleton trials.

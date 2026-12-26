# TrialWeave

**Find the papers that belong to the same clinical trial.** TrialWeave helps systematic reviewers spot overlapping evidence before they count the same participants twice.

[![Integration tests](https://github.com/Mukesh-Cse/trialweave/actions/workflows/integration.yml/badge.svg?branch=main)](https://github.com/Mukesh-Cse/trialweave/actions/workflows/integration.yml)
[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Mukesh-Cse/trialweave)

[Run the demo](#run-the-demo) · [Benchmark](#retrieval-benchmark) · [Architecture](#architecture) · [Verified build](https://github.com/Mukesh-Cse/trialweave/actions/runs/52002913370)

## Four papers, two trials

Two studies can use the same blood-pressure targets. One trial can generate papers on completely different outcomes. A single paper can even analyze both trials. The built-in demo covers all three cases.

| Publication | What a reviewer should notice | Study assignment |
|---|---|---|
| [SPRINT primary report](https://pubmed.ncbi.nlm.nih.gov/26551272/) | 9,361 participants without diabetes | SPRINT |
| [Cognitive follow-up](https://pubmed.ncbi.nlm.nih.gov/39819096/) | A different outcome measured later in the SPRINT cohort | SPRINT |
| [ACCORD blood-pressure trial](https://pubmed.ncbi.nlm.nih.gov/20228401/) | Similar treatment targets, 4,733 participants with type 2 diabetes | ACCORD |
| [Combined secondary analysis](https://pubmed.ncbi.nlm.nih.gov/37646208/) | The authors used data from both trials | SPRINT and ACCORD |

In the live PubMed integration test, the SPRINT follow-up ranks first for the primary report. The API flags the ACCORD comparison for review. A reviewer can inspect source passages, record a decision and undo it without losing the audit trail. [Browser and API tests](tests/e2e.py)

## Retrieval benchmark

**95.25% precision@10 on 118 additional PubMed reports** across eight trial families. The upgraded ranker returned 1,124 matching suggestions out of 1,180, up from 978 with the original hybrid method. Each query excludes itself. Both methods use the same papers with registration numbers masked.

| Cohort | Ranker | Precision@10 | Recall@10 |
|---|---|---:|---:|
| 65 reports · 3 families | TF-IDF, MiniLM and author overlap | 75.85% | 36.62% |
| 65 reports · 3 families | **Enhanced** | **93.85%** | **45.41%** |
| 118 reports · 8 other families | TF-IDF, MiniLM and author overlap | 82.88% | 58.13% |
| 118 reports · 8 other families | **Enhanced** | **95.25%** | **67.78%** |

The ranker uses repeated phrases, distinctive acronyms, coauthor overlap and shared neighbors to identify papers from the same study even when they describe different outcomes. Seven of eight additional families improved. One family lost two correct suggestions. Registry labels are proxies for trial identity. Reviewer time savings remain unmeasured.

[Benchmark details and limitations](docs/retrieval.md) · [Evaluation code](benchmark.py) · [Measured run](https://github.com/Mukesh-Cse/trialweave/actions/runs/52002913370)

### Why the system keeps a reviewer in control

An early experiment assigned papers directly to trial families. A TF-IDF classifier recovered 20.68% of same-trial pairs, below the 28.27% title-acronym baseline. Both methods produced 13 false links. That result changed the design. TrialWeave ranks candidates and shows conflicting evidence before a reviewer groups papers. The pilot scored pair assignments, while the table above scores retrieval. [Pilot results](pilot/README.md)

## Architecture

```mermaid
flowchart TD
    A[PubMed · CSV · RIS] --> B[FastAPI intake]
    B --> C[(PostgreSQL job queue)]
    C --> D[Normalize identifiers and authors]
    D --> E[Character TF-IDF]
    D --> F[MiniLM embeddings in pgvector]
    E --> G[Hybrid ranking and conflict checks]
    F --> G
    G --> O[Phrase and neighborhood evidence]
    O --> H[Top 10 candidates]
    H --> I[Reviewer workspace]
    I -->|Compare evidence| J[Qwen selects passage indexes]
    J --> K[Verify source offsets]
    K --> I
    I -->|Assign or defer| L[(Decisions and audit history)]
    L --> M[Versioned CSV export]
    L -->|Feedback| N[Logistic regression reranker]
    N --> H
```

| Engineering decision | Implementation |
|---|---|
| Combine lexical and semantic evidence | A 60/40 blend of character TF-IDF and MiniLM similarity forms the text score. Repeated phrases, acronyms, coauthors, neighborhood overlap and identifier conflicts adjust the ranking. [Ranking code](engine.py) |
| Constrain the language model | Qwen 2.5 0.5B selects passage indexes from a bounded list. The service checks offsets and returns the original text. A failed model call falls back to labeled titles. [Inference and validation](intelligence.py) |
| Learn from the current review | Logistic regression reranks candidates once the review has at least three positive and three negative single-study pairs. Undo recomputes the model. [Feedback test](tests/feedback.py) |
| Protect concurrent edits | PostgreSQL row locks and revision checks prevent stale writes. Decisions and audit events commit together. [API and worker](app.py) |
| Make failures observable | Prometheus metrics track latency, tokens and fallback counts. CI restarts the API and restores a database backup into a separate database. [Recovery test](tests/recovery.py) · [Restore test](tests/restore.sh) |

## Run the demo

Open **Code → Codespaces → Create codespace on main** in GitHub. Use a Docker-enabled codespace. In its terminal, run the following commands. Store the generated password in a password manager before closing the session.

```bash
export DB_PASSWORD="$(openssl rand -hex 24)"
export REVIEW_PASSWORD="$(openssl rand -hex 24)"
export REVIEWERS="{\"reviewer\":\"$REVIEW_PASSWORD\"}"
echo "$REVIEW_PASSWORD"
docker compose up --build -d
```

Open private forwarded port 8000 and sign in as **reviewer**. Keep the port private and use HTTPS. The default Compose configuration limits the API to loopback. PostgreSQL uses a named volume. Retain the database password when recreating the deployment. Set REVIEWERS to a JSON object mapping usernames to unique high-entropy passwords. Owners can grant or revoke access in **Manage reviewers**. Each reviewer sees the reviews they own or share.

### Review the example

1. Select **Use SPRINT and ACCORD example**, then **Import reports**. PubMed supplies four publications including a combined analysis. Review the title, abstract, identifiers and neighboring reports. Select **Compare evidence** to inspect the two source passages.
2. Assign the primary report and cognitive follow-up to SPRINT. Use ACCORD for the diabetes trial. For the combined analysis, enter both names separated by a comma. Check the original publication before accepting a relationship.
3. Review **History**, undo a decision and inspect the new revision. **Keep separate** records a standalone report. **Defer** marks an unresolved decision. Export includes pending and deferred rows. Each accepted membership has a separate row.
4. To resume, choose the saved review in the header. Reload a stale tab before saving if another tab changed the review.

CSV input uses UTF-8 with a title column. Optional columns are pmid, doi, nct, abstract and authors. Separate authors with semicolons. RIS supports TI/T1, AB/N2, AU/A1, DO, N1 and ER. Imports preserve repeated reports. Enter 2–100 PubMed IDs or import 2–500 CSV/RIS records up to three million characters. Use only material authorized for processing.



### Verify the stack

The first startup downloads both models into an Ollama volume. Once the service is ready, run these checks in the same Codespaces terminal.

```bash
curl -fsS http://127.0.0.1:8000/health
docker compose exec -T api python benchmark.py
```

The [integration workflow](.github/workflows/integration.yml) exercises the real models, live PubMed requests, Chromium review flow, access revocation, conflict handling and database recovery. Its artifact includes a browser screenshot and machine-readable metrics. The OpenID Connect test uses a simulated identity provider.

## Technical documentation

- [Operations](ops/README.md) covers deployment, institutional authentication, metrics, backups and restoration.
- [Evaluation protocol](docs/evaluation.md) defines the planned blinded reviewer study and acceptance criteria.
- [Design proposal](docs/design.md) and [roadmap](docs/roadmap.md) describe the broader research direction and future capabilities.

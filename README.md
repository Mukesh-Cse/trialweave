# TrialWeave

Review clinical trial publications in a private workspace. Import reports, compare related papers, assign one or more study names, and export a revisioned CSV. Every grouping is an explicit reviewer decision.

## Run on GitHub

Open **Code → Codespaces → Create codespace on main** in GitHub. Use a Docker-enabled codespace. In its terminal, run the following commands. Store the generated password in a password manager before closing the session.

```bash
export DB_PASSWORD="$(openssl rand -hex 24)"
export REVIEW_PASSWORD="$(openssl rand -hex 24)"
export REVIEWERS="{\"reviewer\":\"$REVIEW_PASSWORD\"}"
echo "$REVIEW_PASSWORD"
docker compose up --build -d
```

Open private forwarded port 8000 and sign in as **reviewer**. Keep the port private and use HTTPS. The default Compose configuration limits the API to loopback. PostgreSQL uses a named volume. Retain the database password when recreating the deployment. Set REVIEWERS to a JSON object mapping usernames to unique high-entropy passwords. Owners can grant or revoke access in **Manage reviewers**. Each reviewer sees the reviews they own or share.

## Try a complete review

1. Select **Use SPRINT and ACCORD example**, then **Import reports**. PubMed supplies four publications including a combined analysis. Review the title, abstract, identifiers and neighboring reports.
2. Assign the primary report and cognitive follow-up to SPRINT. Use ACCORD for the diabetes trial. For the combined analysis, enter both names separated by a comma. Check the original publication before accepting a relationship.
3. Review **History**, undo a decision and inspect the new revision. **Keep separate** records a standalone report. **Defer** marks an unresolved decision. Export includes pending and deferred rows. Each accepted membership has a separate row.
4. To resume, choose the saved review in the header. Reload a stale tab before saving if another tab changed the review.

CSV input uses UTF-8 with a title column. Optional columns are pmid, doi, nct, abstract and authors. Separate authors with semicolons. RIS supports TI/T1, AB/N2, AU/A1, DO, N1 and ER. Imports preserve repeated reports. Enter 2–100 PubMed IDs or import 2–500 CSV/RIS records up to three million characters. Use only material authorized for processing.

## Service design

- FastAPI serves the browser and the API documented at /docs. Use HTTP Basic over HTTPS. POST /reviews enqueues work. A client-supplied UUID identifies a retry. The worker claims a PostgreSQL row with a transaction lock and processes one import at a time per API process. An interrupted transaction releases the claim. A failed import remains visible and can be resubmitted as a new review.
- MiniLM embeddings stored in pgvector contribute 40% of the text score and character n-gram TF-IDF contributes 60%. Shared authors, registry mentions and publication identifiers contribute additional evidence. Conflicting and multiple trial IDs display warnings. Scores are uncalibrated. Report role suggestions use title rules. A shared ID can be a background reference.
- Each save checks the revision while locking the review, writes the decision and appends an audit event atomically. Undo restores the previous state of that report. A second undo reverses that restoration.
- GET /health checks database connectivity. Inspect service activity with `docker compose logs api`. Back up the PostgreSQL volume before maintenance. The authenticated /metrics endpoint exposes request and inference duration histograms, token counts and model fallback counters. See [operations](ops/README.md) for deployment, authentication and recovery.

## Model behavior

Compose provisions both models in an internal Ollama service. **Compare evidence** asks Qwen 2.5 0.5B to select a passage from each report. The API validates the selected offsets and returns the original text. Cached selections are scoped to a review and report pair. If inference fails the UI labels the title fallback. Reviewers must judge whether the selected passages support the link.

After three positive and three negative single-study neighbor pairs have been reviewed, a logistic regression model reranks the top ten using reviewer feedback. Multi-study assignments are excluded from training. Scores determine ordering only. Undo recalculates the model from current assignments.

## Verification

[Integration workflow](.github/workflows/integration.yml) runs PostgreSQL and the application in Docker, exercises API authorization, stale writes, RIS and CSV imports, live PubMed retrieval, Chromium interaction, history and downloads. Its artifact contains a screenshot and retrieval metrics. The benchmark masks NCT identifiers in text and compares against a control using the reference labels as identifiers. The control demonstrates the effect of identifiers by construction. Pair assignment and candidate retrieval measure different tasks.

The [first successful integration run](https://github.com/Mukesh-Cse/trialweave/actions/runs/51985818828) measured 70.31% precision@10 and 33.90% recall@10 on 65 masked reports. The identifier control reached 100% and 48.39% respectively. Each report has more than ten relevant neighbors. No method can recover them all in ten suggestions. These proxy labels measure retrieval within three known trial families. Independent reviewer accuracy and time savings remain unmeasured.

[Public-data pilot](pilot/README.md) · [Research](docs/opportunities.md) · [Proposed architecture](docs/design.md) · [Evaluation protocol](docs/evaluation.md) · [Longer-term roadmap](docs/roadmap.md)

The design documents describe optional and future capabilities. The application requires a human decision for each assignment. Published benchmarks use registry labels and do not establish clinical validity.

# Operating TrialWeave

## Private deployment

GitHub Actions runs the complete stack on disposable Ubuntu runners. To retain data across runs, the release workflow targets a dedicated Linux runner with Docker Compose, the label trialweave and an HTTPS proxy forwarding to loopback port 8000. Use a protected production environment and restrict runner access to trusted deployments. Configure a writable private /var/backups/trialweave directory on encrypted storage outside the checkout.

Set production secrets DB_PASSWORD and REVIEWERS (JSON username-to-password mapping). Set the repository variable TRIALWEAVE_HOST_READY to true only when the runner is registered. Dispatch **Deploy TrialWeave** on main. The release script backs up an existing database, builds the API, starts services and checks readiness. On startup failure it attempts to restore the previous API image. Review migrations separately before a database downgrade. Keep an off-host backup copy and configure retention for the host.

For a private GitHub Codespace use the root README. Ollama pulls all-minilm and qwen2.5:0.5b into a named volume. Budget for CPU inference and initial model downloads. Ollama and PostgreSQL have no published ports. The service processes authorized report text inside the stack. PubMed lookups send publication IDs to NCBI.

## Institutional sign-in

Register a confidential OpenID Connect web application with an HTTPS callback ending in /callback. Configure OIDC_ISSUER, OIDC_CLIENT_ID and OIDC_CALLBACK as environment variables, plus OIDC_CLIENT_SECRET, SESSION_SECRET (32 or more random characters) and OIDC_SUBJECTS as environment secrets. OIDC_SUBJECTS maps trusted provider subject IDs to stable unique reviewer usernames. Set REVIEWERS to an empty JSON object for SSO. Preserve usernames when migrating from Basic authentication. A configured issuer switches off Basic sign-in.

Authlib performs authorization code exchange with PKCE and ID token validation. The app checks issuer and enrollment, sets an HTTPS-only signed session for one hour and supports POST /logout. The CI identity test simulates the provider response. Validate discovery, redirect, token exchange and logout with the target institution before admitting real users.

## Operations

- Monitor /health and the authenticated /metrics endpoint. Track trialweave_request_seconds, trialweave_inference_seconds, trialweave_tokens_total and trialweave_fallbacks_total. Check model service logs when fallbacks increase. For a service using SSO, use a protected application session.
- The release workflow schedules a backup at 02:15 UTC when the host is enabled. Run bash ops/backup.sh with BACKUP_DIRECTORY set for an additional archive. Each successful archive has a .dump suffix. Restrict access because archives contain review data.
- Restore an archive into a fresh pgvector database with pg_restore --exit-on-error. Verify row counts, review history and evidence before switching traffic. The CI restore test covers reviews, events, embeddings and evidence in a separate database.
- For real reviewer measurements, run python pilot/score_review.py observations.csv in a private GitHub Codespace. Use columns batch, condition, pmid, reference, decision, seconds. Use manual and assisted as conditions. Separate memberships with | and use a unique study ID for each singleton. Leave unresolved decisions empty. Keep confidential reviewer files outside Git.

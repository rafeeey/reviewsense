# ReviewSense v1.1 roadmap

**[v1.1 release candidate and verification](RELEASE.md)** · [Initial audit](J00-AUDIT.md) · [Frozen baseline](BASELINE.md) · [Architecture](ARCHITECTURE.md) · [J01 contract](J01-READINESS.md) · [J02 contract](J02-KEYWORDS.md) · [J03 contract](J03-EXPLAIN.md)

The release should help users understand Indonesian telemedicine reviews, inspect the model's reasoning and take away a safe report. Keep the v1.0 classifier and Streamlit fallback. Make each displayed number traceable to a submitted batch or a clearly labeled historical evaluation.

## Delivery gates

The sequence is J00 through J07. The dependency column identifies what each deliverable actually consumes. J01–J03 provide standalone Python functions for summaries, keyword analysis and individual explanations. J04–J07 integrate those functions in the owner-approved local release candidate. Deployment requires separate approval.

| Stage | Depends on | Acceptance evidence |
|---|---|---|
| J00 · Foundation | Frozen v1.0 | Inspect code and history, verify artifact, dataset, split and scores, run regressions, review risks and hand off five documents. No product changes. |
| J01 · Summary | J00 prediction contract | Four ordered outcomes, explicit denominator, truthful Indonesian description, unknown-only and tie cases, no mutation. Pass the [test matrix](J01-READINESS.md). |
| J02 · Phrases | J01 batch semantics and fitted vectorizer | Known-class phrase tables show support and a reproducible comparison. Verify repeated tokens, ties, rare terms, absent groups, placeholders, unseen text and no densification of the full matrix. |
| J03 · Explanation | Frozen model and prediction contract, independent of keyword ranks | Predicted-class signed terms, intercept and residual reconstruct the decision score within tolerance. Check all classes, mixed signs, class mapping, ties and abstention. |
| J04 · Excel | J01 and J02 plus original prediction rows | Reopen five sheets, reconcile counts and row order, verify literal untrusted text, blank unknown scores, limitations and bounded memory. J03 is optional for this workbook. |
| J05 · FastAPI | J01–J04, approved request and error contracts | Validate schemas, readiness, bad artifacts, limits, nulls, CORS, privacy, exports and model parity. Publish versioned OpenAPI and synthetic fixtures. |
| J06 · React UI | J05 contract and fixtures | Six views, both themes, accessible mobile and keyboard workflows, explicit request states, upload and download parity. Pass locked install, typecheck, build and component checks. Final design belongs here. |
| J07 · Release readiness | Integrated J05 and J06, preserved Streamlit | Independent end-to-end comparison, resource and cold-start evidence, privacy review, deployment and rollback rehearsal. Require explicit approval before switching the primary demo. |

For each Python change, run targeted tests, the full pytest suite, Ruff and pip check. Preserve the model, training inputs, published split and historical reports. Treat a change in label mapping, score meaning, validation, export behavior or retention as a review decision. Never tune on the published holdout.

## Out of scope

No aspect-based sentiment analysis, topic clustering, model replacement, transformer tuning, cross-domain expansion, automated scraping, accounts, subscriptions or LLM-dependent analytics. No demonstrated need for databases, queues, microservices, billing, external inference or a second rendering server. Revisit capacity only after measuring the bounded workload.

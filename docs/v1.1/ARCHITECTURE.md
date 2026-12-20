# ReviewSense v1.1 architecture

Keep one Python package, one FastAPI service and a same-origin static React application.
Streamlit remains the primary demo. See [release evidence](RELEASE.md).

## Boundaries and alternatives

Today [app.py](../../app.py) caches a checksum-verified joblib model, reads metrics, renders three pages, parses CSV, counts labels and triggers downloads. It runs on import. [model.py](../../reviewsense/model.py) already separates classification and CSV escaping from rendering. [data.py](../../reviewsense/data.py) and [train.py](../../reviewsense/train.py) own offline curation and fitting. Training writes files and must never run on an API request.

- **Recommended** — Keep inference, analytics, explanations and reporting callable in-process. The API owns transport, input bounds, errors and conversion to JSON or files. One typed browser client consumes that contract. Streamlit can continue calling Python directly. This keeps one source for label and score semantics.
- **Considered** — Making Streamlit an API client too would centralize transport but remove the independent fallback during outages. Storing upload IDs would save recomputation for exports but introduce retention and access-control obligations. At the current limits, reprocess on explicit export and measure the cost.
- **Frontend** — A static SPA fits user-initiated analysis. No requirement for server-rendered search pages or a second server runtime. Prefer same-origin hosting for the browser and API, with a separate static host only if operationally simpler.

## Analytics feasibility

| Proposed owner | Reuse and method | Failure modes and proof |
|---|---|---|
| J01 · `reviewsense/analytics.py` | Count `predict_reviews` labels only. [Contract and example](J01-READINESS.md). | Check fixed order, missing classes, abstentions, totals and ties. Never use training cleanup on an uploaded batch. |
| J02 · `reviewsense/keywords.py` | Transform original reviews once with fitted `tfidf`. Look up approved columns in `vocabulary_` and count sparse nonzero entries. See the [J02 contract](J02-KEYWORDS.md). | Test hand-counted groups, repeated terms, thresholds, class absence and deterministic ties. Limit displayed terms. |
| J03 · `reviewsense/explain.py` | Use the same raw input, fitted `tfidf` and `classifier`. Read active columns only. | Assert the additive identity for each class and top-k truncation, including negative contributions. Test zero vectors and shuffled label order. |
| J04 · `reviewsense/report.py` | Use verified predictions and model identity. Write XLSX in memory with openpyxl 3.1.5 in both locks. | Reopen with formulas visible. Verify sheet names, row counts, number formats, missing values, text safety, Unicode and size bounds. |

**J02 scoring.** [Keyword extraction](J02-KEYWORDS.md) ranks up to 10 approved phrases for each of POSITIVE and NEGATIVE. A phrase needs support in at least three reviews from that group. Contrast compares its prevalence against all other known predictions, including neutral, in percentage points. With no comparator, rank by support and return null comparison fields. UNKNOWN rows are excluded.

**[J03 explanation contract](J03-EXPLAIN.md).** Resolve k from the maximum class probability and `classifier.classes_`. For each active term j use `x[j] * coef_[k,j]`. Verify `intercept_[k] + sum(contributions)` against `decision_function(X)[0,k]` (absolute tolerance 1e-8, zero relative tolerance). Show up to 10 approved terms ranked by absolute magnitude, retain signs, break ties by feature name and return the signed sum of omitted terms. This explains a single class logit. Competing classes also affect probabilities. Correlated n-grams can share credit. No causal, calibrated or medical claims. UNKNOWN has no selected class.

**Term privacy across J02–J04.** Treat every term as potential personal data, even if it occurs in training. Return only terms active in the submitted text and approved for display. Suppress contact placeholders, identifiers, contact-like tokens and possible names. For a public demo prefer a small reviewed allowlist of domain terms and suppress uncertain phrases. Apply the same filter before JSON, charts or export, render literal text only and never log terms. For J03 include suppressed contributions in the signed remainder so the score still reconciles. Show a withheld-terms notice if necessary. Use synthetic names, IDs, contact patterns and markup in tests and assert no restricted term appears in keyword or explanation fields, report analysis sheets or logs. The separate Predictions sheet intentionally returns the user's input and requires a privacy warning.

**J04 workbook.** Executive Summary, Sentiment Distribution, Keywords, Predictions and Model Limitations. Include model SHA, denominator, support and score caveats. Preserve source order and original review text only in the user-requested prediction export. Write untrusted strings as explicit literal text throughout, never inferred formulas, links or macros. Reject unsupported controls with a safe row error. Test `=`, `+`, `-`, `@`, leading whitespace, embedded quotes/newlines and term cells. Inspect reopened cell types and external relationships. Reuse `csv_for_download` for CSV only. XLSX percentages must use fractions under percentage formats, blanks for unavailable values and static numbers for totals. Measure the largest accepted export.

**Implemented J04.** `build_report(frame, vectorizer, model_sha256)` accepts the trusted
prediction frame, its fitted vectorizer and verified identity. It computes J01 and
J02 once, uses static cells and retains original review strings only in Predictions.
The pinned openpyxl 3.1.5 worksheet writer uses an in-memory XML buffer to avoid
temporary plaintext. Recheck this private writer integration on upgrades.

## J05 wire contract

Install `requirements-lock.txt`, run `python -m uvicorn reviewsense.api:app --no-access-log --workers 1 --limit-concurrency 16`
and read [OpenAPI](http://127.0.0.1:8000/openapi.json), [synthetic responses](../../examples/api-v1.json)
and [typed fields](../../reviewsense/schemas.py). The examples use `Biasa saja`,
a batch of `bagus` and `qzxvplmnbtr`, and a non-string input. Successful analyses
carry `model_sha256` in JSON or `X-Model-SHA256` in files. Package version is separate.

| Method and path | Input | Success (200) |
|---|---|---|
| `GET /health` | None | `{"status":"ready"}` when checks pass. Otherwise 503 without exception details. |
| `GET /api/v1/model/metrics` | None | `model_sha256`, `package_version`, ordered `labels`, `evaluated_at_utc`, `train_rows`, `test_rows`, `accuracy`, `macro_f1`, `weighted_f1`, `per_class` (precision, recall, F1, support), `confusion_matrix`, majority comparator and `abstention_applied:false`. Return only allowlisted values from the verified report. |
| `POST /api/v1/predict` | JSON `{"review":"Biasa saja"}` | SHA and one `result` as defined below. |
| `POST /api/v1/analyze/batch` | Multipart `file`, one CSV | SHA, `rows` in input order with one-based parsed row number, review and result, `summary` per J01 and `keywords` per J02. `Accept: text/csv` requests the existing escaped prediction CSV instead. |
| `POST /api/v1/explain` | Same JSON as predict | SHA, result and `explanation` for `result.prediction`, with intercept, decision score, signed terms and remainder. On abstention use null and reason `no_known_vocabulary`. |
| `POST /api/v1/reports/excel` | Same CSV, reprocessed under the same limits | Binary XLSX attachment, fixed safe filename, MIME `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`. |

A known result contains `prediction`, `has_known_vocabulary:true`, `model_score` (maximum) and `scores` keyed by `NEGATIVE`, `NEUTRAL` and `POSITIVE` from `classes_`. Values are finite model probabilities in [0,1] summing to approximately one. For UNKNOWN return `{"prediction":"UNKNOWN","has_known_vocabulary":false,"model_score":null,"scores":null}`. Never serialize NaN or add a fourth probability. Preserve the existing low-score hint below 0.6 as a display heuristic.

**Validation and errors**

- One JSON review string (64 KiB body) or one multipart `file` (5 MiB file,
  16 KiB framing allowance, at most eight 4 KiB part headers). Read for at most 30 s.
  UTF-8 CSV with optional BOM, 1–64 distinct headers including exact `review`,
  matching quote-aware widths and 1–5,000 data records. Row numbers count parsed
  records from one. Quoted commas and newlines survive. Empty records invalidate
  the batch. Literal NA is text. Extra columns are ignored after width validation.
- Reject reviews over 5,000 characters, unsupported XML controls, missing letters
  after decoding entities and NFKC but before contact substitution (including
  phone-only strings), duplicate JSON keys or classifier validation failures.
  These intake decisions intentionally differ from v1.0 pandas inference, silent
  blank skipping, duplicate header renaming and phone substitution. No change to
  label semantics. The email rule skips redundant suffix attempts on long tokens.
- Send the active `X-Expected-Model-SHA256` on follow-up POSTs. On 409 clear
  results and reanalyze. Each export reprocesses the original file.
- Failures use `{"error":{"code":"invalid_review","message":"Invalid review","row":3}}`,
  with row only when applicable. Malformed data 400, foreign origin 403,
  read timeout 408, mismatch 409, too large 413, unsupported media 415,
  contract violation 422, busy 429, unavailable 503, unexpected failure 500.
  See [FastAPI error handling](https://fastapi.tiangolo.com/tutorial/handling-errors/).

**Serving and privacy**

[Startup](../../reviewsense/serving.py) pins model bytes and LF-normalized report
digests, matches metadata, five serving versions and fitted contract. Only trusted
repository artifacts may be loaded. The dependency lock includes FastAPI 0.168.3,
Starlette 1.8.0, python-multipart 0.0.32 and Uvicorn 0.54.0. One admission slot
covers bounded body reads through worker-thread parsing, scoring and serialization.
Health and metrics remain independent. Use the 16-connection transport cap above
to bound pending downloads after serialization. The server itself can return a
plain 503 at this outer limit. Multipart callbacks buffer one file without
spooling. Same origin only, no cross-origin credentials or persistent history.
Disable access logs including query strings, exception capture and proxy body
logging. Responses use no-store. The API cannot control browser downloads,
operating system paging or external proxies.

## J06 browser feasibility

Documentation checked 19 December 2026. [Vite](https://vite.dev/guide/) supplies a React TypeScript template. Pin a compatible [Node LTS](https://nodejs.org/en/about/previous-releases) such as 24 across build and CI, lock dependencies, [typecheck separately](https://vite.dev/guide/features.html#typescript) and build [static dist assets](https://vite.dev/guide/static-deploy.html). [shadcn/ui's Vite setup](https://ui.shadcn.com/docs/installation/vite) covers TS aliases and the [Tailwind Vite plugin](https://tailwindcss.com/docs/installation/using-vite). Its [chart integration](https://ui.shadcn.com/docs/components/base/chart) uses Recharts 3. Confirm [React peer alignment](https://www.npmjs.com/package/recharts), chart height and resize behavior in J06. Check [Vite targets](https://vite.dev/guide/build.html#browser-compatibility) and [Tailwind 4 browser requirements](https://tailwindcss.com/docs/upgrade-guide#browser-requirements) together. These are documented integration paths. No frontend build was attempted in J00.

| View | Data and interaction |
|---|---|
| Overview | Start a review or upload. Show only active batch figures, otherwise onboarding. |
| Review Analyzer | Submit once, inspect labeled scores, abstention, limitations and optional explanation. |
| Batch Analysis | File chooser, validation, preview and explicit processing. Preserve row order, paginate results and offer escaped CSV. |
| Insights | Chart and equivalent table of all outcomes, denominator, support and phrase contrasts. Explain absent groups. |
| Reports | Generate XLSX from the active file, disclose retransmission and handle model mismatch. |
| Model Performance | Show versioned historical metrics, actual-by-predicted matrix, neutral weakness and pre-abstention caveat, separate from batch data. |

Use a small typed fetch client and local form state. [Lift](https://react.dev/learn/managing-state) only the active file, result and model identity to the nearest shared owner. Clear on reset, replacement or reload. No persistent browser history of reviews, query-string text or global store. Use only public configuration in [Vite variables](https://vite.dev/guide/env-and-mode.html). Abort superseded requests and ignore late replies. Submit [FormData](https://developer.mozilla.org/en-US/docs/Web/API/XMLHttpRequest_API/Using_FormData_Objects) with the browser's boundary. Validate status and media type before saving a Blob, revoke the object URL and show errors in-page.

Provide idle, loading, success, empty, all-unknown, validation, timeout and retry states. Do not show stale results or fabricated progress. Preserve Indonesian labels. Test keyboard navigation, focus recovery, announced [status changes](https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html), explicit text alongside [color](https://www.w3.org/WAI/WCAG22/Understanding/use-of-color.html), contrast in light and dark themes and [320 CSS pixel reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html). Stack panels on narrow screens and confine horizontal scrolling to wide tables. Final visual design is deferred.

## J07 migration and rollback

1. Keep Streamlit primary while J01–J04 qualify offline. Establish synthetic fixtures for label, scores, abstention, invalid rows, file limits, CSV escaping, metric display and approved parser differences.
2. Validate J05 responses and files against Python fixtures. Build J06 against the same contract. Verify direct navigation, keyboard, mobile, retry, stale results, re-upload, empty and error cases. Confirm row order, known scores within tolerance, equal labels, counts, file contents and safe logs independently.
3. Evaluate static hosting plus a [Python web service](https://render.com/docs/deploy-fastapi) or one origin serving the built assets alongside the API. Reserve API routes before any [SPA fallback rewrite](https://render.com/docs/redirects-rewrites). [Render free hosting](https://render.com/docs/free) supports previews but can sleep after 15 minutes and take about a minute to wake. Files are ephemeral and instance hours shared. [Existing deployment notes](../DEPLOYMENT.md) record a payment-card prompt. Eligibility, capacity and always-on cost need reconfirmation. No hosting commitment.
4. Before cutover, measure cold and warm readiness, peak memory, latency and concurrent refusal under the largest admitted CSV and XLSX workload. Verify timeout recovery, temp cleanup and health failure. Require an independent parity report, explicit approval and a tested path back to the preserved Streamlit URL and pinned commit. If readiness, privacy or output parity fails, keep or restore Streamlit and disable the new entry point. No live changes in J00.

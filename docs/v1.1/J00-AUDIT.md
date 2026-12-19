# J00 engineering handoff · 19 December 2026

**GO for [J01 only](J01-READINESS.md).** The frozen baseline is reproducible at the level of splits, fitted parameters, predictions and evaluation. A summary can consume the existing prediction column without changing inference or the demo. Future API and deployment decisions do not block that work. The [roadmap](ROADMAP.md) defines subsequent gates.

## Repository and ownership

[rafeeey/reviewsense](https://github.com/rafeeey/reviewsense) default `main` pointed to the same commit as the clean pre-existing local checkout at `cfcb89b2f2b7f0db3cc7cdc3e4137e230593d4fe`. Work used an isolated clone on `audit/j00-v1.1` from the same SHA. Six commits were visible, from `9699e56` (ML and Streamlit), through `d517293` and `ed483b6` (CI investigation), `2e7b80f` and `4239c1d` (deployment and PyArrow), to `cfcb89b` (CI documentation). No tracked AGENTS.md, OMX override or Superpowers documentation convention. The supplied workspace instructions and the repository's existing Markdown structure apply.

| Area | Inspected behavior and consequence |
|---|---|
| [Data](../../reviewsense/data.py) and [config](../../reviewsense/config.py) | Pinned dataset, contact-pattern normalization, duplicate keys, label validation and conflicting-group removal. These offline rules change the population. Keep user batches intact. |
| [Training](../../reviewsense/train.py) | Fixed train-only word TF-IDF (1–2 grams, minimum DF 2, cap 50,000, sublinear TF), balanced Logistic Regression (C 1, 1,000 iterations maximum), majority comparator and report writes. [Baseline](BASELINE.md) records independent reproduction. |
| [Inference](../../reviewsense/model.py) | Validates the entire iterable before scoring. Returns raw review, prediction, maximum, three class scores and vocabulary flag. A second transform detects empty vectors. [Streamlit](../../app.py) owns loading, upload checks, presentation and label counts. |
| Dependencies and checks | `requirements.txt` points to the runtime lock. `requirements-dev.txt` adds ranged pytest and Ruff. CI uses the full exact lock. [pyproject.toml](../../pyproject.toml) targets Python 3.14 and excludes the archived `src/explore_review.py` example from Ruff. No API or frontend project. |
| CI and hosting | [CI](../../.github/workflows/ci.yml) runs full lock install, Ruff and pytest on Ubuntu 3.14 for main pushes, PRs and manual runs. No pip check step. [Runner diagnostic](../../.github/workflows/runner-check.yml) only echoes. [Prior runs](../CI_STATUS.md) cover `4239c1d` and older commits. [Dockerfile](../../Dockerfile) uses the full lock, non-root Streamlit on 8501 and `/_stcore/health`. [Render](../../render.yaml) has automatic deployment off. [Streamlit config](../../.streamlit/config.toml) sets 5 MB upload size and disables usage stats. |

## Fresh local checks

Windows CPython 3.14.2 with the full lock. No edits to the test suite or product. A read-only lookup of push runs for the full baseline SHA found [ReviewSense checks #5](https://github.com/rafeeey/reviewsense/actions/runs/39350406621). Its [test job](https://github.com/rafeeey/reviewsense/actions/runs/39350406621/job/118392988174) recorded successful dependency installation, Ruff and pytest. This evidence postdates the three commits listed in the original CI notes. No workflow was triggered here.

| Command or check | Result |
|---|---|
| `python -m pytest -q` | **14 passed in 6.82 s**. First sandbox run had 13 passes and a Windows access error creating pytest temporary storage for the serialization test. Same suite and interpreter passed with working temporary-folder permissions. |
| `python -m ruff check .` | Exit 0, all checks passed. |
| `python -m pip check` | Exit 0, no broken requirements. |
| `python -m reviewsense.train` | One isolated frozen run. Both CSVs match after line-ending normalization. Only timestamp and model hash changed in metrics. [Byte-level diagnosis](BASELINE.md). |

[Data tests](../../tests/test_data.py) cover cleaning, conflict handling, unknown labels and a synthetic repeatable split. [Model tests](../../tests/test_model.py) use a small synthetic fit for persistence, unseen terms, validation, probability sum and CSV escaping. [App tests](../../tests/test_app.py) exercise the bundled model, navigation and blank input. They visit the CSV page without driving the upload flow. Historical [browser and CI evidence](../../reports/VALIDATION.md) is separate from this run.

### Synthetic probes using the bundled artifact

Direct `predict_reviews` observations, rounded to six decimals. These are behavior checks, with no ground-truth claim.

| Input | Prediction | Maximum score |
|---|---|---:|
| Aplikasi sangat membantu dan mudah digunakan | POSITIVE | 0.995602 |
| Tidak bisa login setelah update | NEGATIVE | 0.941150 |
| Biasa saja | NEUTRAL | 0.854380 |
| qzxvplmnbtr | UNKNOWN | All scores NaN, vocabulary false |
| Dokternya ramah tapi aplikasi sering error | POSITIVE | 0.505275 |

Empty list, empty string, None, `123` as text, a valid row followed by whitespace, 5,001 characters and 5,001 rows each raised ValueError. The mixed example retained its label below the UI's 0.6 warning threshold. Scores are uncalibrated.

A UTF-8 CSV containing the five examples followed by `=SUM(A1)`, two spaces then `+bagus`, `-buruk` and a tab then `@teks` was read with `pd.read_csv(..., nrows=5001)`. The first five outputs matched direct inference. The final four predictions were UNKNOWN, POSITIVE, NEGATIVE and NEUTRAL. `csv_for_download` preserved nine rows and order, wrote a BOM, left the unknown maximum blank and prefixed all four formula-like fields with an apostrophe. Verified by parsing the bytes. No browser upload or spreadsheet application was used. [OWASP describes CSV limitations](https://owasp.org/www-community/attacks/CSV_Injection), particularly after saving and reopening in Excel. Verify actual client behavior before making a safety claim.

## Findings and consequences

**Confirmed discrepancies**

- **Public repository.** GitHub repository metadata on the audit date reports public visibility and owner `rafeeey`. [README](../../README.md) and [deployment guide](../DEPLOYMENT.md) state private and refer to `rafeey7`. Reconfirm the actual hosting connection, source permissions and historical links before redeployment. No conclusion about link redirects or live availability follows. A filename inventory across the six commits found no raw dataset, processed reviews or error-example file. This is not a comprehensive secret or privacy scan.
- **Numeric validation.** A synthetic 12-digit phone-like input returned NEGATIVE (0.510663). `clean_text` substitutes `nomor` before `duplicate_key` checks letters, despite the validation message rejecting number-only input. Decide the intended rule and lock it with parity tests before exposing the API. Never silently change the frozen model.
- **Cleaning passes.** The training frame is precleaned before the vectorizer cleans again. Inference vectorizes raw text once. A nested HTML entity probe `&amp;lt;bagus&amp;gt;` became `&lt;bagus&gt;` after one pass and `<bagus>` after two. Same function, different effective inputs in this edge case. No measured impact on general accuracy is claimed.

**Risks and test gaps**

- **Data handling.** `train_model` writes processed text and individual mistakes to ignored local CSVs. The public manifest has row indices and linkable text hashes. Vocabulary and terms can contain sensitive strings. Redaction is partial. Keep raw data, error examples and uploads out of Git, logs and monitoring. No raw examples from training are included here.
- **Input ambiguity.** A scalar `"bagus"` passed directly to `predict_reviews` gave five rows because the function materializes an iterable. The UI wraps single input correctly. Pandas skipped a blank physical line, parsed `NA` as missing and renamed a second `review` column to `review.1`. A future adapter needs contract tests for these observations, malformed encoding, exact limits and duplicate columns.
- **Integrity.** Streamlit checks joblib against metadata before loading, then reads metrics separately. Missing automated cases include a stale metrics file, corrupt model, UNKNOWN UI, upload limits and CSV round-trip. The model card correctly distinguishes pre-abstention performance. Neutral precision of 0.3151 and possible near duplicates limit interpretation.
- **Optional improvements.** Profile duplicate TF-IDF transformation and container footprint before optimizing. Consider adding pip check to CI. None is required to count existing outcomes.

## Tools and review

Git 2.56.1, Python, Node 26.15.1, npm tooling and OMX 0.25.1 were available. Docker and GitHub CLI were absent from PATH. GitHub connector metadata and Git supplied repository evidence. The native app ran outside attached tmux. No OMX Team session or routing change. Local role files selected explore (gpt-6-luna medium), architect (gpt-6.3-astra xhigh), researcher and code-reviewer (gpt-6.2-sol high). Their scopes were inventory, boundary design, official compatibility sources and independent review respectively.

Used Superpowers for discovery, isolated work, parallel agents, brainstorming, writing plans, systematic debugging, requesting and receiving review, and verification. Ponytail kept the proposal small. Find Skills was checked against the capability requirements. No capability gap required a marketplace search or installation. Only the project's existing locked dependencies were installed in an isolated environment.

### Independent review

**Independent code reviewer verdict · GO for label-only J01.** No critical or high-severity blocker. The reviewer checked the six artifact and CSV digests, normalized CSV equality, manifest uniqueness and class counts, the two differing metrics fields, the three differing decompressed bytes and the pytest retry log. They reviewed the separation, dependencies, proposed interfaces, scientific limits, privacy and regressions. Training, live services and browser behavior were outside their independent rerun.

| Review finding | J00 resolution and remaining gate |
|---|---|
| Medium · Private scratch outputs | Removed the isolated raw CSV, processed reviews and error examples after verification. Confirmed all three absent. No original files touched. |
| Medium · Exposed terms | Added common suppression, literal rendering and synthetic privacy tests to the design. Suppressed J03 terms flow into the signed remainder. Validate across API, UI, logs and workbook before release. |
| Medium · Silent CSV field shift | Reviewer and lead separately reproduced a one-column `review` header followed by `Bagus,buruk` and `Bagus,netral`. Pandas inferred `Bagus` as both index values and selected only `buruk` and `netral` for inference. J05 must check field widths with quoting respected. Until then, malformed inputs can silently change the text being scored. |
| Low · Scope of evidence and serving pins | Clarified the precleaned evaluation input and separated training provenance from serving dependencies. No new runtime required for J01. |

The existing application remains unchanged. The confirmed parsing and numeric validation issues apply to intake. The proposed reducer receives validated outcome labels only.

## Limits

No fresh hosted Actions run, cloud check, Docker build, browser end-to-end test, Excel client check, performance benchmark or deployment. [Architecture](ARCHITECTURE.md) identifies future privacy, capacity and parity gates. Documentation only. No changes to code, dependencies, CI, historical reports, split or model.

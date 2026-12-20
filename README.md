# ReviewSense

**Indonesian telemedicine review sentiment analysis, from a reproducible dataset audit to an interactive app.**

ReviewSense classifies Indonesian application reviews as **positive, neutral, or negative** using TF-IDF + Logistic Regression. The Streamlit app supports individual reviews, CSV batches, and inspection of actual model results.

**[Open the v1.0 Streamlit demo →](https://rafeey7-reviewsense.streamlit.app/)** — no login required. Idle apps may need time to wake up.

![Example prediction in the ReviewSense interface](docs/images/dashboard.png)

## v1.1 release candidate

The new Indonesian workspace combines single-review explanations, batch
summaries, sentiment-specific phrases, CSV and five-sheet Excel downloads.
The historical model panel uses the frozen evaluation. Streamlit remains
the primary demo. [Verification and rollback](docs/v1.1/RELEASE.md) ·
[API contract](docs/v1.1/ARCHITECTURE.md) · [Synthetic examples](examples/api-v1.json)

![ReviewSense workspace with synthetic examples](docs/images/v11-overview.png)

Use Python 3.14 and Node 24 LTS (see `frontend/.nvmrc`). From the repository root
in PowerShell, build before starting the single local server.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
npm --prefix frontend ci
npm --prefix frontend run build
.\.venv\Scripts\python.exe -m uvicorn reviewsense.api:app --workers 1 --limit-concurrency 16 --no-access-log
```

Open [the workspace](http://127.0.0.1:8000/) or [OpenAPI](http://127.0.0.1:8000/openapi.json).
For hot reload, leave the API running and use `npm --prefix frontend run dev`
in another terminal. The Vite proxy preserves the browser origin.
From `frontend/` run `npm run typecheck`, `npm run lint`, `npm test`, and
`npm run e2e` (API running). Local tests use Chrome. Set
`$env:APP_URL="http://127.0.0.1:8000"` for production-build tests. Stop a
separate Vite dev process before starting the test-managed one.

Use synthetic or de-identified reviews. CSV requires UTF-8 and one exact
`review` column. Limits are 5 MiB, 5,000 rows, 64 unique column names and
5,000 characters per review. Blank records, shifted fields and phone-only
inputs fail the batch. Literal NA remains text. UNKNOWN stays in summary
totals and has no probability. File exports resend the original CSV and include
review text. Treat downloaded files as sensitive. Use text import for CSV and
avoid enabling spreadsheet formulas.

## Measured results

Evaluation uses **3,602 held-out reviews**, a stratified 80/20 split with seed 42, and hyperparameters fixed before evaluation. No test-set tuning was performed.

| Model | Macro-F1 | Accuracy | Weighted-F1 |
|---|---:|---:|---:|
| Majority-class baseline | 0.282 | 73.29% | 0.620 |
| TF-IDF + Logistic Regression | **0.731** | **89.09%** | **0.899** |

| Class | Precision | Recall | F1 | Test examples |
|---|---:|---:|---:|---:|
| Negative | 0.814 | 0.908 | 0.859 | 836 |
| Neutral | 0.315 | 0.548 | 0.400 | 126 |
| Positive | 0.971 | 0.902 | 0.935 | 2,640 |

**Neutral sentiment remains a weakness.** Macro-F1 is emphasized because the dataset is imbalanced. This is one random split in one domain, not evidence of general Indonesian-language performance. Scores are uncalibrated model probabilities, not guarantees.

Evidence: [metrics](reports/metrics.json), [confusion matrix](reports/confusion_matrix.csv), [model card](docs/MODEL_CARD.md), [split manifest](reports/split_manifest.csv).

## Run the Streamlit fallback

Requires **Python 3.14**. Verified on Windows with Python 3.14.2. The trained model is included (under 1 MB), so app startup does not download data or train.

In PowerShell, inside the repository:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

On Linux/macOS, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.
Open the local URL printed by Streamlit, normally `http://localhost:8501`.
In VS Code, select the project's `.venv` interpreter.

- **Analisis ulasan:** enter text and inspect the label and all three class scores.
- **Analisis CSV:** upload UTF-8 CSV with a `review` column and download predictions. Limits: 5 MB, 5,000 rows, 5,000 characters per review. Invalid reviews are rejected with an explanation.
- **Kinerja model:** inspect F1, class metrics, confusion matrix, and data audit.
- Completely unseen vocabulary returns `UNKNOWN`. This does not detect every out-of-domain input.

[Example CSV](examples/reviews.csv) contains synthetic text for trying the app, not training/evaluation data.

## Reproduce training

```powershell
.\.venv\Scripts\python.exe -m reviewsense.data
.\.venv\Scripts\python.exe -m reviewsense.train
```

Downloads are pinned to dataset version 2 and verified by SHA-256. Training regenerates the model, metadata, metrics, split manifest, and a local error-analysis CSV. Raw data and individual error examples are excluded from Git.

```mermaid
flowchart LR
    A[Versioned CSV + checksum] --> B[Normalize and audit]
    B --> C[Remove conflicts and duplicates]
    C --> D[Stratified train / test split]
    D --> E[Fit TF-IDF + classifier on train]
    E --> F[Compare with baseline on holdout]
    E --> G[Saved pipeline]
    G --> H[Streamlit predictions]
```

The split contains **14,406 training** and **3,602 testing** reviews with zero normalized-text overlap. TF-IDF vocabulary and IDF weights are fit only on train. Rating, platform, app name, sentiment, and complexity weights are not predictor inputs. Cleaning retains negations such as `tidak` and `nggak`.

## Dataset and attribution

*A Weighted Sentiment Dataset for Indonesian Telemedicine Text Classification*, version 2, by **Fakhri Wahid Athallah, Ihya Choerul Ulumudin, Rhio Sutoyo, and Esther Widhi Andangsari**. [Mendeley Data](https://data.mendeley.com/datasets/rmmmf2dp8d/2), DOI [10.17632/rmmmf2dp8d.2](https://doi.org/10.17632/rmmmf2dp8d.2), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

| Audit step | Rows |
|---|---:|
| Original dataset | 19,680 |
| Removed empty/nonlinguistic text | 79 |
| Removed rows in 43 conflicting-label groups | 242 |
| Removed remaining normalized duplicates | 1,351 |
| Retained | **18,008** |

The 79 unusable texts include 52 missing reviews. Changes include Unicode/case/whitespace normalization, replacing common contact/URL patterns, and removing invalid, conflicting, or duplicate texts. Details: [DATASET.md](docs/DATASET.md). Dataset/model attribution is retained; project code is MIT licensed.

## Project layout

```text
app.py                    Streamlit fallback
frontend/                 React workspace and browser tests
reviewsense/              Dataset, cleaning, training, inference
models/                   Trained pipeline and provenance metadata
reports/                  Actual metrics and split manifest
tests/                    Cleaning, leakage, inference, export and UI checks
examples/                 Synthetic CSV for trying the app
docs/                     Dataset/model cards and deployment guide
src/explore_review.py     Original beginner Pandas exercise
```

## Checks and deployment

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m pip check
```

GitHub Actions is configured for pushes to `main`, pull requests, and manual runs.
See [local validation](reports/VALIDATION.md) and [live Actions status](https://github.com/rafeeey/reviewsense/actions/workflows/ci.yml).
**Historical v1.0 checks**, verified on 20 October 2026, three consecutive runs completed successfully, including dependency installation, Ruff lint, and pytest: [39185585894](https://github.com/rafeeey/reviewsense/actions/runs/39185585894), [39183619572](https://github.com/rafeeey/reviewsense/actions/runs/39183619572), and [39181954439](https://github.com/rafeeey/reviewsense/actions/runs/39181954439). The earlier startup failures and account warning are historical; they are no longer a current CI blocker. See [CI status and history](docs/CI_STATUS.md).

The [public demo](https://rafeey7-reviewsense.streamlit.app/) is deployed on Streamlit Community Cloud with Python 3.14 and `app.py`. Anonymous access, health, a single prediction, and CSV upload/prediction/download were verified on 19 October 2026. Runtime dependencies are pinned to match the model, with PyArrow 24 matching the host's compatibility adjustment. Docker and Render configuration are available as alternatives: [DEPLOYMENT.md](docs/DEPLOYMENT.md). Render setup was paused when card verification was requested. Deployment verification and successful GitHub Actions runs are recorded separately.

## Limitations and next experiments

- Neutral has low precision and relatively few training examples.
- Random splitting does not establish generalization to new apps or future reviews. Reviewer IDs and dates are unavailable for grouped/time-separated evaluation.
- Semantic near-duplicates can remain after normalized-text deduplication.
- Code-switching, sarcasm, misspellings, and mixed sentiment can be misclassified.
- Probabilities are uncalibrated; a high score is not verified confidence.
- Future tuning should use validation/CV inside train, not the published holdout. App-held-out evaluation, character n-grams, and calibration are possible next steps.

ReviewSense analyzes sentiment; it does not assess medical quality or provide medical advice.

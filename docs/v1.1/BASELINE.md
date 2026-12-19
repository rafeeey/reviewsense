# ReviewSense v1.0 frozen baseline

**19 December 2026 · [cfcb89b2f2b7f0db3cc7cdc3e4137e230593d4fe](https://github.com/rafeeey/reviewsense/tree/cfcb89b2f2b7f0db3cc7cdc3e4137e230593d4fe)**

**Reproduced the scientific result.** One isolated run of the original training command reconstructed the split and all evaluation fields. The shipped model independently produced the published results. Rebuilding did change the file hash. Keep the original artifact as the release identity.

## Chain of evidence

| Object | SHA-256 measured in J00 |
|---|---|
| [Shipped joblib](../../models/sentiment.joblib) | `c3340f807b0eae12f466448e66639350eb0c15a2ca5be26ba8a7c2b1eca092cd` |
| Publisher CSV, 2,851,774 bytes | `0683edcdd9ce0263cb01efc4fc76703f89f245b23bd5bc0990ede0b14f248155` |
| [Split manifest](../../reports/split_manifest.csv), Git LF | `4b9775500330af1140964894c4c4ac191ceb08584da995dd5fbb787a6c9e4a26` |
| [Confusion matrix](../../reports/confusion_matrix.csv), Git LF | `f78df0bb286d118ff1bb867decc47e8b83602359b78d06c6a5c3b091b93d9a82` |
| Scratch rebuild, joblib | `da2a55703c7aa7c7655c3ff74e1426d917213c14b0e6a16269b271c41c0e52b0` |
| Scratch manifest, Windows CRLF | `4262ab2f65ff0dcb251d0222b0851da04473756f60c000851f441429efe47c4a` |

The shipped digest matches [metadata](../../models/metadata.json) and [metrics](../../reports/metrics.json). All metadata fields agree with the corresponding report fields. The fresh download from [Mendeley Data v2](https://doi.org/10.17632/rmmmf2dp8d.2) matched the [configured digest](../../reviewsense/config.py), both records and the pre-existing local dataset. See [attribution, CC BY 4.0 and transformations](../DATASET.md). No reviews are needed to read this audit.

**Environment.** Windows x64, CPython 3.14.2, pip 25.3, new virtual environment. All 48 installed pins checked against [requirements-lock.txt](../../requirements-lock.txt), including pandas 3.0.6, NumPy 2.5.4, scikit-learn 1.9.1, SciPy 1.18.1, joblib 1.6.0, Streamlit 1.66.0, PyArrow 24.0.0, pytest 9.1.1 and Ruff 0.17.1. Python and all six packages recorded in training metadata match. The [historical hosted interpreter](../DEPLOYMENT.md) was 3.14.8. No hosted runtime was inspected here.

## Population and split

[Cleaning](../../reviewsense/data.py) reduced 19,680 rows to 18,008. Subtract 79 unusable texts (including 52 missing), 242 rows in 43 conflicting groups, then 1,351 duplicates. Keep the first remaining row per normalized key. [Training](../../reviewsense/train.py) uses a seeded stratified 20% holdout (42). The published manifest contains 18,008 distinct in-range zero-based source indices and 18,008 distinct SHA-256 keys. Both the manifest and the independently re-created split give these counts.

| Actual label | Clean | Train | Holdout |
|---|---:|---:|---:|
| NEGATIVE | 4,181 | 3,345 | 836 |
| NEUTRAL | 630 | 504 | 126 |
| POSITIVE | 13,197 | 10,557 | 2,640 |
| **Total** | **18,008** | **14,406** | **3,602** |

No shared normalized key across partitions. Both regenerated CSVs are byte-identical to Git after replacing CRLF with LF, consistent with [attributes](../../.gitattributes). The pre-existing local manifest has the Windows digest above. Rows, keys, labels and assignments agree.

## Published versus observed

The [original report](../../reports/metrics.json) is dated 2026-10-18 UTC. Each observed column below uses the same frozen holdout. Display rounding only. The entire classifier evaluation object, including per-class precision, recall and support, matched exactly.

| Measure | Published | Shipped model rerun | Fresh fit |
|---|---:|---:|---:|
| Accuracy | 89.09% | 89.09% | 89.09% |
| Macro-F1 | 0.7313 | 0.7313 | 0.7313 |
| Weighted F1 | 0.8988 | 0.8988 | 0.8988 |
| NEGATIVE F1 | 0.8586 | 0.8586 | 0.8586 |
| NEUTRAL F1 | 0.4000 | 0.4000 | 0.4000 |
| POSITIVE F1 | 0.9354 | 0.9354 | 0.9354 |

Independent arithmetic from the CSV, rows actual and columns predicted in the table's class order, gives 759 + 69 + 2,381 = 3,209 correct out of 3,602 (0.890893947806774). Per-class F1 is twice the diagonal divided by its row total plus column total. Their mean is 0.7313244796883746. Neutral has 69 correct of 219 predicted, precision 0.3151. The original most-frequent comparator also reproduced (73.29% accuracy, macro-F1 0.2820).

These scores describe `Pipeline.predict` on **precleaned holdout reviews** from `prepare_data`, before `predict_reviews` abstains. Raw single-pass API performance remains unmeasured. UNKNOWN is an application outcome. Excluding ambiguous duplicates before splitting uses labels in curation and can simplify evaluation. TF-IDF was fitted only on training reviews. Exact-key disjointness cannot exclude near duplicates, repeated authors, app effects or time drift. No tuning, new experiments, calibration or external validation. See the [model card](../MODEL_CARD.md).

## Reproduction and artifact identity

1. Use a fresh environment with the full lock at the pinned commit. Copy only `reviewsense/` into an empty, private scratch root outside the checkout. Verify its Python file hashes against the source, use that root as the working directory and check `reviewsense.config.ROOT` before training. The command writes to paths relative to the package.
2. Obtain `WeightedSentimentTelemedicineDataset.csv` via `DATA_URL` and verify `DATA_SHA256` before placing it in scratch `data/raw/`. The provided `python -m reviewsense.data` performs these checks. J00 preverified the download and the unchanged training entry point verified it again.
3. Run `python -m reviewsense.train` once there. Compare both CSVs and report objects. Only `created_at_utc` and `model_sha256` differed in metrics. Discard private processed reviews and error examples after verification. Never run this in the release checkout for an audit.
4. Verify each model against its own metadata before loading. Rebuild the held-out input via `prepare_data` and `split_data`. Compare `evaluate`, predicted classes and `predict_proba` arrays. Observed **0 label differences and 0 maximum absolute probability difference** across 3,602 rows. Class order, 22,487-feature vocabulary, IDF, 3 × 22,487 coefficients, intercepts and iteration counts matched exactly.
5. To diagnose the byte mismatch, compare the zlib-decompressed joblib streams. Both were 1,447,604 bytes. Just three bytes differed, within the six-byte little-endian value of `tfidf._stop_words_id` at offset 180,774. Removing that field's value in memory made the streams identical. Installed scikit-learn `feature_extraction/text.py` lines 397, 409 and 422 use `id(self.stop_words)` for this cache. It can differ by process. This explains this run only. Always enforce the complete original checksum when serving.

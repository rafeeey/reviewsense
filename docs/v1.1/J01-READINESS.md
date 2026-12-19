# J01 · Smart Review Summary

[Summarize one batch](../../reviewsense/analytics.py) by passing the prediction labels returned by [predict_reviews](../../reviewsense/model.py). The function uses only the Python standard library and the existing [label order](../../reviewsense/config.py).

```python
from reviewsense.analytics import summarize_predictions

summary = summarize_predictions(results["prediction"].tolist())
```

## Contract

`summarize_predictions(predictions: Sequence[str]) -> dict` accepts 1–5,000 exact label strings. It raises `ValueError` for scalar strings, bytes, empty or oversized batches, nulls, non-strings and unexpected labels. One invalid item rejects the entire batch. Errors omit input values.

The predictor assigns UNKNOWN when it recognizes no vocabulary. The summary counts those labels directly, regardless of model scores. Its output contains only aggregate counts, percentages and an Indonesian description.

For `["POSITIVE", "UNKNOWN", "NEUTRAL", "POSITIVE"]` the result is

```json
{
  "total": 4,
  "known": 3,
  "unknown": 1,
  "distribution": [
    {"label": "NEGATIVE", "count": 0, "percentage": 0.0},
    {"label": "NEUTRAL", "count": 1, "percentage": 25.0},
    {"label": "POSITIVE", "count": 2, "percentage": 50.0},
    {"label": "UNKNOWN", "count": 1, "percentage": 25.0}
  ],
  "summary": "2 dari 4 ulasan diprediksi positif, 1 netral, dan 0 negatif. Kosakata 1 ulasan tidak dikenali model."
}
```

- The percentages use all accepted predictions as the denominator, including duplicates and abstentions. The result retains the four rows in `LABELS` order followed by UNKNOWN, even at zero. Each percentage is `100 * count / total`. Round only for display.
- The summary lists positive, neutral and negative counts in that order, including ties. It adds the vocabulary sentence only for mixed batches with unknowns. When every label is UNKNOWN, it describes vocabulary coverage alone.

## Verification

Run `python -m pytest -q tests/test_analytics.py`. The [tests](../../tests/test_analytics.py) cover the example, validation, size limits, precision, ties, vocabulary coverage, repeatability, input preservation and strict JSON serialization. A synthetic pipeline checks agreement with the prediction column, including an unseen word.

For `["UNKNOWN", "UNKNOWN"]` the summary reads “Model tidak mengenali kosakata dalam satu pun dari 2 ulasan.” All four distribution rows remain present, with 100% UNKNOWN.

The [CSV and numeric input findings](J00-AUDIT.md) apply before aggregation. See the [roadmap](ROADMAP.md) for later integration.

# J01 implementation plan · Smart Review Summary

**GO for an isolated analytics module.** This is a proposal for the next assignment. No product code or UI change is part of J00.

**Goal** — Explain what the classifier returned for one accepted batch, including how many reviews had no recognized vocabulary.

**Architecture** — Add one pure function in `reviewsense/analytics.py`, exercised by `tests/test_analytics.py`. Consume only the `prediction` column returned by [predict_reviews](../../reviewsense/model.py). Reuse [LABELS](../../reviewsense/config.py) and Python counting. No model loading, dependency changes, new configuration, Streamlit imports, package-level exports or file I/O.

**Design reference** — [Architecture](ARCHITECTURE.md) and [milestone gates](ROADMAP.md). These contract choices are engineering recommendations for design approval before implementation.

## Contract

Proposed signature `summarize_predictions(predictions: Sequence[str]) -> dict`. A caller passes `results["prediction"].tolist()`. Accept 1–5,000 exact label strings. Reject a scalar string, bytes, empty input, excess rows, nulls, non-strings, unexpected labels or mixed valid/invalid input with `ValueError` and no input echo. Never silently drop rows. The predictor already validates review text and sets UNKNOWN for zero known features. Do not infer that outcome from low scores, reclassify rows or run training deduplication.

For `["POSITIVE", "UNKNOWN", "NEUTRAL", "POSITIVE"]` the proposed output is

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

- Use all accepted predictions as the denominator, including duplicates and abstentions. A known-only percentage would hide coverage. Retain the four rows in `LABELS` order followed by UNKNOWN, even at zero. Compute `100 * count / total` and round only for display. Never adjust a category to force the rounded total to 100.
- Generate a deterministic Indonesian sentence from counts, following the example order. With zero unknowns, omit the second sentence. With all unknowns, report only that the model recognized no vocabulary in any of the N reviews. A tie needs no winner. Avoid claims about causes, satisfaction, trends or prediction certainty. Return no review text or individual scores.

## Work sequence after approval

- [ ] **Contract tests.** Create `tests/test_analytics.py` first. Assert the complete example, including summary, order and zero count. Run `python -m pytest -q tests/test_analytics.py` and confirm the intended missing-function failure.
- [ ] **Validation and counts.** Parameterize invalid cases above, plus a single label, all four outcomes, ties, repeats, missing classes, all UNKNOWN and 5,000 versus 5,001 rows. Add `reviewsense/analytics.py`. Check `known + unknown == total == sum(counts)`, UNKNOWN count equals `unknown`, and percentages sum to approximately 100 even for thirds.
- [ ] **Description and integration.** Test the zero-unknown and all-unknown sentences. Use the existing synthetic pipeline pattern from [test_model.py](../../tests/test_model.py) with familiar and unseen words. Compare counts to `prediction.value_counts()` with absent labels filled by zero. Assert the input stays unchanged, repeat calls agree, and `json.dumps(result, allow_nan=False)` succeeds.
- [ ] **Regression gate.** Run the targeted file, `python -m pytest -q`, `python -m ruff check .` and `python -m pip check`. Require all green, review the diff for the two intended paths and verify unchanged model/report hashes. Stop before J02 or UI wiring.

## Review focus

Guard against counting UNKNOWN as neutral, using a known-only denominator, silently dropping missing values, rounding inside the reducer and inventing a dominant class on ties. Existing CSV parser quirks and the phone-number validation issue are [separate adapter concerns](J00-AUDIT.md). J01 operates on already accepted predictions, so neither blocks this scope.

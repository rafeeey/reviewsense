# J02 · Phrases associated with predicted sentiment

Use [extract_keywords](../../reviewsense/keywords.py) with the fitted TF-IDF step and the original rows from [predict_reviews](../../reviewsense/model.py).

```python
from reviewsense.keywords import extract_keywords

keywords = extract_keywords(
    model.named_steps["tfidf"],
    results["review"].tolist(),
    results["prediction"].tolist(),
)
```

## Batch contract

Pass two ordered sequences of equal length, with 1–5,000 rows. The shared review validator enforces the 5,000-character limit before normalization and checks the normalized text for letters. Every label must be exactly POSITIVE, NEGATIVE, NEUTRAL or UNKNOWN. Invalid rows, including invalid text paired with UNKNOWN, reject the batch with a generic `ValueError`. Keep the columns together when sorting. Length checks cannot detect a permutation of one column.

The result has two lists, `POSITIVE` and `NEGATIVE`, with up to 10 phrases each. A missing class or a class with no qualifying terms yields an empty list. [J01](J01-READINESS.md) counts every prediction for coverage. Here UNKNOWN contributes to neither group nor comparison. NEUTRAL participates in both comparisons. Duplicate reviews remain separate observations.

## How to read a row

For each approved unigram or bigram, count a maximum of one occurrence per review. Let F be the number of reviews with the focal label, C the number with all other known labels, a the focal reviews containing this phrase, and b the comparison reviews containing it. Reviews with no approved phrases still count in F or C.

| Field | Meaning |
|---|---|
| `phrase` | Exact approved feature text |
| `support` | a, with a minimum of three within the focal group |
| `eligible` | F |
| `prevalence` | a / F as a fraction |
| `comparator_prevalence` | b / C as a fraction, or null when C is zero |
| `contrast_pp` | 100 × (a / F − b / C) percentage points, or null when C is zero |

Sort by descending contrast, descending support, then ascending phrase. With no comparator, rank by support and phrase. Use integer cross-products before division so mathematically equal contrasts tie. Preserve zero and negative contrasts. A negative value means the phrase appeared proportionally more often among other known labels.

### Synthetic example

The following output used the bundled vectorizer with deliberately assigned labels. The first four rows are positive, the next three negative, the eighth neutral and the last unknown.

```python
reviews = ["cepat cepat", "cepat", "ＣＥＰＡＴ!", "obat", "error", "error", "error", "cepat", "cepat error"]
labels = ["POSITIVE"] * 4 + ["NEGATIVE"] * 3 + ["NEUTRAL", "UNKNOWN"]
```

```json
{
  "POSITIVE": [
    {"phrase": "cepat", "support": 3, "eligible": 4, "prevalence": 0.75, "comparator_prevalence": 0.25, "contrast_pp": 50.0}
  ],
  "NEGATIVE": [
    {"phrase": "error", "support": 3, "eligible": 3, "prevalence": 1.0, "comparator_prevalence": 0.0, "contrast_pp": 100.0}
  ]
}
```

## Privacy, performance and interpretation

The module transforms known rows once and selects sparse columns by looking up only the 43 reviewed entries in `DISPLAY_TERMS`. The frozen vocabulary maps these terms to their column indices. Sparse nonzero counts measure presence independently of TF-IDF weight and token repetition. Dense intermediate counts are limited to the approved columns.

Each entire feature needs explicit approval. Two approved words do not authorize their bigram. Unapproved names, identifiers, contact-like terms and the placeholders `email`, `nomor` and `tautan` stay out of the output. The function emits no logs. Review additions for ambiguous names, identifiers and contact patterns before extending the set. Keep the same policy at downstream display boundaries.

The allowlist omits most vocabulary, including potentially relevant slang, new terms and spellings. A common domain word can have a personal meaning in context. Neither support nor vocabulary restriction guarantees anonymity. Empty lists can reflect filtering or low support. The cap can omit frequent phrases with lower contrast.

These are descriptive associations with model predictions. The classifier uses these same text features. Small comparison groups can produce large differences, and a review label applies to the entire review. The results establish neither cause, statistical significance, customer intent nor sentiment about a particular aspect.

## Verification and J03 readiness

The [keyword tests](../../tests/test_keywords.py) exercise hand-calculated statistics, equal-score ordering, validation, privacy, Unicode, a 5,000-row sparse batch and synthetic inference through the verified bundled model. Local J02 checks passed with 29 targeted tests, 63 full-suite tests, Ruff and pip check. Model, split and evaluation evidence matched the J01 merge.

J03 can reuse the fitted feature mapping and `DISPLAY_TERMS`. Its separate acceptance gate is reconstruction of the predicted-class decision score, including the signed contribution of withheld features in the remainder. See the [architecture](ARCHITECTURE.md) and [roadmap](ROADMAP.md).

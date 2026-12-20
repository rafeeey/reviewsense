# J03 · Explaining a predicted class score

Use [explain_review](../../reviewsense/explain.py) for one original review and the same trusted, checksum-verified pipeline used for inference.

```python
from reviewsense.explain import explain_review

result = explain_review(model, "Dokternya ramah tapi aplikasi sering error")
```

The [shared validator](../../reviewsense/model.py) checks the original input, including the 5,000-character limit. Invalid input raises a generic `ValueError`. Pass the original string directly. The fitted vectorizer already applies the inference preprocessor. A shallow copy isolates the vectorizer's process-local stop-word cache while sharing its fitted vocabulary and weights.

## Output and example

This synthetic review produced the following result with the bundled model.

```json
{
  "prediction": "POSITIVE",
  "available": true,
  "reason": null,
  "explanation": {
    "decision_score": 0.7134145133419693,
    "intercept": 0.24886075239793184,
    "contributions": [
      {"term": "error", "contribution": -0.3317347937250114},
      {"term": "aplikasi", "contribution": 0.04200955771273114},
      {"term": "sering error", "contribution": -0.003457195375077121}
    ],
    "remainder": 0.7577361923313949,
    "terms_withheld": true
  }
}
```

The three visible contributions sum to about −0.29318. Including the intercept and signed remainder gives 0.7134145133419694 with ordinary floating-point summation. Here the omitted features collectively raise the score more than the visible terms lower it.

| Situation | Result |
|---|---|
| Known prediction | `available=true`, null reason and a complete numeric breakdown. |
| All active features withheld | The prediction and score remain available. The visible list is empty and the remainder carries every contribution. For “Biasa saja” the model returned NEUTRAL, with 0.10601452981130982 intercept and 1.5678600087101713 remainder, totaling 1.673874538521481. |
| Zero-vector input | For “qzxvplmnbtr” the result is `{"prediction":"UNKNOWN","available":false,"reason":"no_known_vocabulary","explanation":null}`. The predictor abstains before choosing a class. |

## Calculation and privacy

1. Select the first maximum in the classifier's probability row, matching `predict_reviews`. Read the label at that index k from `classifier.classes_`. Check the class set and parameter dimensions. Display order plays no role.
2. For every active sparse column j, compute the signed product `x[j] * coef_[k, j]`. A positive contribution increases this class's decision score. A negative one decreases it. The intercept is the class's score at a zero feature vector.
3. Map only the whole features approved by [J02 DISPLAY_TERMS](../../reviewsense/keywords.py) to names. Rank by descending absolute contribution, breaking ties alphabetically. Display at most 10. Single-review explanations use no batch support threshold.
4. Sum the actual signed products for suppressed and excess features into `remainder`. Set `terms_withheld` whenever either kind was omitted, even if they cancel. Return only the aggregate for those features. The function does not log reviews or terms.
5. Compare `intercept + sum(displayed contributions) + remainder` with `decision_function(row)[0, k]` using absolute tolerance 1e-8 and relative tolerance zero. Reject a nonfinite score or a reconstruction mismatch with a generic error.

These quantities explain a single class logit. Multiclass probabilities also depend on competing scores. Individual contributions cannot establish word sentiment, calibrated confidence, causal effects or customer intent. Correlated and overlapping features can share evidence. In this example, “error” also occurs in “sering error”. Withholding can hide most or all of the evidence. An allowlist limits vocabulary exposure but cannot guarantee anonymity. The [existing classifier limitations](../MODEL_CARD.md), including weak neutral precision, still apply.

## Verification and J04 readiness

Local checks passed with 24 targeted tests, 87 full-suite tests, Ruff and pip check. The [tests](../../tests/test_explain.py) cover hand-calculated products, shuffled class order, signs, ties, cancellation, truncation, privacy, abstention, sparse processing, strict JSON, parity and model preservation. A separate local check compared 205 synthetic reviews with the shipped pipeline, including five fixed cases and 200 generated reviews (seed 303). All predictions matched. Of 204 scored inputs, 193 had hidden or truncated terms. The maximum absolute reconstruction error was 1.7763568394002505e-15. One input abstained. This checks arithmetic and inference parity, without estimating predictive accuracy.

The [J04 workbook plan](ROADMAP.md) can proceed using J01 summaries and J02 keyword groups. Explanations are optional. If included later, preserve the display policy, withheld flag, signed remainder and abstention state. Never export the coefficient table or hidden vocabulary.

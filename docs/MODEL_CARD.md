# ReviewSense v1 model card

## Use and training

Educational portfolio and exploratory analysis of Indonesian telemedicine reviews.
Input: review text. Output: NEGATIVE, NEUTRAL, POSITIVE; the app abstains as UNKNOWN
when all input vocabulary is unseen. This is not a validated production classifier.

TF-IDF word unigrams/bigrams, min_df=2, max_features=50000, sublinear TF.
Logistic Regression C=1, class_weight=balanced, max_iter=1000. Parameters fixed
before holdout evaluation; no search/tuning. The pipeline is fit only on 14,406
training rows, and uses the same cleaning at training and inference time.

See DATASET.md for attribution and curation; models/metadata.json for versions
and hashes. Dataset and derived-model attribution is retained under CC BY 4.0.
The surrounding project code is MIT licensed.

## Results and error analysis

Held-out sample: 3,602 reviews. Macro-F1 0.7313, accuracy 0.8909, weighted-F1 0.8988.
Majority baseline: macro-F1 0.2820, accuracy 0.7329.
Per-class F1: negative 0.8586, neutral 0.4000, positive 0.9354.
These metrics evaluate the base classifier before the app's UNKNOWN-vocabulary abstention.

| Actual / predicted | Negative | Neutral | Positive |
|---|---:|---:|---:|
| Negative | 759 | 38 | 39 |
| Neutral | 26 | 69 | 31 |
| Positive | 147 | 112 | 2,381 |

Neutral predictions include 150 non-neutral reviews out of 219 predictions,
explaining low precision (0.315). There are 147 positive-to-negative errors.
These findings describe the frozen evaluation; they were not used to tune v1.

## Limitations

No confidence intervals, external validation, probability calibration, demographic
fairness assessment, or temporal validation. Class weighting affects predict_proba;
scores are not verified likelihoods in a deployment population. The UI's 0.6
low-score prompt is a display heuristic, not an optimized decision rule.

Unknown-vocabulary abstention cannot catch all irrelevant input. Sarcasm,
mixed sentiment, ambiguous neutral labels, and code-switching remain difficult.
Normalized-text overlap is zero, but semantic duplicates may remain. Removing
conflicting labels makes evaluation less ambiguous than uncurated real-world input.

## Privacy and operations

Uploaded reviews are processed on the application server in memory; the code does
not intentionally persist uploads/predictions. Hosting infrastructure may have its
own logging policies. Avoid sensitive medical/personal text. Load only the trusted,
bundled joblib artifact, whose checksum is verified at startup, never an uploaded model.

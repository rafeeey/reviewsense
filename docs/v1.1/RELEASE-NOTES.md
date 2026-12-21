# ReviewSense v1.1.0

Analyze an Indonesian app review, inspect the words that influenced the
prediction, or upload a CSV to see patterns across many reviews.

## What's new

- The React workspace serves six Indonesian-language views from the same
  origin as the FastAPI backend. It supports mobile screens and dark mode.
- Single-review explanations show signed TF-IDF contributions to the
  classifier's decision. Scores are uncalibrated and can be wrong.
- Batch summaries count all reviews, including UNKNOWN. Keyword tables show
  how often a phrase appears within each sentiment group.
- Download predictions as CSV or a five-sheet Excel workbook. Both formats
  include original review text. Use synthetic or de-identified input and
  keep exported files private.
- The model and its historical evaluation are unchanged. No retraining is
  required to run the new interface.

## Try it

Open the [public demo](https://reviewsense-production-7999f062.up.railway.app/).
The trial service may sleep or pause during migration to Free.

Use the [sample CSV](https://github.com/rafeeey/reviewsense/blob/main/examples/reviews.csv)
or enter `Aplikasi sangat membantu` for a single explanation. CSV uploads
require UTF-8 and a `review` column. The limits are 5 MiB, 5,000 reviews and
5,000 characters per review. One analysis runs at a time.

See the [deployment guide](https://github.com/rafeeey/reviewsense/blob/main/docs/DEPLOYMENT.md)
for container instructions and the [Streamlit fallback](https://rafeey7-reviewsense.streamlit.app/)
for the previous interface.

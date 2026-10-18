# Dataset provenance

- Title: A Weighted Sentiment Dataset for Indonesian Telemedicine Text Classification
- Authors: Fakhri Wahid Athallah; Ihya Choerul Ulumudin; Rhio Sutoyo; Esther Widhi Andangsari
- Source: https://data.mendeley.com/datasets/rmmmf2dp8d/2
- DOI: https://doi.org/10.17632/rmmmf2dp8d.2
- Version: 2, published 22 June 2026; retrieved 18 October 2026
- License: CC BY 4.0, https://creativecommons.org/licenses/by/4.0/
- File: WeightedSentimentTelemedicineDataset.csv (2,851,774 bytes)
- SHA-256: `0683edcdd9ce0263cb01efc4fc76703f89f245b23bd5bc0990ede0b14f248155`

The publisher describes annotation by two human annotators. Observed columns:
platform, app_name, rating, review, sentiment, weight. Labels: NEGATIVE, NEUTRAL,
POSITIVE. Text contains Indonesian and mixed language. Some app_name values
contain replacement characters; app_name is not used as a feature.

## Changes by ReviewSense

1. Keep review and sentiment for modeling; source_row is a zero-based CSV row index excluding the header.
2. Normalize Unicode (NFKC), HTML entities, case, and whitespace. Replace URL,
   common email, and phone-like patterns. This is best-effort pattern handling,
   not comprehensive anonymization. Retain negation; no stemming or stopword removal.
3. Form a duplicate key by removing punctuation and collapsing whitespace.
4. Drop texts without letters and missing text: 79 rows, including 52 missing.
5. Remove all rows in groups with conflicting labels: 43 groups, 242 rows.
6. Keep the first row per remaining duplicate key: remove 1,351 rows.
7. Stratified 80/20 split with seed 42 after curation: 18,008 rows remain.

Reconstruct the split using reports/split_manifest.csv; text_sha256 hashes the
normalized duplicate key. Raw/processed text stays local. The checked-in model
and metrics are derived from these transformed data. No author endorsement is implied.

"""The same text transformation is used during fitting and inference."""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from reviewsense.config import SEED
from reviewsense.data import clean_text, duplicate_key


def build_pipeline():
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    preprocessor=clean_text,
                    lowercase=False,
                    ngram_range=(1, 2),
                    min_df=2,
                    max_df=1.0,
                    max_features=50000,
                    sublinear_tf=True,
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    C=1.0,
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=SEED,
                ),
            ),
        ]
    )


def validate_reviews(values):
    """Apply the same review and batch bounds to prediction and keyword analysis."""
    if not values:
        raise ValueError("Masukkan minimal satu ulasan.")
    if len(values) > 5000:
        raise ValueError("Maksimal 5.000 ulasan per proses.")
    for text in values:
        if isinstance(text, str) and len(text) > 5000:
            raise ValueError("Maksimal 5.000 karakter per ulasan.")
        if not isinstance(text, str) or not any(c.isalpha() for c in duplicate_key(text)):
            raise ValueError("Setiap ulasan harus berisi teks dengan huruf, bukan kosong/angka saja.")


def predict_reviews(model, texts):
    """Return predictions without silently turning missing input into 'nan'."""
    values = list(texts)
    validate_reviews(values)
    probabilities = model.predict_proba(values)
    classes = model.classes_
    output = pd.DataFrame(
        {
            "review": values,
            "prediction": classes[np.argmax(probabilities, axis=1)],
            "model_score": probabilities.max(axis=1),
        }
    )
    for index, label in enumerate(classes):
        output[f"score_{label.lower()}"] = probabilities[:, index]
    known = model.named_steps["tfidf"].transform(values).getnnz(axis=1) > 0
    output["has_known_vocabulary"] = known
    output.loc[~known, "prediction"] = "UNKNOWN"
    output.loc[~known, ["model_score"] + [f"score_{label.lower()}" for label in classes]] = np.nan
    return output


def csv_for_download(frame):
    """Escape spreadsheet formulas in uploaded text before a CSV download."""
    safe = frame.copy()
    for column in safe.select_dtypes(include=["object", "string"]).columns:
        safe[column] = safe[column].map(
            lambda value: (
                "'" + value
                if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@"))
                else value
            )
        )
    return safe.to_csv(index=False).encode("utf-8-sig")

"""Verify the approved local artifacts before exposing them to the API."""

import json
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_is_fitted

from reviewsense import __version__
from reviewsense.config import LABELS, MODEL_FILE, REPORTS

MODEL_SHA = "c3340f807b0eae12f466448e66639350eb0c15a2ca5be26ba8a7c2b1eca092cd"
METRICS_SHA = "1b9c9c5cc190fdca5a987c83669d45e0f6e7cff120cc3070d5ee5b32d6f163b7"


def load_verified() -> tuple[Pipeline, dict]:
    """Load the pinned model and return the public subset of its verified evaluation."""
    model_bytes = MODEL_FILE.read_bytes()
    if sha256(model_bytes).hexdigest() != MODEL_SHA:
        raise ValueError("Unapproved model digest")

    metrics_bytes = (REPORTS / "metrics.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(metrics_bytes).hexdigest() != METRICS_SHA:
        raise ValueError("Unapproved metrics digest")
    report = json.loads(metrics_bytes)
    metadata = json.loads(MODEL_FILE.with_name("metadata.json").read_bytes())
    metadata_fields = ("model_sha256", "versions", "python", "dataset", "training")
    if report["model_sha256"] != MODEL_SHA or metadata != {field: report[field] for field in metadata_fields}:
        raise ValueError("Model metadata does not match the approved report")
    if report["labels"] != LABELS:
        raise ValueError("Metrics class order does not match serving labels")

    for package in ("numpy", "scipy", "scikit-learn", "joblib", "pandas"):
        if version(package) != report["versions"][package]:
            raise ValueError(f"Incompatible serving version for {package}")

    model = joblib.load(BytesIO(model_bytes))
    _verify_pipeline(model)

    model_metrics = report["model"]
    per_class = {}
    for label in LABELS:
        scores = model_metrics["classification_report"][label]
        per_class[label] = {
            "precision": scores["precision"],
            "recall": scores["recall"],
            "f1": scores["f1-score"],
            "support": int(scores["support"]),
        }
    aggregate_fields = ("accuracy", "macro_f1", "weighted_f1")
    return model, {
        "model_sha256": MODEL_SHA,
        "package_version": __version__,
        "labels": report["labels"],
        "evaluated_at_utc": report["created_at_utc"],
        "train_rows": report["split"]["train_rows"],
        "test_rows": report["split"]["test_rows"],
        **{field: model_metrics[field] for field in aggregate_fields},
        "per_class": per_class,
        "confusion_matrix": model_metrics["confusion_matrix"],
        "majority": {field: report["baseline"][field] for field in aggregate_fields},
        "abstention_applied": False,
    }


def _verify_pipeline(model):
    if not isinstance(model, Pipeline) or tuple(model.named_steps) != ("tfidf", "classifier"):
        raise ValueError("Unexpected model contract")
    vectorizer = model.named_steps["tfidf"]
    classifier = model.named_steps["classifier"]
    if not isinstance(vectorizer, TfidfVectorizer) or not isinstance(classifier, LogisticRegression):
        raise ValueError("Unexpected model contract")
    check_is_fitted(vectorizer, ("vocabulary_", "idf_"))
    check_is_fitted(classifier, ("classes_", "coef_", "intercept_", "n_features_in_"))
    if list(classifier.classes_) != LABELS:
        raise ValueError("Model class order does not match serving labels")

    features = len(vectorizer.vocabulary_)
    if (
        features == 0
        or vectorizer.idf_.shape != (features,)
        or classifier.n_features_in_ != features
        or classifier.coef_.shape != (len(LABELS), features)
        or classifier.intercept_.shape != (len(LABELS),)
        or not all(
            np.isfinite(array).all() for array in (vectorizer.idf_, classifier.coef_, classifier.intercept_)
        )
    ):
        raise ValueError("Unexpected fitted model contract")

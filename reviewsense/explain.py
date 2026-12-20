"""Sparse contributions to the predicted class's logistic regression score."""

import math
from copy import copy

import numpy as np

from reviewsense.config import LABELS
from reviewsense.keywords import DISPLAY_TERMS
from reviewsense.model import validate_reviews

MAX_TERMS = 10
SCORE_TOLERANCE = 1e-8


def explain_review(model, review: str) -> dict:
    """Explain the selected logit using only display-approved active features."""
    validate_reviews([review])
    # Transform updates a process-local stop-word cache on a newly loaded vectorizer.
    vectorizer = copy(model.named_steps["tfidf"])
    row = vectorizer.transform([review])
    if row.nnz == 0:
        return {
            "prediction": "UNKNOWN",
            "available": False,
            "reason": "no_known_vocabulary",
            "explanation": None,
        }

    classifier = model.named_steps["classifier"]
    classes = classifier.classes_
    if (
        len(classes) != len(LABELS)
        or set(classes) != set(LABELS)
        or classifier.coef_.shape != (len(classes), row.shape[1])
        or classifier.intercept_.shape != (len(classes),)
    ):
        raise ValueError("Model tidak sesuai dengan kontrak klasifikasi.")

    scores = classifier.decision_function(row)[0]
    if not np.isfinite(scores).all():
        raise ValueError("Skor model tidak valid.")
    # Match predict_reviews, including its first-maximum rule for probability ties.
    k = int(np.argmax(classifier.predict_proba(row)[0]))
    score = float(scores[k])
    intercept = float(classifier.intercept_[k])
    vocabulary = vectorizer.vocabulary_
    approved = {vocabulary[term]: term for term in DISPLAY_TERMS if term in vocabulary}
    visible = []
    omitted = []
    for index, value in zip(row.indices, row.data, strict=True):
        contribution = float(value * classifier.coef_[k, index])
        if index in approved:
            visible.append({"term": approved[index], "contribution": contribution})
        else:
            omitted.append(contribution)

    visible.sort(key=lambda item: (-abs(item["contribution"]), item["term"]))
    omitted.extend(item["contribution"] for item in visible[MAX_TERMS:])
    visible = visible[:MAX_TERMS]
    remainder = math.fsum(omitted)
    reconstructed = intercept + math.fsum(item["contribution"] for item in visible) + remainder
    if not math.isclose(reconstructed, score, rel_tol=0.0, abs_tol=SCORE_TOLERANCE):
        raise ValueError("Rekonstruksi skor model tidak sesuai.")

    return {
        "prediction": str(classes[k]),
        "available": True,
        "reason": None,
        "explanation": {
            "decision_score": score,
            "intercept": intercept,
            "contributions": visible,
            "remainder": remainder,
            "terms_withheld": bool(omitted),
        },
    }

import json
import logging
import math
import pickle

import joblib
import numpy as np
import pytest
from scipy.sparse import csr_matrix

from reviewsense.config import MODEL_FILE
from reviewsense.data import sha256_file
from reviewsense.explain import explain_review
from reviewsense.keywords import DISPLAY_TERMS
from reviewsense.model import build_pipeline, predict_reviews


@pytest.fixture
def model():
    # Equal document frequencies and no fitted bigrams give each of four active words weight 1/2.
    words = "aplikasi cepat login nadia biaya dokter error gagal harga konsultasi layanan obat resep".split()
    pipeline = build_pipeline()
    pipeline.fit(words * 3, [label for label in ("NEGATIVE", "NEUTRAL", "POSITIVE") for _ in words])
    classifier = pipeline["classifier"]
    classifier.classes_ = np.array(["NEUTRAL", "POSITIVE", "NEGATIVE"])
    classifier.coef_.fill(0)
    classifier.intercept_[:] = [0, 2, -1]
    for term, weight in {"aplikasi": -2, "cepat": 2, "login": -1, "nadia": -0.5}.items():
        classifier.coef_[1, pipeline["tfidf"].vocabulary_[term]] = weight
    return pipeline


def reconstructed(details):
    return (
        details["intercept"]
        + sum(row["contribution"] for row in details["contributions"])
        + details["remainder"]
    )


def test_signed_contributions_use_predicted_class_and_feature_indices(model):
    result = explain_review(model, "cepat aplikasi login nadia")
    assert result == {
        "prediction": "POSITIVE",
        "available": True,
        "reason": None,
        "explanation": {
            "decision_score": 1.25,
            "intercept": 2.0,
            "contributions": [
                {"term": "aplikasi", "contribution": -1.0},
                {"term": "cepat", "contribution": 1.0},
                {"term": "login", "contribution": -0.5},
            ],
            "remainder": -0.25,
            "terms_withheld": True,
        },
    }


def test_top_ten_preserve_signed_tail_and_suppressed_features(model):
    words = "aplikasi biaya cepat dokter error gagal harga konsultasi layanan login obat resep nadia".split()
    weights = [12, -11, 10, -9, 8, -7, 6, -5, 4, -3, 2, -1, -2]
    for term, weight in zip(words, weights, strict=True):
        model["classifier"].coef_[1, model["tfidf"].vocabulary_[term]] = weight
    review = " ".join(reversed(words))
    details = explain_review(model, review)["explanation"]
    assert [row["term"] for row in details["contributions"]] == words[:10]
    assert details["remainder"] == pytest.approx(-1 / math.sqrt(13))
    assert details["terms_withheld"] is True
    assert reconstructed(details) == pytest.approx(model.decision_function([review])[0, 1], abs=1e-8, rel=0)


def test_wholly_suppressed_known_review_still_has_a_score(model):
    result = explain_review(model, "nadia")
    assert result["prediction"] == "POSITIVE"
    assert result["available"] is True
    assert result["explanation"] == {
        "decision_score": 1.5,
        "intercept": 2.0,
        "contributions": [],
        "remainder": -0.5,
        "terms_withheld": True,
    }


def test_truncation_alone_marks_withheld_even_when_tail_cancels(model):
    words = "aplikasi biaya cepat dokter error gagal harga konsultasi layanan login obat resep".split()
    classifier = model["classifier"]
    classifier.coef_[1, :] = 2
    classifier.coef_[1, model["tfidf"].vocabulary_["obat"]] = -1
    classifier.coef_[1, model["tfidf"].vocabulary_["resep"]] = 1
    details = explain_review(model, " ".join(words))["explanation"]
    assert [row["term"] for row in details["contributions"]] == words[:10]
    assert details["terms_withheld"] is True
    assert details["remainder"] == 0


def test_ambiguous_class_mapping_fails_closed(model):
    model["classifier"].classes_[1] = "NEUTRAL"
    with pytest.raises(ValueError):
        explain_review(model, "cepat")


def test_nested_entity_uses_original_input_once(model):
    review = "&amp;#99;epat"
    assert predict_reviews(model, [review]).iloc[0]["prediction"] == "UNKNOWN"
    assert explain_review(model, review)["prediction"] == "UNKNOWN"
    assert explain_review(model, "&#99;epat")["prediction"] == "POSITIVE"


def test_privacy_applies_to_entire_features_validation_and_logs(caplog, capsys):
    text = "Nadia ID994455 081234567890 nama@example.org https://example.org dokter obat"
    pipeline = build_pipeline()
    pipeline.fit([text, "login", "cepat"] * 2, ["NEGATIVE", "NEUTRAL", "POSITIVE"] * 2)
    assert {"dokter obat", "nadia", "id994455", "nomor", "tautan", "email"} <= pipeline[
        "tfidf"
    ].vocabulary_.keys()
    with caplog.at_level(logging.DEBUG):
        result = explain_review(pipeline, text)
        with pytest.raises(ValueError) as error:
            explain_review(pipeline, text * 100)
    details = result["explanation"]
    assert {row["term"] for row in details["contributions"]} == {"dokter", "obat"}
    assert details["terms_withheld"] is True
    assert reconstructed(details) == pytest.approx(details["decision_score"], rel=0, abs=1e-8)
    output = (json.dumps(result, allow_nan=False) + str(error.value)).lower()
    for token in ("nadia", "id994455", "081234", "example.org", "dokter obat", "nomor", "tautan", "email"):
        assert token not in output
    assert not caplog.records
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize("review", ["zzyyxx", "a"])
def test_zero_vector_abstains_even_with_nonzero_intercept(model, review):
    assert explain_review(model, review) == {
        "prediction": "UNKNOWN",
        "available": False,
        "reason": "no_known_vocabulary",
        "explanation": None,
    }


@pytest.mark.parametrize("invalid", [None, 12, [], ["cepat"], b"login", "", "  ", "123", "a" * 5001])
def test_invalid_review_uses_inference_validation(model, invalid):
    with pytest.raises(ValueError):
        explain_review(model, invalid)


def test_sparse_single_feature_needs_no_group_support(model, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected dense feature conversion")

    monkeypatch.setattr(csr_matrix, "toarray", forbidden)
    monkeypatch.setattr(csr_matrix, "todense", forbidden)
    details = explain_review(model, "cepat")["explanation"]
    assert details["contributions"] == [{"term": "cepat", "contribution": 2.0}]
    assert details["remainder"] == 0.0
    assert details["terms_withheld"] is False


def test_reconstruction_mismatch_fails_closed(model, monkeypatch):
    classifier = model["classifier"]
    original = classifier.decision_function
    monkeypatch.setattr(classifier, "decision_function", lambda x: original(x) + 0.001)
    with pytest.raises(ValueError):
        explain_review(model, "cepat")


@pytest.mark.parametrize("value", [np.inf, -np.inf, np.nan])
def test_nonfinite_scores_rejected(model, value):
    model["classifier"].intercept_[1] = value
    with pytest.raises(ValueError):
        explain_review(model, "cepat")


def test_bundled_inference_parity_and_no_model_mutation():
    metadata = json.loads(MODEL_FILE.with_name("metadata.json").read_text(encoding="utf-8"))
    assert sha256_file(MODEL_FILE) == metadata["model_sha256"]
    pipeline = joblib.load(MODEL_FILE)
    reviews = [
        "Aplikasi sangat membantu dan mudah digunakan",
        "Biasa saja",
        "Tidak bisa login setelah update",
        "Dokternya ramah tapi aplikasi sering error",
        "ＡＰＬＩＫＡＳＩ &amp;lt;cepat&amp;gt;",
        "qzxvplmnbtr",
    ]
    original = reviews.copy()
    before = pickle.dumps(pipeline)
    results = [explain_review(pipeline, review) for review in reviews]
    assert pickle.dumps(pipeline) == before
    assert reviews == original
    assert json.loads(json.dumps(results, allow_nan=False)) == results
    predictions = predict_reviews(pipeline, reviews)
    assert {result["prediction"] for result in results} == {"NEGATIVE", "NEUTRAL", "POSITIVE", "UNKNOWN"}
    for review, result, row in zip(reviews, results, predictions.itertuples(), strict=True):
        assert result["prediction"] == row.prediction
        assert result == explain_review(pipeline, review)
        if row.prediction == "UNKNOWN":
            assert result["explanation"] is None
            continue
        k = list(pipeline["classifier"].classes_).index(row.prediction)
        details = result["explanation"]
        expected = pipeline.decision_function([review])[0, k]
        assert details["decision_score"] == pytest.approx(expected, abs=1e-8, rel=0)
        assert reconstructed(details) == pytest.approx(expected, abs=1e-8, rel=0)
        assert all(item["term"] in DISPLAY_TERMS for item in details["contributions"])
    assert predict_reviews(pipeline, reviews).equals(predictions)

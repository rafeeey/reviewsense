import json
import logging

import joblib
import pytest
from scipy.sparse import csr_matrix

from reviewsense.config import MODEL_FILE
from reviewsense.data import sha256_file
from reviewsense.keywords import extract_keywords
from reviewsense.model import build_pipeline, predict_reviews


@pytest.fixture
def vectorizer():
    return build_pipeline()["tfidf"].fit(
        ["aplikasi cepat", "sering error", "sangat membantu", "layanan lambat", "dokter obat", "login"] * 2
    )


def test_document_support_and_known_comparator_include_neutral(vectorizer):
    reviews = [
        "cepat cepat",
        "cepat",
        "ＣＥＰＡＴ!",
        "obat",
        "error",
        "error",
        "error",
        "cepat",
        "cepat error",
    ]
    labels = ["POSITIVE"] * 4 + ["NEGATIVE"] * 3 + ["NEUTRAL", "UNKNOWN"]
    original = reviews.copy(), labels.copy()
    result = extract_keywords(vectorizer, reviews, labels)

    assert result == {
        "POSITIVE": [
            {
                "phrase": "cepat",
                "support": 3,
                "eligible": 4,
                "prevalence": 0.75,
                "comparator_prevalence": 0.25,
                "contrast_pp": 50.0,
            }
        ],
        "NEGATIVE": [
            {
                "phrase": "error",
                "support": 3,
                "eligible": 3,
                "prevalence": 1.0,
                "comparator_prevalence": 0.0,
                "contrast_pp": 100.0,
            }
        ],
    }
    assert (reviews, labels) == original
    assert json.loads(json.dumps(result, allow_nan=False)) == result
    assert extract_keywords(vectorizer, reviews[::-1], labels[::-1]) == result


def test_no_comparator_preserves_frequency_and_sorts_ties(vectorizer):
    reviews = ["SANGAT membantu 😊", "sangat membantu", "sangat membantu!", "membantu", "obat obat", "obat"]
    result = extract_keywords(vectorizer, reviews, ["POSITIVE"] * 6)
    assert result["NEGATIVE"] == []
    rows = result["POSITIVE"]
    assert [(row["phrase"], row["support"]) for row in rows] == [("membantu", 4), ("sangat membantu", 3)]
    assert rows[0]["prevalence"] == 4 / 6
    assert all(row["contrast_pp"] is None and row["comparator_prevalence"] is None for row in rows)
    json.dumps(result, allow_nan=False)


def test_equal_contrasts_use_support_then_phrase_and_retain_negative_contrast(vectorizer):
    focal = ["obat cepat dokter login"] * 4 + ["obat"]
    others = ["obat cepat dokter login", "obat login", "login", "login", "login"]
    rows = extract_keywords(vectorizer, focal + others, ["POSITIVE"] * 5 + ["NEUTRAL"] * 5)["POSITIVE"]
    assert [(row["phrase"], row["contrast_pp"]) for row in rows] == [
        ("obat", 60.0),
        ("cepat", 60.0),
        ("dokter", 60.0),
        ("login", -20.0),
    ]


def test_contrast_precedes_support_and_counts_known_rows_without_display_terms(vectorizer):
    reviews = ["cepat obat"] * 3 + ["obat"] + ["obat"] * 3 + ["qzxvplmnbtr"]
    rows = extract_keywords(vectorizer, reviews, ["NEGATIVE"] * 4 + ["NEUTRAL"] * 4)["NEGATIVE"]
    assert [(row["phrase"], row["contrast_pp"]) for row in rows] == [("cepat", 75.0), ("obat", 25.0)]


def test_equal_prevalence_is_zero_and_support_is_per_class(vectorizer):
    reviews = ["aplikasi obat"] * 2 + ["aplikasi"] + ["aplikasi obat"] * 2 + ["aplikasi"]
    result = extract_keywords(vectorizer, reviews, ["NEGATIVE"] * 3 + ["POSITIVE"] * 3)
    for rows in result.values():
        assert [(row["phrase"], row["contrast_pp"]) for row in rows] == [("aplikasi", 0.0)]


def test_fitted_vocabulary_without_approved_terms_stays_private():
    tfidf = build_pipeline()["tfidf"].fit(["nadia kode123"] * 2)
    result = extract_keywords(tfidf, ["nadia kode123"] * 3, ["POSITIVE"] * 3)
    assert result == {"POSITIVE": [], "NEGATIVE": []}


@pytest.mark.parametrize("label", ["POSITIVE", "UNKNOWN", "NEUTRAL"])
def test_unseen_or_no_focal_rows_return_empty_groups(vectorizer, label):
    reviews = ["qzxvplmnbtr" if label == "POSITIVE" else "cepat"] * 3
    assert extract_keywords(vectorizer, reviews, [label] * 3) == {"POSITIVE": [], "NEGATIVE": []}


def test_only_reviewed_whole_terms_reach_output_and_logs_are_silent(caplog, capsys):
    sensitive = (
        "Nadia Bagus ID994455 081234567890 nama@example.org https://example.org "
        "@kontak <script>contoh</script> dokter obat"
    )
    tfidf = build_pipeline()["tfidf"].fit([sensitive, "biaya konsultasi"] * 2)
    assert {
        "nadia",
        "bagus",
        "id994455",
        "tautan",
        "email",
        "nomor",
        "dokter obat",
    } <= tfidf.vocabulary_.keys()
    with caplog.at_level(logging.DEBUG):
        result = extract_keywords(tfidf, [sensitive] * 3, ["NEGATIVE"] * 3)
        with pytest.raises(ValueError) as error:
            extract_keywords(tfidf, [sensitive], ["Nadia"])
    assert [row["phrase"] for row in result["NEGATIVE"]] == ["dokter", "obat"]
    assert result["POSITIVE"] == []
    text = json.dumps(result, allow_nan=False).lower() + str(error.value).lower()
    for fragment in (
        "nadia",
        "bagus",
        "id994455",
        "081234",
        "example",
        "kontak",
        "script",
        "tautan",
        "email",
        "nomor",
        "dokter obat",
        "biaya",
    ):
        assert fragment not in text
    assert not caplog.records
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    "reviews, labels",
    [
        ([], []),
        (None, []),
        ("abc", ["POSITIVE"] * 3),
        (["obat"], "POSITIVE"),
        (["obat"], []),
        (["obat"], ["POSITIVE", "NEGATIVE"]),
        (["obat", "obat"], ["POSITIVE"]),
        ([None], ["UNKNOWN"]),
        ([" "], ["POSITIVE"]),
        (["123"], ["UNKNOWN"]),
        (["obat"], [None]),
        (["obat"], [[]]),
        (["obat"], ["positive"]),
        (["obat", "obat"], ["UNKNOWN", "OTHER"]),
        (["a" * 5001], ["NEUTRAL"]),
        (["obat"] * 5001, ["POSITIVE"] * 5001),
    ],
)
def test_invalid_or_misaligned_batches_fail_atomically(vectorizer, reviews, labels):
    with pytest.raises(ValueError):
        extract_keywords(vectorizer, reviews, labels)


def test_oversized_review_is_rejected_before_normalization(vectorizer, monkeypatch):
    def unexpected_normalization(text):
        pytest.fail("Oversized review reached text normalization")

    monkeypatch.setattr("reviewsense.model.duplicate_key", unexpected_normalization)
    with pytest.raises(ValueError):
        extract_keywords(vectorizer, ["a" * 5001], ["POSITIVE"])


def test_limits_and_sparse_transform(monkeypatch):
    terms = "aplikasi layanan dokter obat konsultasi resep pembayaran pengiriman biaya harga login update"
    tfidf = build_pipeline()["tfidf"].fit([terms] * 2)
    original_transform = tfidf.transform
    calls = []

    def transform(texts):
        calls.append(len(texts))
        return original_transform(texts)

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected fit or dense conversion")

    monkeypatch.setattr(tfidf, "transform", transform)
    for method in ("fit", "fit_transform"):
        monkeypatch.setattr(tfidf, method, forbidden)
    for method in ("toarray", "todense"):
        monkeypatch.setattr(csr_matrix, method, forbidden)

    result = extract_keywords(tfidf, [terms] * 4999 + ["obat"], ["POSITIVE"] * 4999 + ["UNKNOWN"])
    assert calls == [4999]
    assert [row["phrase"] for row in result["POSITIVE"]] == sorted(terms.split())[:10]
    assert all(row["support"] == row["eligible"] == 4999 for row in result["POSITIVE"])
    assert extract_keywords(tfidf, ["a" * 5000], ["NEGATIVE"])["NEGATIVE"] == []


def test_bundled_vectorizer_and_prediction_alignment():
    metadata = json.loads(MODEL_FILE.with_name("metadata.json").read_text(encoding="utf-8"))
    assert sha256_file(MODEL_FILE) == metadata["model_sha256"]
    model = joblib.load(MODEL_FILE)
    reviews = ["Aplikasi sangat membantu dan mudah digunakan"] * 3 + ["qzxvplmnbtr"]
    batch = predict_reviews(model, reviews)
    result = extract_keywords(model["tfidf"], batch["review"].tolist(), batch["prediction"].tolist())
    assert batch["prediction"].tolist() == ["POSITIVE"] * 3 + ["UNKNOWN"]
    assert "sangat membantu" in [row["phrase"] for row in result["POSITIVE"]]
    assert all(row["support"] == 3 for row in result["POSITIVE"])

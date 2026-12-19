import json

import pytest

from reviewsense.analytics import summarize_predictions
from reviewsense.model import build_pipeline, predict_reviews


def test_summary_counts_repeats_and_includes_unknown_in_denominator():
    predictions = ["POSITIVE", "UNKNOWN", "NEUTRAL", "POSITIVE"]
    original = predictions.copy()
    result = summarize_predictions(predictions)

    assert result == {
        "total": 4,
        "known": 3,
        "unknown": 1,
        "distribution": [
            {"label": "NEGATIVE", "count": 0, "percentage": 0.0},
            {"label": "NEUTRAL", "count": 1, "percentage": 25.0},
            {"label": "POSITIVE", "count": 2, "percentage": 50.0},
            {"label": "UNKNOWN", "count": 1, "percentage": 25.0},
        ],
        "summary": "2 dari 4 ulasan diprediksi positif, 1 netral, dan 0 negatif. "
        "Kosakata 1 ulasan tidak dikenali model.",
    }
    assert predictions == original
    assert summarize_predictions(predictions) == result
    assert json.loads(json.dumps(result, allow_nan=False)) == result


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        42,
        "POSITIVE",
        b"NEGATIVE",
        [],
        {"NEUTRAL": 1},
        [None],
        [1],
        [[]],
        ["positive"],
        ["NEUTRAL "],
        ["UNKNOWN", "private text"],
        ["POSITIVE"] * 5001,
    ],
)
def test_invalid_batches_raise_without_echoing_input(invalid):
    with pytest.raises(ValueError) as error:
        summarize_predictions(invalid)
    assert "private text" not in str(error.value)


def test_three_way_tie_keeps_full_precision_and_names_no_winner():
    result = summarize_predictions(("NEUTRAL", "NEGATIVE", "POSITIVE"))
    assert result["summary"] == "1 dari 3 ulasan diprediksi positif, 1 netral, dan 1 negatif."
    assert [row["percentage"] for row in result["distribution"]] == [100 / 3, 100 / 3, 100 / 3, 0.0]


def test_all_unknown_reports_only_vocabulary_coverage():
    result = summarize_predictions(["UNKNOWN", "UNKNOWN"])
    assert result["summary"] == "Model tidak mengenali kosakata dalam satu pun dari 2 ulasan."
    assert result["known"] == 0
    assert result["unknown"] == result["total"] == 2
    assert [row["percentage"] for row in result["distribution"]] == [0, 0, 0, 100]


@pytest.mark.parametrize("size", [1, 5000])
def test_batch_size_boundaries(size):
    result = summarize_predictions(["NEGATIVE"] * size)
    assert result["known"] == result["total"] == size
    assert result["unknown"] == 0
    assert result["distribution"][0] == {"label": "NEGATIVE", "count": size, "percentage": 100.0}


def test_all_outcomes_reconcile():
    result = summarize_predictions(["UNKNOWN", "POSITIVE", "NEGATIVE", "NEUTRAL", "NEGATIVE", "UNKNOWN"])
    rows = result["distribution"]
    assert [row["count"] for row in rows] == [2, 1, 1, 2]
    assert result["known"] + result["unknown"] == result["total"] == sum(row["count"] for row in rows)
    assert result["unknown"] == rows[-1]["count"]
    assert sum(row["percentage"] for row in rows) == pytest.approx(100)


def test_summary_matches_predict_reviews_with_unseen_vocabulary():
    model = build_pipeline()
    model.fit(["bagus", "biasa", "buruk"] * 2, ["POSITIVE", "NEUTRAL", "NEGATIVE"] * 2)
    predictions = predict_reviews(model, ["bagus", "unikditest", "bagus"])["prediction"]
    result = summarize_predictions(predictions.tolist())

    assert result["unknown"] == 1
    expected = predictions.value_counts().reindex(
        ["NEGATIVE", "NEUTRAL", "POSITIVE", "UNKNOWN"], fill_value=0
    )
    assert [row["count"] for row in result["distribution"]] == expected.tolist()

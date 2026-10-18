import joblib
import pandas as pd
import pytest

from reviewsense.model import build_pipeline, csv_for_download, predict_reviews


@pytest.fixture
def model():
    pipeline = build_pipeline()
    pipeline.fit(
        [
            "bagus sangat membantu",
            "bagus mudah membantu",
            "buruk tidak bisa",
            "buruk error terus",
            "biasa saja aplikasi",
            "biasa saja layanan",
        ]
        * 2,
        ["POSITIVE", "POSITIVE", "NEGATIVE", "NEGATIVE", "NEUTRAL", "NEUTRAL"] * 2,
    )
    return pipeline


def test_pipeline_has_no_test_vocabulary_and_serializes(model, tmp_path):
    assert "unikditest" not in model.named_steps["tfidf"].vocabulary_
    before = predict_reviews(model, ["bagus membantu", "unikditest"])
    assert before.iloc[1]["prediction"] == "UNKNOWN"
    assert pd.isna(before.iloc[1]["model_score"])
    path = tmp_path / "model.joblib"
    joblib.dump(model, path)
    after = predict_reviews(joblib.load(path), ["bagus membantu", "unikditest"])
    pd.testing.assert_frame_equal(before, after)
    assert "unikditest" not in model.named_steps["tfidf"].vocabulary_


@pytest.mark.parametrize("values", [[], [None], ["   "], ["123"], ["a" * 5001]])
def test_invalid_input_is_rejected(model, values):
    with pytest.raises(ValueError):
        predict_reviews(model, values)


def test_probabilities_sum_to_one(model):
    result = predict_reviews(model, ["bagus membantu"])
    assert result.filter(like="score_").sum(axis=1).iloc[0] == pytest.approx(1.0)


def test_csv_escapes_formulas():
    result = csv_for_download(pd.DataFrame({"review": ["=1+1", " @SUM(1)", "bagus"]})).decode("utf-8-sig")
    assert "'=1+1" in result and "' @SUM" in result

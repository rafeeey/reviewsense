from io import BytesIO
from zipfile import ZipFile

import joblib
import pytest
from openpyxl import load_workbook

from reviewsense.config import MODEL_FILE
from reviewsense.data import sha256_file
from reviewsense.keywords import DISPLAY_TERMS
from reviewsense.model import predict_reviews
from reviewsense.report import build_report

SHA = "c3340f807b0eae12f466448e66639350eb0c15a2ca5be26ba8a7c2b1eca092cd"


@pytest.fixture(scope="module")
def model():
    assert sha256_file(MODEL_FILE) == SHA
    return joblib.load(MODEL_FILE)


def workbook(model, texts):
    frame = predict_reviews(model, texts)
    payload = build_report(frame, model["tfidf"], SHA)
    with ZipFile(BytesIO(payload)) as archive:
        for name in archive.namelist():
            assert "vba" not in name.lower() and "externalLinks" not in name
            if name.endswith(".rels"):
                assert b'TargetMode="External"' not in archive.read(name)
    book = load_workbook(BytesIO(payload), data_only=False)
    assert book.sheetnames == [
        "Executive Summary",
        "Sentiment Distribution",
        "Keywords",
        "Predictions",
        "Model Limitations",
    ]
    for sheet in book:
        assert sheet.freeze_panes
        for row in sheet:
            for cell in row:
                assert cell.data_type != "f" and not cell.hyperlink
                if sheet.title != "Predictions":
                    assert "ZyxMarker" not in str(cell.value)
    assert SHA in str(list(book["Model Limitations"].values))
    rows = list(book["Predictions"].values)[1:]
    for i, (actual, ref) in enumerate(zip(rows, frame.itertuples(), strict=True), 1):
        assert actual[:4] == (i, ref.review, ref.prediction, ref.has_known_vocabulary)
        assert book["Predictions"][f"B{i + 1}"].data_type == "s"
        if ref.has_known_vocabulary:
            assert actual[4:] == pytest.approx(
                (ref.model_score, ref.score_negative, ref.score_neutral, ref.score_positive)
            )
        else:
            assert actual[4:] == (None,) * 4
    assert book.worksheets[0]["B2"].value == len(texts)
    for label, count, fraction in list(book.worksheets[1].rows)[1:]:
        assert count.value == (frame.prediction == label.value).sum()
        assert fraction.value == pytest.approx(count.value / len(texts))
        assert "%" in fraction.number_format
    return list(book["Keywords"].values)[1:]


def test_mixed(model, caplog):
    texts = [
        "=SUM(A1)",
        "baris\r\nkedua\rlagi",
        "+bagus",
        "-buruk",
        "@teks",
        " \t=ZyxMarker",
        "https://example.invalid",
        '<b>ZyxMarker 123456</b>\n"sehat", ☕',
        "qzxvplmnbtr",
        "biasa saja",
    ]
    terms = workbook(model, texts + ["aplikasi sangat membantu"] * 3)
    assert terms and all(row[1] in DISPLAY_TERMS for row in terms)
    assert all(
        row[2] >= 3
        and row[4] == pytest.approx(row[2] / row[3])
        and row[6] == pytest.approx(100 * (row[4] - row[5]))
        for row in terms
    )
    assert "ZyxMarker" not in caplog.text


def test_missing_groups(model, monkeypatch):
    def no_disk():
        pytest.fail("Worksheet would be written to disk")

    monkeypatch.setattr("openpyxl.worksheet._writer.create_temporary_file", no_disk)
    assert not workbook(model, ["qzxvplmnbtr"] * 3)
    terms = workbook(model, ["aplikasi sangat membantu"] * 3)
    assert terms and all(row[5:] == (None, None) for row in terms)


@pytest.mark.parametrize("bad", ["\0", "\x0b", "\uffff"])
def test_safe_failure(model, bad):
    with pytest.raises(ValueError, match="baris 2") as error:
        build_report(predict_reviews(model, ["bagus", "ZyxMarker" + bad]), model["tfidf"], SHA)
    assert "ZyxMarker" not in str(error.value)

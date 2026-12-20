import csv
import io
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from reviewsense import api
from reviewsense.explain import explain_review
from reviewsense.model import csv_for_download, predict_reviews

BASE = "/api/v1"
BATCH = BASE + "/analyze/batch"
PREDICT = BASE + "/predict"
EXPLAIN = BASE + "/explain"
EXCEL = BASE + "/reports/excel"
MARK = "ZyxMarker"


@pytest.fixture(scope="module")
def client():
    with TestClient(api.app) as client:
        assert client.get("/health").json() == {"status": "ready"}
        yield client


def upload(client, data, path=BATCH, **headers):
    return client.post(path, files={"file": (MARK + ".csv", data, "text/csv")}, headers=headers)


def error(response, status):
    assert response.status_code == status
    assert response.headers["cache-control"] == "no-store"
    assert MARK not in response.text
    assert set(response.json()) == {"error"}
    assert set(response.json()["error"]) in ({"code", "message"}, {"code", "message", "row"})


def test_schema_and_metrics(client):
    schema = client.get("/openapi.json").json()
    for path, media in [
        (BATCH, "multipart/form-data"),
        (EXCEL, "multipart/form-data"),
        (PREDICT, "application/json"),
        (EXPLAIN, "application/json"),
    ]:
        assert media in schema["paths"][path]["post"]["requestBody"]["content"]
    metrics = client.get(BASE + "/model/metrics").json()
    assert metrics["model_sha256"] == api.MODEL_SHA and metrics["abstention_applied"] is False
    assert metrics["test_rows"] == 3602 and "audit" not in metrics and "dataset" not in metrics


def test_parity_and_exports(client, caplog):
    reviews = [
        "Tidak bisa login setelah update",
        "Biasa saja",
        "qzxvplmnbtr",
        'aplikasi "bagus",\n' + MARK,
        " \t=bagus",
    ] + ["aplikasi sangat membantu"] * 3
    stream = io.StringIO(newline="")
    csv.writer(stream).writerows([["review", "unused"]] + [[text, "x"] for text in reviews])
    data = stream.getvalue().encode("utf-8-sig")
    model = api.app.state.model
    frame = predict_reviews(model, reviews)
    result = upload(client, data)
    assert result.headers["cache-control"] == "no-store"
    payload = result.json()
    assert payload["model_sha256"] == api.MODEL_SHA
    assert payload["summary"]["unknown"] == 1 and payload["summary"]["total"] == len(reviews)
    assert payload["keywords"]["POSITIVE"] and MARK not in str(payload["keywords"])
    for i, (row, ref) in enumerate(zip(payload["rows"], frame.itertuples(), strict=True), 1):
        assert (row["row"], row["review"]) == (i, ref.review)
        single = client.post(PREDICT, json={"review": ref.review}).json()
        detail = client.post(EXPLAIN, json={"review": ref.review}).json()
        assert single["model_sha256"] == detail["model_sha256"] == api.MODEL_SHA
        assert row["result"] == single["result"] == detail["result"]
        actual = row["result"]
        assert actual["prediction"] == ref.prediction
        assert actual["has_known_vocabulary"] == ref.has_known_vocabulary
        explanation = explain_review(model, ref.review)
        assert detail["reason"] == explanation["reason"]
        assert detail["explanation"] == explanation["explanation"]
        if ref.has_known_vocabulary:
            assert actual["model_score"] == pytest.approx(ref.model_score, abs=1e-12)
            assert actual["scores"] == pytest.approx(
                {label: getattr(ref, "score_" + label.lower()) for label in model.classes_}, abs=1e-12
            )
        else:
            assert actual["model_score"] is actual["scores"] is None
    download = upload(client, data, Accept="text/csv")
    assert download.content == csv_for_download(frame)
    report = upload(client, data, EXCEL)
    for response, mime in [(download, "text/csv"), (report, api.XLSX)]:
        assert response.headers["x-model-sha256"] == api.MODEL_SHA
        assert response.headers["content-type"].startswith(mime)
        assert response.headers["content-disposition"].startswith("attachment;")
        assert MARK not in str(response.headers)
    assert [
        r[1] for r in list(load_workbook(io.BytesIO(report.content))["Predictions"].values)[1:]
    ] == reviews
    assert MARK not in caplog.text


@pytest.mark.parametrize(
    "value", [None, False, 12, ["bagus"], "", "123", "+62 (123) 456-7890", "a" * 5001, "ZyxMarker\x00", "  "]
)
def test_invalid(client, value):
    error(client.post(PREDICT, json={"review": value}), 422)


def test_request_limits_and_headers(client, caplog):
    error(client.post(PREDICT, json={"review": "bagus", "score": 1}), 422)
    error(client.post(PREDICT, content=MARK), 415)
    for data, status in [(MARK, 400), ("a" * 65537, 413)]:
        error(client.post(PREDICT, content=data, headers={"Content-Type": "application/json"}), status)
    assert client.post(PREDICT, json={"review": "bagus " * 833 + "ok"}).status_code == 200
    error(upload(client, b"x" * 5242881), 413)
    error(upload(client, b"x" * 5300000), 413)
    error(client.post(BATCH, files={"file": (MARK, b"abc"), "other": (MARK, b"def")}), 422)
    error(
        client.post(
            BATCH,
            content=b"--a\r\n" + MARK.encode(),
            headers={"Content-Type": "multipart/form-data; boundary=a"},
        ),
        400,
    )
    error(client.post(BATCH, files={"file": ("x" * 5000, b"review\nbagus")}), 400)
    for path in (EXPLAIN, BATCH, EXCEL):
        error(client.post(path, headers={"X-Expected-Model-SHA256": MARK}, json={}), 409)
    assert MARK not in caplog.text


@pytest.mark.parametrize(
    ("data", "status"),
    [
        (b"review\n\xff", 400),
        (b'review\n"bagus', 400),
        (b"review", 422),
        (b"review,review\na,b", 422),
        (b"review,b,b\na,b,c", 422),
        (b"other\nx", 422),
        (b"review\na,b", 422),
        (b"review,b\na", 422),
        (b"review\nbagus\n\nburuk", 422),
        (b"review\nna\n+621234567899", 422),
        (b"review\nabc\0", 422),
        (b"review\n" + b"baik\n" * 5001, 422),
        (("review" + ",".join([""] + list(map(str, range(64)))) + "\nbagus" + ",x" * 64).encode(), 422),
    ],
)
def test_bad_csv(client, data, status):
    error(upload(client, data), status)


def test_row_limits_and_na(client):
    rows = upload(client, b"review\nNA\n" + b"bagus\n" * 4999).json()["rows"]
    assert len(rows) == 5000 and rows[0]["review"] == "NA"
    assert upload(client, b"review\nbagus\n \n").json()["error"]["row"] == 2


def test_same_origin(client):
    assert client.post(PREDICT, json={"review": "baik"}, headers={"Origin": "http://testserver"}).is_success
    blocked = client.post(PREDICT, json={"review": "baik"}, headers={"Origin": "https://example.invalid"})
    error(blocked, 403)
    assert "access-control-allow-origin" not in blocked.headers


def test_raw_letter_check_after_decoding(client):
    def encoded(text):
        return "".join(f"&#{ord(char)};" for char in text)

    response = client.post(PREDICT, json={"review": encoded("bagus")})
    assert response.json() == client.post(PREDICT, json={"review": "bagus"}).json()
    error(client.post(PREDICT, json={"review": encoded("+621234567890")}), 422)


def test_duplicate_json_fields(client):
    error(
        client.post(
            PREDICT, content='{"review":"a","review":"b"}', headers={"Content-Type": "application/json"}
        ),
        400,
    )


def test_busy_and_unexpected_failure(client, monkeypatch, caplog):
    entered, release = Event(), Event()

    def broken(*args):
        entered.set()
        release.wait(5)
        raise RuntimeError(MARK)

    monkeypatch.setattr(api, "predict_reviews", broken)
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(client.post, PREDICT, json={"review": MARK})
        assert entered.wait(3)
        try:
            error(client.post(PREDICT, json={"review": MARK}), 429)
            assert client.get("/health").is_success
        finally:
            release.set()
        error(pending.result(), 500)
    assert MARK not in caplog.text


def test_unavailable(monkeypatch):
    def unavailable():
        raise ValueError(MARK)

    monkeypatch.setattr(api, "load_verified", unavailable)
    with TestClient(api.app) as client:
        error(client.get("/health"), 503)
        error(client.post(PREDICT, json={"review": MARK}), 503)

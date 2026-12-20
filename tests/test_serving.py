from pathlib import Path

import pytest

from reviewsense import __version__, serving


def test_load_verified_returns_the_shipped_model_and_public_metrics():
    model, metrics = serving.load_verified()

    assert model.classes_.tolist() == ["NEGATIVE", "NEUTRAL", "POSITIVE"]
    assert metrics == {
        "model_sha256": "c3340f807b0eae12f466448e66639350eb0c15a2ca5be26ba8a7c2b1eca092cd",
        "package_version": __version__,
        "labels": ["NEGATIVE", "NEUTRAL", "POSITIVE"],
        "evaluated_at_utc": "2026-10-18T15:42:27.663553+00:00",
        "train_rows": 14406,
        "test_rows": 3602,
        "accuracy": pytest.approx(0.8908939478),
        "macro_f1": pytest.approx(0.7313244797),
        "weighted_f1": pytest.approx(0.8988285333),
        "per_class": {
            "NEGATIVE": {
                "precision": pytest.approx(0.8143776824),
                "recall": pytest.approx(0.9078947368),
                "f1": pytest.approx(0.8585972851),
                "support": 836,
            },
            "NEUTRAL": {
                "precision": pytest.approx(0.3150684932),
                "recall": pytest.approx(0.5476190476),
                "f1": 0.4,
                "support": 126,
            },
            "POSITIVE": {
                "precision": pytest.approx(0.9714402285),
                "recall": pytest.approx(0.9018939394),
                "f1": pytest.approx(0.9353761540),
                "support": 2640,
            },
        },
        "confusion_matrix": [[759, 38, 39], [26, 69, 31], [147, 112, 2381]],
        "majority": {
            "accuracy": pytest.approx(0.7329261521),
            "macro_f1": pytest.approx(0.2819609100),
            "weighted_f1": pytest.approx(0.6199695744),
        },
        "abstention_applied": False,
    }


@pytest.mark.parametrize(
    ("filename", "change", "error"),
    [
        ("sentiment.joblib", lambda data: data + b"changed", "model digest"),
        ("metrics.json", lambda data: data + b" ", "metrics digest"),
        ("metadata.json", lambda data: data.replace(b"3.14.2", b"3.14.3"), "metadata"),
    ],
)
def test_load_verified_rejects_changed_artifacts_before_deserialization(monkeypatch, filename, change, error):
    read_bytes = Path.read_bytes

    def read_modified(path):
        original = read_bytes(path)
        return change(original) if path.name == filename else original

    monkeypatch.setattr(Path, "read_bytes", read_modified)
    monkeypatch.setattr(serving.joblib, "load", lambda _: pytest.fail("Artifact reached deserialization"))

    with pytest.raises(ValueError, match=error):
        serving.load_verified()


def test_load_verified_accepts_crlf_metrics(monkeypatch):
    read_bytes = Path.read_bytes

    def read_crlf(path):
        original = read_bytes(path)
        if path.name == "metrics.json":
            return original.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        return original

    monkeypatch.setattr(Path, "read_bytes", read_crlf)

    _, metrics = serving.load_verified()
    assert metrics["test_rows"] == 3602


def test_load_verified_rejects_incompatible_serving_dependency(monkeypatch):
    version = serving.version
    monkeypatch.setattr(
        serving, "version", lambda package: "0.0.0" if package == "numpy" else version(package)
    )
    monkeypatch.setattr(serving.joblib, "load", lambda _: pytest.fail("Artifact reached deserialization"))

    with pytest.raises(ValueError, match="numpy"):
        serving.load_verified()


@pytest.mark.parametrize("failure", ["class order", "model contract"])
def test_load_verified_rejects_unusable_pipeline(monkeypatch, failure):
    load = serving.joblib.load

    def load_modified(source):
        assert source.read() == serving.MODEL_FILE.read_bytes()
        source.seek(0)
        model = load(source)
        classifier = model.named_steps["classifier"]
        if failure == "class order":
            classifier.classes_ = classifier.classes_[::-1]
        else:
            classifier.coef_ = classifier.coef_[:, :-1]
        return model

    monkeypatch.setattr(serving.joblib, "load", load_modified)

    with pytest.raises(ValueError, match=failure):
        serving.load_verified()

"""Run: python -m reviewsense.train. Hyperparameters fixed before holdout evaluation."""

import argparse
import hashlib
import importlib.metadata
import json
import platform
from datetime import datetime, timezone

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split

from reviewsense.config import DATA_FILE, LABELS, MODEL_FILE, REPORTS, ROOT, SEED, SOURCE_URL
from reviewsense.data import download_dataset, prepare_data, sha256_file
from reviewsense.model import build_pipeline


def split_data(frame):
    train, test = train_test_split(
        frame,
        test_size=0.2,
        random_state=SEED,
        stratify=frame["sentiment"],
    )
    if set(train["key"]) & set(test["key"]):
        raise ValueError("Duplicate text overlap between train and test.")
    return train.copy(), test.copy()


def evaluate(truth, prediction):
    return {
        "accuracy": float(accuracy_score(truth, prediction)),
        "macro_f1": float(f1_score(truth, prediction, labels=LABELS, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(truth, prediction, average="weighted", zero_division=0)),
        "classification_report": classification_report(
            truth,
            prediction,
            labels=LABELS,
            output_dict=True,
            zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(truth, prediction, labels=LABELS).tolist(),
    }


def train_model():
    path = download_dataset()
    raw = pd.read_csv(path)
    frame, audit = prepare_data(raw)
    train, test = split_data(frame)
    model = build_pipeline()
    model.fit(train["review"], train["sentiment"])
    prediction = model.predict(test["review"])
    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit(train[["source_row"]], train["sentiment"])
    baseline_prediction = baseline.predict(test[["source_row"]])
    REPORTS.mkdir(exist_ok=True)
    MODEL_FILE.parent.mkdir(exist_ok=True)
    joblib.dump(model, MODEL_FILE, compress=3)
    versions = {
        name: importlib.metadata.version(name)
        for name in [
            "pandas",
            "numpy",
            "scikit-learn",
            "scipy",
            "joblib",
            "streamlit",
        ]
    }
    result = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "source": SOURCE_URL,
            "doi": "10.17632/rmmmf2dp8d.2",
            "license": "CC BY 4.0",
            "sha256": sha256_file(DATA_FILE),
        },
        "audit": audit,
        "split": {
            "seed": SEED,
            "test_fraction": 0.2,
            "train_rows": len(train),
            "test_rows": len(test),
            "normalized_text_overlap": 0,
            "train_class_counts": {k: int(v) for k, v in train["sentiment"].value_counts().items()},
            "test_class_counts": {k: int(v) for k, v in test["sentiment"].value_counts().items()},
        },
        "labels": LABELS,
        "model": evaluate(test["sentiment"], prediction),
        "baseline": evaluate(test["sentiment"], baseline_prediction),
        "model_sha256": sha256_file(MODEL_FILE),
        "python": platform.python_version(),
        "versions": versions,
        "training": {
            "word_ngrams": [1, 2],
            "max_features": 50000,
            "min_df": 2,
            "C": 1.0,
            "class_weight": "balanced",
            "tuning": "none; fixed before first holdout evaluation",
        },
    }
    (REPORTS / "metrics.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    pd.DataFrame(result["model"]["confusion_matrix"], index=LABELS, columns=LABELS).to_csv(
        REPORTS / "confusion_matrix.csv", index_label="actual / predicted"
    )
    manifest = pd.concat([train.assign(split="train"), test.assign(split="test")])
    manifest["text_sha256"] = manifest["key"].map(lambda text: hashlib.sha256(text.encode()).hexdigest())
    manifest[["source_row", "text_sha256", "sentiment", "split"]].sort_values("source_row").to_csv(
        REPORTS / "split_manifest.csv", index=False
    )
    errors = test.assign(prediction=prediction)
    errors.loc[
        errors["sentiment"] != errors["prediction"], ["source_row", "review", "sentiment", "prediction"]
    ].to_csv(REPORTS / "error_examples.csv", index=False)
    clean_path = ROOT / "data" / "processed" / "reviews.csv"
    clean_path.parent.mkdir(parents=True, exist_ok=True)
    frame[["source_row", "review", "sentiment"]].to_csv(clean_path, index=False)
    metadata = {key: result[key] for key in ["model_sha256", "versions", "python", "dataset", "training"]}
    (MODEL_FILE.parent / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "audit": audit,
                "split": result["split"],
                "model_macro_f1": result["model"]["macro_f1"],
                "baseline_macro_f1": result["baseline"]["macro_f1"],
            },
            indent=2,
        )
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    train_model()

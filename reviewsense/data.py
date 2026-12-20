"""Fixed cleaning rules and a verified, versioned dataset download."""

import hashlib
import html
import re
import unicodedata
from urllib.request import Request, urlopen

import pandas as pd

from reviewsense.config import DATA_FILE, DATA_SHA256, DATA_URL, LABELS


def decoded_text(value: str) -> str:
    return unicodedata.normalize("NFKC", html.unescape(value)).lower()


def clean_text(value: str) -> str:
    """Normalize text without dropping Indonesian negation or stemming."""
    if not isinstance(value, str):
        return ""
    text = decoded_text(value)
    text = re.sub(r"https?://\S+|www\.\S+", " tautan ", text)
    if "@" in text:
        # If a local part fails, none of its suffixes can match. Skip the whole run.
        text = re.sub(
            r"([\w.+-]+@[\w.-]+\.[a-z]{2,})|[\w.+-]+",
            lambda match: " email " if match[1] else match[0],
            text,
        )
    text = re.sub(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)", " nomor ", text)
    return re.sub(r"\s+", " ", text).strip()


def duplicate_key(text: str) -> str:
    """Collapse case, spacing and punctuation variants before splitting."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", clean_text(text))).strip()


def sha256_file(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_dataset():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    if DATA_FILE.exists():
        if sha256_file(DATA_FILE) != DATA_SHA256:
            raise ValueError("Dataset checksum mismatch. Preserve your file and inspect the source.")
        return DATA_FILE
    request = Request(DATA_URL, headers={"User-Agent": "ReviewSense/1.0"})
    with urlopen(request, timeout=90) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != DATA_SHA256:
        raise ValueError("Downloaded file does not match the pinned dataset SHA-256.")
    temporary = DATA_FILE.with_suffix(".download")
    temporary.write_bytes(content)
    temporary.replace(DATA_FILE)
    return DATA_FILE


def prepare_data(raw: pd.DataFrame):
    if not {"review", "sentiment"}.issubset(raw.columns):
        raise ValueError("Dataset must contain review and sentiment columns.")
    frame = raw[["review", "sentiment"]].copy()
    frame["source_row"] = range(len(frame))
    frame["sentiment"] = frame["sentiment"].astype("string").str.strip().str.upper()
    if not frame["sentiment"].isin(LABELS).all():
        raise ValueError("Dataset contains missing or unknown sentiment labels.")
    frame["review"] = frame["review"].map(clean_text)
    frame["key"] = frame["review"].map(duplicate_key)
    valid = frame["key"].str.contains(r"[^\W\d_]", regex=True)
    empty_count = int((~valid).sum())
    frame = frame.loc[valid].copy()
    label_counts = frame.groupby("key")["sentiment"].nunique()
    conflicts = set(label_counts[label_counts > 1].index)
    conflict_rows = int(frame["key"].isin(conflicts).sum())
    frame = frame.loc[~frame["key"].isin(conflicts)].copy()
    duplicate_rows = int(frame.duplicated("key").sum())
    frame = frame.drop_duplicates("key").reset_index(drop=True)
    audit = {
        "raw_rows": len(raw),
        "missing_review_rows": int(raw["review"].isna().sum()),
        "empty_or_nonlinguistic_rows_removed": empty_count,
        "conflicting_text_groups_removed": len(conflicts),
        "conflicting_rows_removed": conflict_rows,
        "duplicate_rows_removed": duplicate_rows,
        "clean_rows": len(frame),
        "class_counts": {str(k): int(v) for k, v in frame["sentiment"].value_counts().items()},
    }
    return frame, audit


if __name__ == "__main__":
    print(f"Verified dataset: {download_dataset()}")

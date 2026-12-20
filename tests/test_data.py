import re

import pandas as pd
import pytest

from reviewsense.data import clean_text, duplicate_key, prepare_data
from reviewsense.train import split_data


@pytest.mark.parametrize(
    "text",
    [
        "a@b.id+c@d.id",
        "a.b+tes@example.invalid",
        "abc@. @ a@b.c",
        "ü@a.id",
        "x" * 4998 + "@a",
        "x" * 5000,
        "a@b.id@a.id..@b.id",
        "biasa saja",
    ],
)
def test_email_cleanup_matches_frozen_rule(text):
    expected = re.sub(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", " email ", text)
    assert clean_text(text) == " ".join(expected.split())


def test_cleaning_keeps_negation_and_redacts_contact_patterns():
    result = clean_text("  TIDAK bagus! nggak bisa. Hubungi saya a@b.com atau +6281234567890  ")
    assert "tidak" in result and "nggak" in result
    assert "a@b.com" not in result and "6281234567890" not in result
    assert clean_text(None) == ""
    assert duplicate_key("Bagus!!!") == duplicate_key(" BAGUS ")


def test_conflicting_groups_and_empty_rows_are_removed_before_deduplication():
    raw = pd.DataFrame(
        {
            "review": [None, "bagus", "BAGUS!", "bagus", "buruk", "buruk!", "biasa", "123"],
            "sentiment": [
                "POSITIVE",
                "POSITIVE",
                "NEGATIVE",
                "POSITIVE",
                "NEGATIVE",
                "NEGATIVE",
                "NEUTRAL",
                "NEUTRAL",
            ],
        }
    )
    frame, audit = prepare_data(raw)
    assert set(frame["review"]) == {"buruk", "biasa"}
    assert audit["conflicting_rows_removed"] == 3
    assert audit["duplicate_rows_removed"] == 1
    assert audit["empty_or_nonlinguistic_rows_removed"] == 2


def test_unknown_label_rejected():
    with pytest.raises(ValueError, match="unknown"):
        prepare_data(pd.DataFrame({"review": ["okay"], "sentiment": ["MAYBE"]}))


def test_split_is_disjoint_and_reproducible():
    frame = pd.DataFrame(
        {
            "review": [f"review {n}" for n in range(60)],
            "key": [str(n) for n in range(60)],
            "sentiment": ["NEGATIVE", "NEUTRAL", "POSITIVE"] * 20,
        }
    )
    train, test = split_data(frame)
    train2, test2 = split_data(frame)
    assert set(train["key"]).isdisjoint(test["key"])
    assert set(test["sentiment"]) == {"NEGATIVE", "NEUTRAL", "POSITIVE"}
    assert train.equals(train2) and test.equals(test2)

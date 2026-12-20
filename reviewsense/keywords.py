"""Document frequencies and phrase associations with predicted sentiment."""

from collections.abc import Sequence

from sklearn.feature_extraction.text import TfidfVectorizer

from reviewsense.config import LABELS
from reviewsense.model import validate_reviews

# Approve each whole feature independently, including bigrams.
DISPLAY_TERMS = frozenset(
    {
        "aplikasi",
        "layanan",
        "dokter",
        "obat",
        "konsultasi",
        "resep",
        "pembayaran",
        "pengiriman",
        "biaya",
        "harga",
        "login",
        "update",
        "error",
        "mudah",
        "cepat",
        "lambat",
        "mahal",
        "murah",
        "membantu",
        "buruk",
        "kecewa",
        "sulit",
        "gagal",
        "bermanfaat",
        "sangat membantu",
        "mudah digunakan",
        "mudah dipakai",
        "tidak bisa",
        "bisa login",
        "sering error",
        "terlalu mahal",
        "sangat lambat",
        "dokter ramah",
        "respon cepat",
        "sangat mudah",
        "tidak membantu",
        "tidak puas",
        "biaya konsultasi",
        "kirim obat",
        "pesan obat",
        "konsultasi online",
        "pelayanan cepat",
        "pelayanan buruk",
    }
)
MIN_SUPPORT = 3
MAX_PHRASES = 10


def extract_keywords(vectorizer: TfidfVectorizer, reviews: Sequence[str], predictions: Sequence[str]) -> dict:
    """Rank approved phrases in aligned predict_reviews rows, excluding UNKNOWN."""
    for values in (reviews, predictions):
        if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
            raise ValueError("Ulasan dan prediksi harus berupa urutan.")
    if len(reviews) != len(predictions):
        raise ValueError("Jumlah ulasan dan prediksi harus sama.")
    validate_reviews(reviews)
    if any(not isinstance(label, str) or label not in (*LABELS, "UNKNOWN") for label in predictions):
        raise ValueError("Label prediksi tidak valid.")

    groups = {"POSITIVE": [], "NEGATIVE": []}
    known = [i for i, label in enumerate(predictions) if label != "UNKNOWN"]
    if not known:
        return groups

    matrix = vectorizer.transform([reviews[i] for i in known])
    phrases = [term for term in DISPLAY_TERMS if term in vectorizer.vocabulary_]
    if not phrases:
        return groups
    matrix = matrix[:, [vectorizer.vocabulary_[term] for term in phrases]]
    totals = matrix.getnnz(axis=0).tolist()

    for label in groups:
        indices = [row for row, i in enumerate(known) if predictions[i] == label]
        eligible = len(indices)
        if eligible < MIN_SUPPORT:
            continue
        others = len(known) - eligible
        supports = matrix[indices].getnnz(axis=0).tolist()
        rows = []
        for term, support, total in zip(phrases, supports, totals, strict=True):
            if support < MIN_SUPPORT:
                continue
            other_support = total - support
            # Subtract integer cross-products before division to preserve exact ties.
            difference = support * others - other_support * eligible
            rows.append(
                {
                    "phrase": term,
                    "support": support,
                    "eligible": eligible,
                    "prevalence": support / eligible,
                    "comparator_prevalence": other_support / others if others else None,
                    "contrast_pp": 100 * difference / (eligible * others) if others else None,
                }
            )
        rows.sort(key=lambda r: (-(r["contrast_pp"] or 0), -r["support"], r["phrase"]))
        groups[label] = rows[:MAX_PHRASES]

    return groups

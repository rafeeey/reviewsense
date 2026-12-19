"""Descriptive sentiment counts for one accepted prediction batch."""

from collections.abc import Sequence

from reviewsense.config import LABELS


def summarize_predictions(predictions: Sequence[str]) -> dict:
    """Count every row, including UNKNOWN, and leave percentages unrounded."""
    if not isinstance(predictions, Sequence) or isinstance(predictions, (str, bytes)):
        raise ValueError("Prediksi harus berupa urutan label.")
    total = len(predictions)
    if not 1 <= total <= 5000:
        raise ValueError("Jumlah prediksi harus antara 1 dan 5.000.")

    counts = dict.fromkeys([*LABELS, "UNKNOWN"], 0)
    for label in predictions:
        if not isinstance(label, str) or label not in counts:
            raise ValueError("Label prediksi tidak valid.")
        counts[label] += 1

    unknown = counts["UNKNOWN"]
    if unknown == total:
        summary = f"Model tidak mengenali kosakata dalam satu pun dari {total} ulasan."
    else:
        summary = (
            f"{counts['POSITIVE']} dari {total} ulasan diprediksi positif, "
            f"{counts['NEUTRAL']} netral, dan {counts['NEGATIVE']} negatif."
        )
        if unknown:
            summary += f" Kosakata {unknown} ulasan tidak dikenali model."

    return {
        "total": total,
        "known": total - unknown,
        "unknown": unknown,
        "distribution": [
            {"label": label, "count": count, "percentage": 100 * count / total}
            for label, count in counts.items()
        ],
        "summary": summary,
    }

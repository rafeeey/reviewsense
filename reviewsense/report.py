"""Literal, five-sheet export of one verified predict_reviews frame."""

import re
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from openpyxl import Workbook
from openpyxl.cell import Cell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet._writer import WorksheetWriter
from openpyxl.writer.excel import ExcelWriter

from reviewsense.analytics import summarize_predictions
from reviewsense.keywords import extract_keywords

UNSUPPORTED = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
PERCENT = "0.00%"


class _MemoryWriter(ExcelWriter):
    # openpyxl 3.1.5 otherwise stages plaintext sheet XML on disk, even with BytesIO.
    def write_worksheet(self, ws):
        xml = BytesIO()
        writer = WorksheetWriter(ws, out=xml)
        writer.write()
        ws._rels = writer._rels
        # XML parsers normalize raw CR and CRLF to LF, including inside review cells.
        self._archive.writestr(ws.path[1:], xml.getvalue().replace(b"\r", b"&#13;"))
        self.manifest.append(ws)


def _sheet(book, name, headings, widths):
    sheet = book.create_sheet(name)
    sheet.freeze_panes = "A2"
    sheet.append(headings)
    for cell, width in zip(sheet[1], widths, strict=True):
        sheet.column_dimensions[get_column_letter(cell.column)].width = width
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="184C50")
    return sheet


def _row(sheet, values, formats=()):
    cells = []
    for i, value in enumerate(values):
        cell = Cell(sheet, value=value)
        if isinstance(value, str):
            cell.data_type = "s"
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        if i < len(formats) and formats[i]:
            cell.number_format = formats[i]
        cells.append(cell)
    sheet.append(cells)


def build_report(frame, vectorizer, model_sha256: str) -> bytes:
    """Use the fitted vectorizer and SHA belonging to these predictions."""
    reviews = frame.review.tolist()
    for index, text in enumerate(reviews, 1):
        if UNSUPPORTED.search(text):
            raise ValueError(f"Karakter tidak didukung pada baris {index}.")
    labels = frame.prediction.tolist()
    summary = summarize_predictions(labels)
    keywords = extract_keywords(vectorizer, reviews, labels)
    book = Workbook()
    book.remove(book.active)
    overview = _sheet(book, "Executive Summary", ["Ringkasan", "Hasil"], [26, 85])
    for key, value in [
        ("Total ulasan", summary["total"]),
        ("Dikenali", summary["known"]),
        ("Tidak dikenali", summary["unknown"]),
        ("Prediksi model", summary["summary"]),
        ("Privasi", "Predictions memuat teks asli yang mungkin berisi data pribadi. Jaga kerahasiaannya."),
    ]:
        _row(overview, [key, value])
    distribution = _sheet(
        book, "Sentiment Distribution", ["Prediksi", "Jumlah", "Dari semua ulasan"], [22, 15, 25]
    )
    for item in summary["distribution"]:
        _row(
            distribution,
            [item["label"], item["count"], item["count"] / summary["total"]],
            [None, None, PERCENT],
        )

    terms = _sheet(
        book,
        "Keywords",
        ["Prediksi", "Frasa", "Dukungan", "Ukuran grup", "Prevalensi", "Pembanding", "Selisih (pp)"],
        [18, 28, 15, 17, 16, 18, 18],
    )
    for label, group in keywords.items():
        for term in group:
            _row(
                terms,
                [
                    label,
                    term["phrase"],
                    term["support"],
                    term["eligible"],
                    term["prevalence"],
                    term["comparator_prevalence"],
                    term["contrast_pp"],
                ],
                [None] * 4 + [PERCENT, PERCENT, "+0.00;-0.00;0.00"],
            )

    rows = _sheet(
        book,
        "Predictions",
        ["Baris", "Ulasan asli", "Prediksi", "Dikenali", "Skor", "Negatif", "Netral", "Positif"],
        [10, 68, 18, 14, 14, 14, 14, 14],
    )
    for i, row in enumerate(frame.itertuples(), 1):
        scores = [row.model_score, row.score_negative, row.score_neutral, row.score_positive]
        _row(
            rows,
            [
                i,
                row.review,
                row.prediction,
                row.has_known_vocabulary,
                *(scores if row.has_known_vocabulary else [None] * 4),
            ],
            [None] * 4 + [PERCENT] * 4,
        )

    limits = _sheet(book, "Model Limitations", ["Topik", "Batas interpretasi"], [24, 94])
    for key, value in [
        ("SHA-256", model_sha256),
        ("Domain", "Ulasan telemedisin Indonesia. Prediksi tidak memastikan maksud pengguna."),
        ("Evaluasi historis", "3.602 ulasan uji sebelum aturan UNKNOWN. Presisi netral rendah (31,51%)."),
        ("Skor", "Probabilitas model belum dikalibrasi. UNKNOWN tanpa skor tetap masuk penyebut."),
        (
            "Frasa",
            "Maksimal 10 frasa yang disetujui per grup, minimal 3 ulasan. Hubungan bukan sebab-akibat.",
        ),
        (
            "Pembanding",
            "Prediksi lain yang dikenali. Selisih dalam poin persentase, kosong jika tidak tersedia.",
        ),
    ]:
        _row(limits, [key, value])
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as archive:
        _MemoryWriter(book, archive).write_data()
    return output.getvalue()

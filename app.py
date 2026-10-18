"""Run with: python -m streamlit run app.py"""

import json

import joblib
import pandas as pd
import streamlit as st

from reviewsense.config import DISPLAY_LABELS, LABELS, MODEL_FILE, REPORTS
from reviewsense.data import sha256_file
from reviewsense.model import csv_for_download, predict_reviews

st.set_page_config(page_title="ReviewSense · Suara pengguna, lebih jelas", page_icon="💬", layout="wide")


@st.cache_resource
def load_model():
    metadata = json.loads((MODEL_FILE.parent / "metadata.json").read_text(encoding="utf-8"))
    if sha256_file(MODEL_FILE) != metadata["model_sha256"]:
        raise ValueError("Model checksum mismatch. Restore the verified model or retrain.")
    # Only load the local model produced by our training command; no uploaded pickle files.
    return joblib.load(MODEL_FILE)


def load_metrics():
    return json.loads((REPORTS / "metrics.json").read_text(encoding="utf-8"))


with st.sidebar:
    st.markdown("### 💬 ReviewSense")
    st.caption("INDONESIAN REVIEW INTELLIGENCE")
    page = st.radio(
        "Navigasi", ["Analisis ulasan", "Analisis CSV", "Kinerja model"], label_visibility="collapsed"
    )
    st.divider()
    st.markdown("**Tentang model**")
    st.caption(
        "Dilatih dari ulasan Alodokter, Halodoc, dan KlikDokter. Tiga kelas: positif, netral, negatif."
    )
    st.caption("TF-IDF + Logistic Regression · v1.0")
    st.link_button("Sumber dataset ↗", "https://data.mendeley.com/datasets/rmmmf2dp8d/2")
    st.caption("Data: CC BY 4.0 · Bukan saran medis.")

try:
    model = load_model()
    metrics = load_metrics()
except (OSError, ValueError, KeyError) as error:
    st.title("ReviewSense")
    st.error("Model belum siap. Jalankan `python -m reviewsense.train` dari folder proyek.")
    st.caption(str(error))
    st.stop()


if page == "Analisis ulasan":
    st.caption("REVIEW INTELLIGENCE / 01")
    st.title("Dengarkan suara pengguna.")
    st.markdown("Ubah ulasan berbahasa Indonesia menjadi gambaran sentimen yang mudah dibaca.")
    left, right = st.columns([1.45, 1], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Apa kata pengguna?")
            st.caption("Tempel satu ulasan aplikasi. Hasilnya muncul di sebelah kanan.")
            with st.form("single_review"):
                review = st.text_area(
                    "Teks ulasan",
                    value="Aplikasinya mudah dipakai dan konsultasinya sangat membantu.",
                    height=180,
                    max_chars=5000,
                )
                submitted = st.form_submit_button(
                    "Analisis sentimen →", type="primary", use_container_width=True
                )
            st.caption("Coba juga: “Tidak bisa login setelah update, padahal sebelumnya lancar.”")
        st.info(
            "Skor model menunjukkan kecenderungan prediksi, bukan jaminan kebenaran. Sarkasme, bahasa campuran, dan ulasan di luar telemedicine dapat keliru."
        )
    with right:
        with st.container(border=True):
            st.subheader("Hasil analisis")
            if submitted:
                try:
                    result = predict_reviews(model, [review]).iloc[0]
                    if result["prediction"] == "UNKNOWN":
                        st.warning(
                            "Kosakata belum dikenali model. Coba ulasan berbahasa Indonesia yang lebih lengkap."
                        )
                    else:
                        label = DISPLAY_LABELS[result["prediction"]]
                        st.metric("Sentimen terprediksi", label, border=False)
                        st.caption(f"Skor kelas terpilih: {result['model_score']:.1%}")
                        for name in LABELS:
                            score = float(result[f"score_{name.lower()}"])
                            st.progress(score, text=f"{DISPLAY_LABELS[name]} · {score:.1%}")
                        if result["model_score"] < 0.6:
                            st.warning("Prediksinya belum kuat. Baca kembali konteks ulasannya.")
                except ValueError as error:
                    st.warning(str(error))
            else:
                st.markdown("### Siap membaca ulasanmu")
                st.write(
                    "Masukkan teks, lalu pilih **Analisis sentimen** untuk melihat label dan skor setiap kelas."
                )
                st.caption("POSITIF · NETRAL · NEGATIF")
    st.divider()
    a, b, c = st.columns(3)
    a.metric("Ulasan setelah audit", f"{metrics['audit']['clean_rows']:,}")
    b.metric("Macro-F1 pada data uji", f"{metrics['model']['macro_f1']:.3f}")
    c.metric("Kelas sentimen", "3")

elif page == "Analisis CSV":
    st.caption("REVIEW INTELLIGENCE / 02")
    st.title("Baca banyak ulasan sekaligus.")
    st.write("Unggah CSV UTF-8 dengan kolom `review`. Maksimal 5 MB dan 5.000 baris.")
    st.caption(
        "Teks diproses oleh server aplikasi dan tidak disimpan oleh kode ini. Hindari mengunggah informasi pribadi."
    )
    st.download_button(
        "Unduh contoh CSV",
        data="review\nAplikasi sangat membantu\nTidak bisa login\n".encode("utf-8"),
        file_name="contoh_ulasan.csv",
        mime="text/csv",
    )
    uploaded = st.file_uploader("File ulasan", type=["csv"])
    if uploaded is not None:
        try:
            if uploaded.size > 5 * 1024 * 1024:
                raise ValueError("Ukuran file melebihi 5 MB.")
            data = pd.read_csv(uploaded, nrows=5001)
            if "review" not in data.columns:
                raise ValueError("CSV harus memiliki kolom bernama review.")
            if len(data) > 5000:
                raise ValueError("CSV melebihi 5.000 baris. Bagi menjadi file yang lebih kecil.")
            if data.empty:
                raise ValueError("CSV belum memiliki baris ulasan.")
            st.dataframe(data[["review"]].head(8), hide_index=True, use_container_width=True)
            if st.button("Analisis seluruh ulasan", type="primary"):
                results = predict_reviews(model, data["review"].tolist())
                st.success(f"Selesai membaca {len(results):,} ulasan.")
                counts = (
                    results["prediction"]
                    .value_counts()
                    .rename(index={**DISPLAY_LABELS, "UNKNOWN": "Tidak dikenali"})
                )
                st.bar_chart(counts, color="#0F766E", horizontal=True)
                st.dataframe(results, hide_index=True, use_container_width=True)
                st.download_button(
                    "Unduh hasil analisis",
                    csv_for_download(results),
                    "reviewsense_hasil.csv",
                    "text/csv",
                    on_click="ignore",
                )
        except (ValueError, UnicodeDecodeError, pd.errors.ParserError) as error:
            st.error(str(error))

else:
    st.caption("REVIEW INTELLIGENCE / 03")
    st.title("Hasil yang bisa diperiksa.")
    st.write(
        "Evaluasi pada 20% data yang disisihkan sebelum training. Parameter model ditetapkan tanpa tuning pada data uji."
    )
    a, b, c = st.columns(3)
    a.metric("Macro-F1 model", f"{metrics['model']['macro_f1']:.3f}")
    b.metric("Macro-F1 baseline", f"{metrics['baseline']['macro_f1']:.3f}")
    c.metric("Ulasan data uji", f"{metrics['split']['test_rows']:,}")
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Performa setiap sentimen")
        report = metrics["model"]["classification_report"]
        table = pd.DataFrame({DISPLAY_LABELS[label]: report[label] for label in LABELS}).T
        st.dataframe(
            table.style.format(
                {"precision": "{:.3f}", "recall": "{:.3f}", "f1-score": "{:.3f}", "support": "{:.0f}"}
            ),
            use_container_width=True,
        )
        st.caption("Macro-F1 memberi bobot sama untuk tiap kelas, termasuk netral yang lebih sedikit.")
    with right:
        st.subheader("Confusion matrix")
        matrix = pd.DataFrame(
            metrics["model"]["confusion_matrix"],
            index=[DISPLAY_LABELS[x] for x in LABELS],
            columns=[DISPLAY_LABELS[x] for x in LABELS],
        )
        st.dataframe(matrix, use_container_width=True)
        st.caption("Baris = label asli · Kolom = prediksi. Angka diagonal adalah prediksi yang benar.")
    with st.expander("Audit data dan cara evaluasi", expanded=True):
        audit = metrics["audit"]
        st.write(
            f"Dari {audit['raw_rows']:,} ulasan mentah, tersisa {audit['clean_rows']:,} setelah menghapus teks kosong/tanpa huruf, seluruh kelompok dengan label bertentangan, serta duplikasi teks ternormalisasi."
        )
        st.write(
            f"Train: {metrics['split']['train_rows']:,} · Test: {metrics['split']['test_rows']:,} · Seed: 42 · Tumpang tindih teks ternormalisasi: 0."
        )
        st.write(
            "TF-IDF hanya belajar dari train. Rating, aplikasi, platform, dan weight tidak digunakan sebagai fitur."
        )
    st.warning(
        "Evaluasi ini berasal dari satu split acak pada satu dataset. Belum mengukur performa pada aplikasi baru, perubahan waktu, atau kelompok pengguna. Duplikasi semantik yang tidak tertangkap aturan normalisasi masih mungkin ada."
    )

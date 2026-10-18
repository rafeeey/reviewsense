from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_app_prediction_and_metrics_pages():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "Dengarkan suara pengguna."
    app.text_area[0].set_value("Aplikasinya sangat membantu dan mudah dipakai")
    app.button[0].click().run()
    assert not app.exception
    assert any(metric.label == "Sentimen terprediksi" for metric in app.metric)
    app.sidebar.radio[0].set_value("Kinerja model").run()
    assert not app.exception
    assert app.title[0].value == "Hasil yang bisa diperiksa."
    app.sidebar.radio[0].set_value("Analisis CSV").run()
    assert not app.exception


def test_app_rejects_blank_review():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.text_area[0].set_value(" ")
    app.button[0].click().run()
    assert not app.exception
    assert any("Setiap ulasan" in item.value for item in app.warning)

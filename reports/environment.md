# Verified environment

Verified 18 October 2026 (Asia/Jakarta), Windows, Python 3.14.2.

| Package | Version |
|---|---|
| pandas | 3.0.6 |
| numpy | 2.5.4 |
| scikit-learn | 1.9.1 |
| scipy | 1.18.1 |
| joblib | 1.6.0 |
| streamlit | 1.66.0 |

Full environment: requirements-lock.txt. Training, application and automated tests
ran locally. The public app was deployed on Streamlit Community Cloud on 19 October
2026 with Python 3.14.8; model libraries match training. PyArrow is pinned to 24.0.0
in both environments after the host's compatibility adjustment. Local tests still
pass. Remote CI was verified passing on 20 October 2026, including Ubuntu/Python
3.14 dependency installation, lint, and pytest; see reports/VALIDATION.md for run
links. Container deployment has not run. The original Pandas exercise is preserved in src/.

# Local validation

Verified 18 October 2026, Windows / Python 3.14.2.

- Dataset downloaded from pinned source; SHA-256 matched.
- Actual model and baseline training/evaluation completed (metrics.json).
- 14 tests passed: cleaning/negation, conflicts, split separation, serialization,
  unseen vocabulary, invalid inputs, probability normalization, CSV formula escaping,
  and Streamlit prediction/navigation/empty input.
- Ruff lint passed; pip check reported no broken requirements.
- Streamlit started at 127.0.0.1:8501; a browser prediction was verified.
- A three-review CSV was uploaded in the browser, produced three predictions,
  and the results CSV was downloaded successfully.

An initial test run encountered a Windows sandbox temporary-folder permission
error. The full suite passed after rerunning with the required access.
Docker and remote GitHub Actions have not run here.

## Public hosting follow-up — 19 October 2026

Live URL: https://rafeey7-reviewsense.streamlit.app/

Public/searchable sharing was enabled. Anonymous HTTP access to the landing page
and app route succeeded; the app health route returned HTTP 200 / `ok`.
A single review prediction and a three-row CSV upload, analysis and download
were verified in the hosted UI. Deployment used Python 3.14.8 and the trained
model library versions. The provider substituted PyArrow 24.0.0 for 26.0.0;
both project lockfiles now record 24.0.0. On local Python 3.14.2, all 14 tests
passed again and pip check reported no broken requirements.

GitHub Actions remains blocked by the separately documented account issue;
successful deployment is not a claim that hosted CI passed.

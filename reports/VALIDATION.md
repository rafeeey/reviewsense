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

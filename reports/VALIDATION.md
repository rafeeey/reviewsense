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
At this initial checkpoint, Docker and remote GitHub Actions had not yet run.

## Public hosting follow-up — 19 October 2026

Live URL: https://rafeey7-reviewsense.streamlit.app/

Public/searchable sharing was enabled. Anonymous HTTP access to the landing page
and app route succeeded; the app health route returned HTTP 200 / `ok`.
A single review prediction and a three-row CSV upload, analysis and download
were verified in the hosted UI. Deployment used Python 3.14.8 and the trained
model library versions. The provider substituted PyArrow 24.0.0 for 26.0.0;
both project lockfiles now record 24.0.0. On local Python 3.14.2, all 14 tests
passed again and pip check reported no broken requirements.

Hosted CI was not yet confirmed when this deployment checkpoint was recorded.
The subsequent successful GitHub Actions runs are documented below.

## Remote CI verified — 20 October 2026

Three consecutive `ReviewSense checks` runs completed successfully on GitHub's
Ubuntu runner with Python 3.14. Dependency installation, Ruff lint, and pytest
each have a `success` conclusion:

| Run | Commit | Completed (Asia/Jakarta) |
|---|---|---|
| [39185585894](https://github.com/rafeey7/reviewsense/actions/runs/39185585894) | `4239c1d` | 19 October 2026, 08:30:19 |
| [39183619572](https://github.com/rafeey7/reviewsense/actions/runs/39183619572) | `2e7b80f` | 19 October 2026, 08:05:00 |
| [39181954439](https://github.com/rafeey7/reviewsense/actions/runs/39181954439) | `ed483b6` | 19 October 2026, 07:42:50 |

The earlier account warning/startup failure is historical and is no longer a
current CI blocker. Docker image validation remains unperformed.

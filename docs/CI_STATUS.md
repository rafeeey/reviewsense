# GitHub Actions status and history

## Current status: passing

Verified on **20 October 2026 (Asia/Jakarta)**. Three consecutive `ReviewSense checks`
runs all completed successfully. Their `test` job and each dependency-installation,
Ruff lint, and pytest step have a `success` conclusion.

| Run | Commit | Trigger | Completed (Asia/Jakarta) | Result |
|---|---|---|---|---|
| [39185585894](https://github.com/rafeey7/reviewsense/actions/runs/39185585894) | `4239c1d` | push | 19 October 2026, 08:30:19 | success |
| [39183619572](https://github.com/rafeey7/reviewsense/actions/runs/39183619572) | `2e7b80f` | push | 19 October 2026, 08:05:00 | success |
| [39181954439](https://github.com/rafeey7/reviewsense/actions/runs/39181954439) | `ed483b6` | push | 19 October 2026, 07:42:50 | success |

These are actual hosted test runs, not local test results or runner-only diagnostics.
The earlier startup/account issue is **no longer a current CI blocker**. Successful
runs establish that CI executes; they do not independently explain how GitHub's
internal billing/account state changed.

The workflow runs for pushes to `main`, pull requests, and manual dispatch.
It uses Ubuntu, Python 3.14, the pinned requirements-lock.txt environment, Ruff,
and pytest. Check the [live workflow page](https://github.com/rafeey7/reviewsense/actions/workflows/ci.yml)
for results on newer commits.

## Historical startup failure — 18–19 October 2026

- [Initial run 39142760959](https://github.com/rafeey7/reviewsense/actions/runs/39142760959)
  ended in `startup_failure`, path `BuildFailed`, empty workflow name, zero jobs.
- The normal CI workflow was registered active (ID `388565975`), while that failed
  run referenced synthetic workflow ID `388565993`. Actions was enabled and allowed
  all actions; mandatory SHA pinning was off.
- [Manual runner diagnostic 39143154293](https://github.com/rafeey7/reviewsense/actions/runs/39143154293)
  and [manual CI 39143156762](https://github.com/rafeey7/reviewsense/actions/runs/39143156762)
  also failed before any jobs started. No project tests or dependency-installation
  steps ran in these attempts.
- The owner reported an account billing warning and contacted GitHub. This was
  recorded during investigation, not independently established as the sole cause.
- A manual-dispatch trigger and runner-only diagnostic were added to distinguish
  account/runner-start failures from project installation/test failures.

These earlier failures are retained as provenance. The successful runs listed
above supersede the former pending/blocked status; no further account workaround
is required to describe the verified CI results.

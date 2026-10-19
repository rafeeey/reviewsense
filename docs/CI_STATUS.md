# GitHub Actions investigation

Initial investigation: 18 October 2026. Follow-up: 19 October 2026 (Asia/Jakarta).

## Observed evidence

- Initial commit: `9699e56ba65d4254e59bcda79bb30c41d8989284`.
- [Run 39142760959](https://github.com/rafeey7/reviewsense/actions/runs/39142760959):
  conclusion `startup_failure`, path `BuildFailed`, empty workflow name, zero jobs.
- The normal workflow is independently registered as active:
  ID `388565975`, path `.github/workflows/ci.yml`, name `ReviewSense checks`.
- The failed run references synthetic workflow ID `388565993` instead.
- Actions permissions: enabled, all actions allowed, no mandatory SHA pinning.
- No test or dependency-installation step was started; no job logs exist.

## Diagnostic changes

CI now supports manual dispatch, named dependency cache input, and a 15-minute
timeout. A separate manual-only `Actions runner diagnostic` uses one shell step,
without checkout, dependencies, or secrets. It distinguishes runner-start issues
from project installation/test failures. These changes do not prove the startup
problem is fixed; only a completed remote test job can do that.

## If even the runner diagnostic fails

Both manual runs completed with `startup_failure` and **zero jobs**:

- [Runner diagnostic 39143154293](https://github.com/rafeey7/reviewsense/actions/runs/39143154293)
- [ReviewSense checks 39143156762](https://github.com/rafeey7/reviewsense/actions/runs/39143156762)

The owner confirmed an account billing warning and has already contacted GitHub.
Hosted CI remains blocked pending resolution of that account issue. The minimal
runner failure occurs before any project code or dependency installation executes.
Do not rewrite application code to address this startup failure or describe CI as passing.

Check the account's [billing/payment status](https://github.com/settings/billing/payment_information)
and Actions usage restrictions. A [first-hand report](https://github.com/orgs/community/discussions/208287)
resolved the same signature by addressing an account billing lock. This is a
matching case; the owner's account warning is confirmed, but GitHub has not yet
confirmed its resolution. Do not add paid
capacity or change payment settings merely to troubleshoot the project.

If the account is unrestricted and the minimal diagnostic still cannot start,
provide these run/workflow IDs to GitHub Support. Local passing tests do not
substitute for successful hosted CI. After the account issue is resolved, run
`ReviewSense checks` manually on `main` and inspect all steps before updating the status.

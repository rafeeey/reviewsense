# GitHub Actions investigation

Checked on 18 October 2026 (Asia/Jakarta).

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

Check the account's [billing/payment status](https://github.com/settings/billing/payment_information)
and Actions usage restrictions. A [first-hand report](https://github.com/orgs/community/discussions/208287)
resolved the same signature by addressing an account billing lock. This is a
possible cause, **not a confirmed diagnosis for this account**. Do not add paid
capacity or change payment settings merely to troubleshoot the project.

If the account is unrestricted and the minimal diagnostic still cannot start,
provide these run/workflow IDs to GitHub Support. Local passing tests do not
substitute for successful hosted CI. Remote outcome will be recorded after the
new manual runs are checked.

# ReviewSense v1.1 release candidate

Base `bfc5913`. One isolated branch and one PR. Streamlit stays primary.
Use the existing Python functions behind a same-origin API and a static React client.
Keep reviews only for the current request or active page. Recompute exports from the input.

- [x] J04 · Reopened literal XLSX cells, reconciled output and measured a bounded workbook.
- [x] J05 · Verified strict intake, artifact checks, parity and privacy at checkpoint A.
- [x] J06 · Built and tested six Indonesian views in Chrome. Kept navigation in URL fragments and reviews in memory.
- [x] J07 · Qualified the local build, capacity and fallback. Check the [PR workflow](https://github.com/rafeeey/reviewsense/actions/workflows/ci.yml) on the exact head before merging.

## Backend evidence

Windows, Python 3.14.2. A 5,000-row synthetic frame with 1,043 characters per
review generated 198,477 XLSX bytes in 3.33 s, excluding prediction. Peak process
working set including model and prediction was 230 MiB. Reopened with openpyxl,
including untrusted strings, unavailable scores and relationships. No desktop
spreadsheet compatibility claim. See the [wire and workbook contract](ARCHITECTURE.md).

Checkpoint A independent review caught XML newline normalization and an overly
strict letter check for encoded input. Regression tests cover both fixes. Added
fixed failure events without exception text and a transport connection limit.
32 API tests compare synthetic JSON, explanations, CSV and XLSX with Python,
exercise busy/health, and check sentinel exclusion in errors and logs.
Full suite 140 passed, Ruff and pip check clean. Model, published split and
matrix hashes match [baseline](BASELINE.md).

## Checkpoint B

Full Python suite 140 passed, Ruff and pip check passed. Verified the existing
local source CSV digest against the configured publisher checksum. The model,
metadata, split, metrics, matrix and Streamlit entry point are unchanged from
`bfc5913`. No training or holdout experiment.

React 19, Node 24.24.0, Windows 11 and Chrome 159.0.8154.110. Locked install,
typecheck, Biome, production build, five fixture-driven Playwright tests and
four integrated tests. Tests cover cancellation, timeout, invalid and late
responses, 409 reset, wrong file type, re-upload, UNKNOWN, pagination,
keyboard navigation and mobile table scrolling. Checked all six views at
320 CSS px with no page overflow. Wide tables scroll inside their own regions.
Synthetic captures show [overview](../images/v11-overview.png),
[desktop insights](../images/v11-insights.png) and [phone](../images/v11-mobile.png).

The independent reviewer requested changes to incomplete response handling
and keyboard access. The client now validates each response before rendering
and no longer substitutes zero for missing scores. Overflowing tables have
named keyboard targets. Regression tests failed before both fixes and passed
afterward. The Python package and API identify the RC separately from the
unchanged model digest. No second independent sign-off is claimed.

In a separate Chrome download check, a 12-row synthetic batch produced five
positive, four negative, one neutral and two UNKNOWN predictions. CSV matched
`csv_for_download` byte for byte on Windows. Reopened the actual workbook and
compared ordered text, flags, labels, blank or numeric scores and distribution
against Python, including seven J02 rows and comparisons within 1e-12. No
sentinel appeared outside Predictions. Known explanations reconstructed the
selected logit within 1e-8. Checked all four outcomes through local Streamlit.
The UI test checked markup as literal text, browser storage, console and URL.

### Resource probe

One worker, loopback, Intel Core i3-1115G4 (4 logical CPUs), 15.79 GiB RAM.
The repeat run used a 5,242,880-byte synthetic CSV of 5,000 reviews including
one 5,000-character review. Values describe this workload and host.

| Measurement | Observed |
|---|---|
| Process start to ready | 9.029 s |
| Five warm health checks | 2.24–16.96 ms |
| Batch JSON | 13.320 s, 6,354,805 bytes |
| XLSX | 14.265 s, 217,780 bytes, all 5,000 texts and labels matched JSON |
| Peak server working set | 271.45 MiB |
| One extra byte / row / character | HTTP 413 / 422 / 422 |
| Competing request during held upload | HTTP 429 in 3.26 ms, health 200 |
| Stalled upload | HTTP 408 at 30.027 s, then prediction 200 in 15.84 ms |

Timings varied with local load. The first run took 8.10 s for JSON and 6.73 s
for XLSX. The repeat verified an empty dedicated temp directory after requests.
Captured server output contained no review, filename or query markers. This
checks retention at the end of the probe, without continuous filesystem tracing.
No production traffic, proxy, crash reporting or hosted logs were inspected.

### Rollout and rollback

The candidate is for owner review. Keep [Streamlit](https://rafeey7-reviewsense.streamlit.app/)
primary. No deployment, tag or automatic merge. The existing container targets
Streamlit. Docker was unavailable. No hosted capacity, billing, availability,
spreadsheet desktop client or non-Chromium compatibility claim.

1. Before any future approved preview, pin the reviewed commit, build the static
   files, and start the one-worker service using the [README](../../README.md).
   Confirm the host's Python and Node locks, memory headroom, request and proxy
   limits, timeouts, TLS, no body logging, and ephemeral storage. Repeat the
   synthetic file and health probes in that environment.
2. Require separate owner approval to route users. If health, privacy or
   parity fails, stop candidate traffic and restore the existing Streamlit URL.
   For an isolated rollback use `bfc5913`, its own lock and `python -m streamlit run app.py`.
   Verify `/_stcore/health`, the four outcomes and CSV before reopening traffic.
   Locally the unchanged Streamlit app served all four outcomes and returned
   health 200 with the new service stopped. No public route was switched.

Used Superpowers planning, test-first development, review and verification,
Ponytail, Find Skills discovery and the published Anthropic frontend-design
guidance. OMX native roles covered architecture, loader and browser-test
implementation, independent reviews at A and B, and resource verification.
No marketplace skill installation or external inference.

# ReviewSense v1.1 release candidate

Base `bfc5913`. One isolated branch and one PR. Streamlit stays primary.
Use the existing Python functions behind a same-origin API and a static React client.
Keep reviews only for the current request or active page. Recompute exports from the input.

- [x] J04 · Reopened literal XLSX cells, reconciled output and measured a bounded workbook.
- [x] J05 · Verified strict intake, artifact checks, parity and privacy at checkpoint A.
- [ ] J06 · Build and test the six Indonesian views against the verified API.
- [ ] J07 · Check real browser flows, resource limits, packaging and rollback. Review checkpoint B and check PR CI.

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

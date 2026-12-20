# Deployment

Install requirements-lock.txt with Python 3.14, then run `python -m streamlit run app.py`.
The trained model is included; no training/download or API key is required at startup.

## Public demo on Streamlit Community Cloud

Live public demo: https://rafeey7-reviewsense.streamlit.app/

Deployed on [Streamlit Community Cloud](https://share.streamlit.io/) and verified
on 19 October 2026 (Asia/Jakarta). Treat these as historical observations.
GitHub now identifies the project as [rafeeey/reviewsense](https://github.com/rafeeey/reviewsense).
Reconfirm the host connection, visibility and permissions before changing it.
Keep the fallback on Python 3.14 and `app.py`. The existing Dockerfile and
Render configuration serve Streamlit. See [v1.1 release evidence](v1.1/RELEASE.md)
for separate candidate startup and rollback. No cutover is authorized.

Hosting signup/login and agreement to provider terms are completed by the
account owner. Official
[deployment guide](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

## Deployment verification

- Host log confirms Python 3.14.8 and the expected model-library versions.
- The host replaced PyArrow 26.0.0 with 24.0.0 for a known compatibility issue.
  Both repository lockfiles now pin 24.0.0, also verified locally.
- A fresh unauthenticated HTTP session reached both the public landing page
  and `/~/+/` with status 200, without a login redirect.
- `/~/+/_stcore/health` returned HTTP 200 with plain text `ok`.
  The outer `/_stcore/health` path returns the hosting page, so it is not an app-health check.
- A review about login/update failures predicted NEGATIVE with model score 0.933.
- Uploading examples/reviews.csv produced three predictions, and the resulting
  CSV was successfully downloaded and checked for three result rows.
- 14 local automated tests passed after the PyArrow adjustment.

Community Cloud follows changes on `main`; deployment dependencies may rebuild
after a push. These hosting checks are independent of CI; GitHub Actions was
separately verified passing on 20 October 2026 (see CI_STATUS.md).

## Container

```text
docker build -t reviewsense .
docker run --rm -p 8501:8501 reviewsense
```

Open http://localhost:8501. The container listens on 0.0.0.0:8501, with health
endpoint /_stcore/health. Configure the host to forward WebSockets and this port.
Review your hosting provider's privacy/retention settings before collecting real text.

## Public demo on Render

Alternative only: deployment was paused when Render requested a payment card,
even with the Free compute plan selected. No card was added by this project.

`render.yaml` declares a Docker web service on the **free** compute plan, with a
health check and port 8501. It does not create a database, disk, or paid instance.
Automatic Render deploys are off; deploy verified commits manually. GitHub Actions
is now passing, while Render remains an unused alternative.

If separately approved, verify Render's access to `rafeeey/reviewsense` and
review the current plan and Blueprint before deploying. The service URL
would be public. No API secrets are needed by ReviewSense.

After deployment, verify `/_stcore/health`, one review prediction, and a sample
CSV upload/download from the public URL. Only then put the live URL in README.
Free instances may sleep when idle and have resource limits; batch uploads are
bounded by the app. See [Render's Blueprint reference](https://render.com/docs/blueprint-spec).

Docker is not installed in this workspace, so its image build has not been
validated locally. Hosting connection and a successful external check are still
required; configuration alone is not evidence of a live demo.

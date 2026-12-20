# Deploying ReviewSense v1.1

## Run the production image

From the repository root, build the React client and serve it with FastAPI.

```sh
docker build -t reviewsense:1.1.0 .
docker run --rm --memory=512m -p 127.0.0.1:8000:10000 reviewsense:1.1.0
```

Open [the local workspace](http://127.0.0.1:8000/) and check
[model readiness](http://127.0.0.1:8000/health). Expect HTTP 200 and
`{"status":"ready"}`. A 503 means the model is unavailable. Check the
pinned model, evaluation, metadata and package versions before serving traffic.

The build uses Node 24, Python 3.14 and the repository lockfiles. The final
image runs as UID 1000. It includes the frozen pipeline and evaluation,
excludes raw data and uses one worker with one analysis slot. There is no
startup download, model fitting, database or API key.

## Hosted checks

Use the root Dockerfile, the provider's `PORT` (default 10000), and the
`/health` readiness path. Terminate TLS at the proxy and preserve the
original Host and HTTPS scheme. Trust forwarded headers only from the
proxy. Set `FORWARDED_ALLOW_IPS=*` only when the ingress is the sole path
to the container. Never disable the same-origin check.

With the service awake, install the frontend dependencies and run the
integrated tests against its HTTPS origin. Local runs use Chrome.

```powershell
npm --prefix frontend ci
$env:APP_URL = Read-Host "Demo origin without a trailing slash"
Invoke-RestMethod "$env:APP_URL/health"
npm --prefix frontend run e2e
```

Use synthetic inputs only. Verify the model digest at
`/api/v1/model/metrics`, signed contributions, UNKNOWN handling, keyword
counts, both downloads and the mobile layout. Check the provider's memory
and initialization logs. The API sets `Cache-Control: no-store`, disables
access logging in the container and processes uploads in memory. This does
not control proxy logs or downloaded copies. Do not put reviews in URLs,
commit uploads or enable request-body logging.

## Streamlit fallback and rollback

Keep [Streamlit Community Cloud](https://rafeey7-reviewsense.streamlit.app/)
on Python 3.14 and `app.py`. Its hosted [health endpoint](https://rafeey7-reviewsense.streamlit.app/~/+/_stcore/health)
returns plain `ok`. The outer `/_stcore/health` can return the hosting page.
The landing page and hosted health endpoint returned HTTP 200 on 20 December
2026. The original prediction and CSV checks date to 19 October 2026.

If the new service fails, direct users to Streamlit, suspend the affected
service if necessary, and redeploy the last verified image. Repeat the health,
prediction and export checks before restoring the link. The original Streamlit
image remains available separately.

```sh
docker build -f Dockerfile.streamlit -t reviewsense:streamlit .
docker run --rm -p 127.0.0.1:8501:8501 reviewsense:streamlit
```

For this local image, check [Streamlit health](http://127.0.0.1:8501/_stcore/health).
Render requested payment details for its free service. No card was entered
and no Render service was provisioned. The optional `render.yaml` targets
`main` after merge and has automatic deploys disabled.

# Deployment

Install requirements-lock.txt with Python 3.14, then run `python -m streamlit run app.py`.
The trained model is included; no training/download or API key is required at startup.

## Container

```text
docker build -t reviewsense .
docker run --rm -p 8501:8501 reviewsense
```

Open http://localhost:8501. The container listens on 0.0.0.0:8501, with health
endpoint /_stcore/health. Configure the host to forward WebSockets and this port.
Review your hosting provider's privacy/retention settings before collecting real text.

## Public demo on Render

`render.yaml` declares a Docker web service on the **free** compute plan, with a
health check and port 8501. It does not create a database, disk, or paid instance.
Automatic deploys are off; deploy verified commits manually while CI is unresolved.

Connect Render to GitHub with access to `rafeey7/reviewsense`, then create a
Blueprint from this repository and review the free plan before deploying.
The repository may remain private: Render needs access to clone it, while the
resulting web service URL is public. No API secrets are needed by ReviewSense.

After deployment, verify `/_stcore/health`, one review prediction, and a sample
CSV upload/download from the public URL. Only then put the live URL in README.
Free instances may sleep when idle and have resource limits; batch uploads are
bounded by the app. See [Render's Blueprint reference](https://render.com/docs/blueprint-spec).

Docker is not installed in this workspace, so its image build has not been
validated locally. Hosting connection and a successful external check are still
required; configuration alone is not evidence of a live demo.

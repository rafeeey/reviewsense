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

Docker configuration is supplied but the Docker build was not validated in this
workspace. No public hosting service has been provisioned or deployed.

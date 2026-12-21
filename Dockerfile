FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=10000 \
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY requirements-runtime-lock.txt .
RUN python -m pip install --no-cache-dir -r requirements-runtime-lock.txt && python -m pip check
COPY reviewsense ./reviewsense
COPY models ./models
COPY reports/metrics.json ./reports/metrics.json
COPY --from=ui /ui/dist ./frontend/dist
USER 1000:1000
EXPOSE 10000
HEALTHCHECK --interval=5s --timeout=5s --start-period=60s CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ['PORT'] + '/health', timeout=3)"
CMD ["sh", "-c", "exec python -m uvicorn reviewsense.api:app --host 0.0.0.0 --port \"$PORT\" --workers 1 --limit-concurrency 16 --no-access-log"]

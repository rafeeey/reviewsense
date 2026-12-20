"""Single-worker, same-origin service for the frozen ReviewSense classifier."""

import logging
from contextlib import asynccontextmanager
from threading import Lock

import anyio
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from reviewsense import __version__, intake, schemas
from reviewsense.analytics import summarize_predictions
from reviewsense.config import LABELS, ROOT
from reviewsense.explain import explain_review
from reviewsense.intake import Rejected
from reviewsense.keywords import extract_keywords
from reviewsense.model import csv_for_download, predict_reviews
from reviewsense.report import build_report
from reviewsense.serving import MODEL_SHA, load_verified

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
JSON = "application/json"
FORM = "multipart/form-data"
EXPECTED = "X-Expected-Model-SHA256"
slot = Lock()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    try:
        app.state.model, app.state.metrics = load_verified()
    except Exception:
        logger.error("artifact_verification_failed")
        app.state.model = app.state.metrics = None
    yield


app = FastAPI(
    title="ReviewSense",
    version=__version__,
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    redirect_slashes=False,
)


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return JSONResponse({"error": {"code": "http_error", "message": "Request failed"}}, exc.status_code)


@app.middleware("http")
async def protect(request: Request, call_next):
    try:
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/"):
            raise Rejected(403, "origin_denied")
        if (request.url.path == "/health" or request.url.path.startswith("/api/")) and not getattr(
            app.state, "model", None
        ):
            raise Rejected(503, "model_unavailable")
        response = await call_next(request)
    except Rejected as exc:
        response = JSONResponse({"error": exc.error}, exc.status)
    except Exception:
        logger.error("request_processing_failed")
        response = JSONResponse({"error": {"code": "internal_error", "message": "Request failed"}}, 500)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health", responses={503: {"model": schemas.Failure}})
def health() -> dict[str, str]:
    return {"status": "ready"}


@app.get("/api/v1/model/metrics", response_model=schemas.Metrics, responses={503: {"model": schemas.Failure}})
def metrics():
    return app.state.metrics


def _result(row):
    known = row.has_known_vocabulary
    return {
        "prediction": row.prediction,
        "has_known_vocabulary": known,
        "model_score": row.model_score if known else None,
        "scores": {label: getattr(row, "score_" + label.lower()) for label in LABELS} if known else None,
    }


def _attachment(data, mime, extension):
    return Response(
        data,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="reviewsense.{extension}"',
            "X-Model-SHA256": MODEL_SHA,
        },
    )


def _process(operation, body, content_type, accept):
    model = app.state.model
    if operation in ("predict", "explain"):
        text = intake.single(body)
        result = _result(next(predict_reviews(model, [text]).itertuples()))
        response = {"model_sha256": MODEL_SHA, "result": result}
        if operation == "explain":
            detail = explain_review(model, text)
            response.update(explanation=detail["explanation"], reason=detail["reason"])
        return JSONResponse(response)

    reviews = intake.batch(body, content_type)
    frame = predict_reviews(model, reviews)
    if operation == "excel":
        return _attachment(build_report(frame, model["tfidf"], MODEL_SHA), XLSX, "xlsx")
    if accept.split(";")[0].strip().lower() == "text/csv":
        return _attachment(csv_for_download(frame), "text/csv", "csv")
    labels = frame.prediction.tolist()
    return JSONResponse(
        {
            "model_sha256": MODEL_SHA,
            "rows": [
                {"row": i, "review": row.review, "result": _result(row)}
                for i, row in enumerate(frame.itertuples(), 1)
            ],
            "summary": summarize_predictions(labels),
            "keywords": extract_keywords(model["tfidf"], reviews, labels),
        }
    )


async def _handle(request, operation, media):
    if request.headers.get(EXPECTED, MODEL_SHA) != MODEL_SHA:
        raise Rejected(409, "model_changed")
    content_type = request.headers.get("content-type", "")
    if len(content_type) > 512 or content_type.partition(";")[0].strip().lower() != media:
        raise Rejected(415, "unsupported_media")
    if not slot.acquire(blocking=False):
        raise Rejected(429, "busy")
    try:
        limit = 65536 if media == JSON else intake.MAX_FILE + 16384
        body = bytearray()
        with anyio.fail_after(30):
            async for chunk in request.stream():
                if len(body) + len(chunk) > limit:
                    raise Rejected(413, "body_too_large")
                body.extend(chunk)
        return await anyio.to_thread.run_sync(
            _process, operation, bytes(body), content_type, request.headers.get("accept", "")
        )
    except TimeoutError:
        raise Rejected(408, "upload_timeout") from None
    finally:
        slot.release()


# Document raw bodies explicitly so framework parsing cannot precede admission.
def _body(media, name, field):
    return {
        "parameters": [{"in": "header", "name": EXPECTED, "schema": {"type": "string"}}],
        "requestBody": {
            "required": True,
            "content": {
                media: {
                    "schema": {
                        "type": "object",
                        "required": [name],
                        "additionalProperties": False,
                        "properties": {name: field},
                    }
                }
            },
        },
    }


TEXT = _body(JSON, "review", {"type": "string", "maxLength": 5000, "example": "Biasa saja"})
FILE = _body(FORM, "file", {"type": "string", "format": "binary"})
ERRORS = {status: {"model": schemas.Failure} for status in (400, 403, 408, 409, 413, 415, 422, 429, 500, 503)}
BINARY = {"schema": {"type": "string", "format": "binary"}}


@app.post("/api/v1/predict", response_model=schemas.Prediction, openapi_extra=TEXT, responses=ERRORS)
async def predict(request: Request):
    return await _handle(request, "predict", JSON)


@app.post("/api/v1/explain", response_model=schemas.Detail, openapi_extra=TEXT, responses=ERRORS)
async def explain(request: Request):
    return await _handle(request, "explain", JSON)


@app.post(
    "/api/v1/analyze/batch",
    response_model=schemas.Batch,
    openapi_extra=FILE,
    responses={**ERRORS, 200: {"content": {"text/csv": BINARY}}},
)
async def analyze(request: Request):
    return await _handle(request, "batch", FORM)


@app.post(
    "/api/v1/reports/excel",
    response_class=Response,
    openapi_extra=FILE,
    responses={**ERRORS, 200: {"content": {XLSX: BINARY}}},
)
async def excel(request: Request):
    return await _handle(request, "excel", FORM)


# Hash navigation only needs the built index and assets. No catch-all SPA rewrite.
dist = ROOT / "frontend" / "dist"
if (dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")

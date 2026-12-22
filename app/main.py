"""The API: endpoints, plus middleware that measures and logs every request."""
import logging
import os
import sqlite3
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app import database
from app.logging_config import setup_logging
from app.metrics import DURATION, ERRORS, REQUESTS
from app.schemas import Task, TaskCreate, TaskUpdate

setup_logging()
logger = logging.getLogger("task-api")

# Shown in /health and the startup log, so screenshots carry your identity.
APP_OWNER = os.getenv("APP_OWNER", "ALI GARBA ALIYU & ABDALLAH BELLO ALIYU - 20222022811 & 20252022189")


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    logger.info("Application started", extra={"details": {"owner": APP_OWNER}})
    yield
    logger.info("Application stopped")


app = FastAPI(title="Task Management API", lifespan=lifespan)


@app.middleware("http")
async def observe_requests(request: Request, call_next):
    # Prometheus calls /metrics constantly; counting that would hide real traffic.
    if request.url.path == "/metrics":
        return await call_next(request)

    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error")
        response = JSONResponse({"detail": "Internal server error"}, status_code=500)
    duration = time.perf_counter() - start

    # Use the template (/tasks/{task_id}), not the real URL (/tasks/57).
    # Otherwise every task ID would create a new series in Prometheus.
    route = request.scope.get("route")
    path = getattr(route, "path", "unmatched")
    status = response.status_code

    REQUESTS.labels(request.method, path, status).inc()
    DURATION.labels(request.method, path).observe(duration)
    if status >= 400:
        ERRORS.labels(request.method, path, status).inc()

    if status >= 500:
        level = logging.ERROR
    elif status >= 400:
        level = logging.WARNING
    else:
        level = logging.INFO
    logger.log(level, "Request handled", extra={"details": {
        "method": request.method,
        "path": request.url.path,
        "status": status,
        "duration_ms": round(duration * 1000, 2),
    }})
    return response


# --- Tasks ---------------------------------------------------------------

@app.post("/tasks", response_model=Task, status_code=201)
def create_task(body: TaskCreate):
    return database.create_task(body.title, body.description)


@app.get("/tasks", response_model=list[Task])
def list_tasks():
    return database.list_tasks()


@app.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: int):
    task = database.get_task(task_id)
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


@app.put("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, body: TaskUpdate):
    task = database.update_task(task_id, body.title, body.description, body.completed)
    if task is None:
        raise HTTPException(404, "Task not found")
    return task


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    if not database.delete_task(task_id):
        raise HTTPException(404, "Task not found")


# --- Operations ----------------------------------------------------------

@app.get("/health")
def health():
    try:
        database.ping()
    except sqlite3.Error:
        logger.exception("Health check failed: database unavailable")
        return JSONResponse({"status": "unhealthy", "owner": APP_OWNER}, status_code=503)
    return {"status": "healthy", "owner": APP_OWNER}


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# A deliberate crash, for demonstrating ERROR logs and 5xx metrics.
# Off by default; set ENABLE_DEMO_ERRORS=true to switch it on.
if os.getenv("ENABLE_DEMO_ERRORS", "false").lower() == "true":
    @app.get("/demo/error")
    def demo_error():
        raise RuntimeError("Deliberate failure for the demonstration")

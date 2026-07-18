from fastapi import FastAPI

from app.logging_config import configure_logging
from app.middleware import RequestIDMiddleware
from app.routers.jobs import router as jobs_router

configure_logging()

app = FastAPI(
    title="Document Job API",
    description=(
        "Event-driven backend job system using FastAPI, PostgreSQL, Redis, and Celery."
    ),
    version="0.3.0",
)

app.add_middleware(RequestIDMiddleware)


@app.get("/health")
def health_check():
    return {"status": "ok"}


app.include_router(jobs_router)
